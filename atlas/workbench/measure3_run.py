"""North-star test 5, Measure 3: the driver for stage 1 (engram/experiments/northstar/PREREG-test5-measure3.md).

It calls the fixed functions of `measure3_answers.py` and changes none of them. From both sides' packages and notices it
writes, into a new folder:
- `answers.json`: `answers()` over the two first packages, the primary's pairs;
- `copies.json`: `copy_answers()` over every package of both sides;
- `reverse.json`: REL's answers with the two sides swapped, for item 3's second direction;
- `reach.json`: each notice's reach on the side that didn't issue it;
- `MANIFEST.json`: the sha256 of every input and output, and what wasn't run.

This is the git fallback's road (the page's line 114): the files come from git, so no transport fact is measured, and no
authorization step is built.

**None of the output is for a public repository.** `answers.json` holds both collections' source titles and urls, and the
copies' consent is open. So the command refuses an `--out` inside a git checkout.

Usage, from `atlas/`, with a private folder outside any checkout:
`M=~/.superyak/private/measure3; python -m workbench.measure3_run --t $M/T1.json $M/T2.json --p $M/P1.json $M/P2.json
--t-notices $M/T-notices.json --p-notices $M/P-notices.json --out $M/stage1`"""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from .measure3_answers import answers, copy_answers, notice_reach
from .sourced import validate_sourced
from .store import Store


PRIVATE = "holds both collections' source titles and urls: not for a public repository while the copies' consent is open"
DECLARED_COPIES = 6  # the page: each side copies 3 of the other's records


def refuse_checkout(path):
    """An output inside a git work tree is one `git add -A` away from a public push."""
    path = Path(path).expanduser().resolve()
    for folder in (path, *path.parents):
        if (folder / ".git").exists():
            raise ValueError(f"{path} is inside the git checkout {folder}; write to a private folder outside any checkout")
    return path


def _issuer(side, packages):
    issuers = {package["descriptor"]["issuer"] for package in packages}
    if len(issuers) != 1:
        raise ValueError(f"Side {side}'s packages must have one issuer")
    return issuers.pop()


def _import(store, package):
    """The package's model as a store's bundle, without `keys`, as a receiver keeps it."""
    model = package["snapshot"]["payload"]["model"]
    store.import_bundle({"schema_version": 1, "title": model["title"],
                         "sources": [{k: v for k, v in s.items() if k != "keys"} for s in model["sources"]],
                         "items": model["items"], "relations": model["relations"]})


def split(records, first_ids):
    """(the records the first package holds, the records only a later package holds). The audit saw first packages only."""
    return sorted(set(records) & set(first_ids)), sorted(set(records) - set(first_ids))


def strongest(outcomes):
    """One outcome for a side whose packages were asked in turn: reported before unclear before no impact."""
    return next(o for o in ("reported", "unclear", "no impact") if o in outcomes)


def _reach(notice, side, receiver, held):
    """One notice's reach on the receiving side: one store of all its packages, and each package's claims in turn."""
    first_ids = {item["id"] for item in receiver[0]["snapshot"]["payload"]["model"]["items"]}
    direct, supports, outcomes = set(), set(), set()
    with tempfile.TemporaryDirectory() as folder:
        store = Store(Path(folder) / "receiver.db", create=True)
        try:
            for package in receiver:
                _import(store, package)
            for own in receiver:
                got = notice_reach(notice, store=store, own=own, publications=held)
                direct |= set(got["direct"])
                supports |= set(got["through_supports"])
                outcomes.add(got["outcome"])
        finally:
            store.close()
    in_first, later = split(direct, first_ids)
    sentence = notice["payload"]["sentence"]  # a retraction's record, or the one a correction replaces
    retracted = sentence["old"]["record_id"] if sentence.get("notice") == "correction" else sentence["record_id"]
    return {"issued_by": side, "retracted": retracted, "direct": in_first, "later_packages": later,
            "through_supports": sorted(supports - direct), "outcome": strongest(outcomes)}


def stage1(t_side, p_side, notices, *, also_held=()):
    """`t_side` and `p_side` are each side's packages, the first publication first. `notices` is {"T": {id: notice},
    "P": {id: notice}}, by issuing side. `also_held` are other publications a notice may name (none in Measure 3)."""
    sides = {"T": list(t_side), "P": list(p_side)}
    issuers = {side: _issuer(side, packages) for side, packages in sides.items()}
    if issuers["T"] == issuers["P"]:
        raise ValueError("Both sides have one issuer; T's and P's packages are mixed up")
    held = [*sides["T"], *sides["P"], *also_held]
    for package in held:
        validate_sourced(package)
    reach = {}
    for side, other in (("T", "P"), ("P", "T")):
        for notice_id, notice in sorted(notices[side].items()):
            if notice["issuer"] != issuers[side]:
                raise ValueError(f"{notice_id} was issued by {notice['issuer']}, not by side {side}")
            if notice_id in reach:
                raise ValueError(f"Two notices are named {notice_id}")
            reach[notice_id] = _reach(notice, side, sides[other], held)
    swapped = answers(sides["P"][0], sides["T"][0])
    return {"answers": answers(sides["T"][0], sides["P"][0]), "copies": copy_answers(sides["T"], sides["P"]),
            "reverse": [{"t": r["p"], "p": r["t"], "rel": r["rel"], "reason": r["reason"]} for r in swapped["pairs"]],
            "reach": reach}


def _bytes(value):
    return (json.dumps(value, indent=1, sort_keys=True) + "\n").encode()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Measure 3, stage 1")
    parser.add_argument("--t", nargs="+", required=True, help="T's packages, the first publication first")
    parser.add_argument("--p", nargs="+", required=True, help="P's packages, the first publication first")
    parser.add_argument("--t-notices", required=True)
    parser.add_argument("--p-notices", required=True)
    parser.add_argument("--also-held", nargs="*", default=[], help="other publications a notice may name")
    parser.add_argument("--out", required=True, help="a new folder outside any git checkout; an existing one is refused")
    parser.add_argument("--expect-copies", type=int, default=DECLARED_COPIES,
                        help="how many declared copies the packages must hold (the page fixes 6)")
    a = parser.parse_args(argv)
    out = refuse_checkout(a.out)
    raw = {Path(p).name: Path(p).read_bytes() for p in [*a.t, *a.p, *a.also_held, a.t_notices, a.p_notices]}
    if len(raw) != len(a.t) + len(a.p) + len(a.also_held) + 2:
        raise ValueError("Two input files share a name, so the manifest couldn't tell them apart")
    read = {name: json.loads(data) for name, data in raw.items()}
    got = stage1([read[Path(p).name] for p in a.t], [read[Path(p).name] for p in a.p],
                 {"T": read[Path(a.t_notices).name], "P": read[Path(a.p_notices).name]},
                 also_held=[read[Path(p).name] for p in a.also_held])
    declared = len(got["copies"]["declared"])
    if declared != a.expect_copies:
        raise ValueError(f"The packages hold {declared} declared copies, not {a.expect_copies}; is a second package missing?")
    files = {f"{name}.json": _bytes(got[name]) for name in ("answers", "copies", "reverse", "reach")}
    manifest = {"format": "measure3-stage1", "version": 1, "transport": "not run", "authorization": "no step built",
                "private": PRIVATE, "declared_copies": declared,
                "inputs": {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
                "outputs": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    out.mkdir(parents=True)  # refuses an existing folder, before anything is written
    for name, data in {**files, "MANIFEST.json": _bytes(manifest)}.items():
        (out / name).write_bytes(data)


if __name__ == "__main__":
    main()
