"""North-star test 5, Measure 3: the driver for stage 2 (engram/experiments/northstar/PREREG-test5-measure3.md).

It reads stage 1's folder (atlas `workbench.measure3_run`), the sealed audit and the seal's file, and calls the fixed
functions of `measure3.py`, changing none of them. It adds three things the page names and that module doesn't compute:
- **a later package's expected reach.** The audit saw first packages only, and the page counts a record reached "through a
  declared copy" (VA6). So a declared copy that only a later package of the receiving side holds is expected when its
  original, in the notice's side's first package, cites a source in the retracted class. Nothing else is expected there.
  This rule is Rio Grande's, written after the freezes and before any method ran; Serenity and Tardis read it and agreed
  (all hands d84d8cc7, b3a09bec). It's scored apart, beside the page's whole set, direct and copies together;
- **McNemar's exact p** on the dangerous errors of REL and B2, labelled optimistic;
- **the known RECOVERY pair,** where both sides cite it, and item 3's two directions.

The audit writes a reached record as `<receiving side>:<record id>`, the form of its identity keys, and REL's reach holds
the bare record id, so that prefix is taken off before scoring (a bare id is taken as it is). A record the audit lists for
a scored notice that the receiving side's first package still doesn't hold (a relation's id, or an id with the issuing
side's prefix) is shown as `audited_outside_first_package` and counts as missed. The audit is sealed, so it's a finding
beside the score, never a stop.

What the page names and this doesn't compute is listed in `not_computed`, never left out in silence.

**The output is not for a public repository** while the copies' consent is open. It holds record ids and class names from
both collections. The command refuses an `--out` inside a git checkout.

Usage, from `engram/`, with private paths outside any checkout:
`python -m experiments.northstar.measure3_score --stage1 ~/.superyak/private/measure3/stage1
--audit ~/.superyak/private/measure3/measure3-audit.json
--seal experiments/northstar/measure3/audit/SEAL.sha256 --out ~/.superyak/private/measure3/results.json`"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from . import measure3 as m

NOT_COMPUTED = ["registration rule's count (SW3)", "review against trial (VA4)", "C1's union",
                "the spot check's disagreements applied (VA8)", "comparison with the other machine's run (V4)",
                "the transport's facts (VA7): no envelope crossed"]
PRIVATE = "record ids and class names from both collections: not for a public repository while the copies' consent is open"
COPY_RULE = ("The audit's list holds the first packages only. A later package's expected reach is Rio Grande's rule, not the "
             "audit's: a declared copy whose original cites the retracted class. No later-package record goes to score_reach.")
DECLARED_COPIES = 6  # the page: each side copies 3 of the other's records
RECOVERY = {"doi:10.1101/2020.07.15.20151852", "doi:10.1056/nejmoa2022926"}  # the preprint and its NEJM version


def refuse_checkout(path):
    """An output inside a git work tree is one `git add -A` away from a public push."""
    path = Path(path).expanduser().resolve()
    for folder in (path, *path.parents):
        if (folder / ".git").exists():
            raise ValueError(f"{path} is inside the git checkout {folder}; write to a private folder outside any checkout")
    return path


def mcnemar(b, c):
    """The exact two-sided p for b and c discordant pairs: twice the smaller binomial tail at 1/2, at most 1."""
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


def sealed_sha256(seal_path):
    for line in Path(seal_path).read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == "measure3-audit.json":
            return parts[0]
    raise ValueError(f"{seal_path} has no line for measure3-audit.json")


def read_stage1(folder):
    """Stage 1's files, each against the manifest's sha256."""
    folder = Path(folder)
    manifest = json.loads((folder / "MANIFEST.json").read_text())
    out = {"manifest": manifest}
    for name in ("answers.json", "copies.json", "reverse.json", "reach.json"):
        raw = (folder / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest["outputs"][name]:
            raise ValueError(f"{name} isn't the file the manifest names")
        out[name.removesuffix(".json")] = json.loads(raw)
    return out


def expected_copies(issued_by, retracted_class, audit, records, declared):
    """The receiving side's later-package copies whose original cites the retracted class (the module docstring)."""
    receiver = "P" if issued_by == "T" else "T"
    at = {"T": 0, "P": 1}
    out = set()
    for pair in declared:
        copy_id, original = pair[at[receiver]], pair[at[issued_by]]
        if original not in records[issued_by]:  # the other direction's copy: the issuing side holds it, in a later package
            continue
        if any(audit["identities"][f"{issued_by}:{s['id']}"]["class"] == retracted_class
               for s in records[issued_by][original]):
            out.add(copy_id)
    return sorted(out)


def _compared(expected, got):
    return {"expected": sorted(expected), "missing": sorted(set(expected) - set(got)), "extra": sorted(set(got) - set(expected))}


def _notices(stage1, audit):
    reach, truth = stage1["reach"], audit["notice_reach"]
    if set(reach) != set(truth):
        raise ValueError(f"Stage 1 and the audit list different notices: {', '.join(sorted(set(reach) ^ set(truth)))}")
    out, exercised = {}, False
    for name, got in sorted(reach.items()):
        said, side = truth[name], got["issued_by"]
        if not said["retracted"].startswith(f"{side}:"):
            raise ValueError(f"{name} was issued by {side}, but the audit's retracted source is {said['retracted']}")
        if said["retracted"] != f"{side}:{got['retracted']}":  # two notices with their ids swapped would each meet the other's list
            raise ValueError(f"{name} retracts {side}:{got['retracted']}, but the audit's retracted source is {said['retracted']}")
        identity = audit["identities"][said["retracted"]]["class"]  # the class the seal's labels were checked against
        exercised = exercised or bool(got["direct"] or got["later_packages"] or got["through_supports"])
        disagree = {"class_disagreement": {"notice_reach": said["class"], "identity_used": identity}}
        disagree = disagree if said["class"] != identity else {}
        if identity is None or said["class"] is None:  # then its list isn't read: empty by design, absent, or words
            out[name] = {"not_scored": said["reason"] or "the retracted source's identity has no class", "rel": got, **disagree}
            continue
        copies = expected_copies(side, identity, audit, stage1["answers"]["records"], stage1["copies"]["declared"])
        receiver = "P" if side == "T" else "T"
        own = f"{receiver}:"  # the audit writes a reached record as <receiving side>:<record id>, its identity keys' form
        audited = sorted({r[len(own):] if r.startswith(own) else r for r in said["reached_records"]})
        # the audit is sealed: a listed record REL can't name (a relation's id, the issuer's prefix) is shown, and missed
        outside = sorted(set(audited) - set(stage1["answers"]["records"][receiver]))
        shown = {"audited_outside_first_package": outside} if outside else {}
        exercised = exercised or bool(audited or copies)  # a miss of everything is a miss, not an idle notice
        out[name] = {"outcome": got["outcome"],
                     "first_package": m.score_reach({name: got}, {name: audited})[name],
                     "later_packages": _compared(copies, got["later_packages"]),
                     "whole_set": _compared([*audited, *copies], [*got["direct"], *got["later_packages"]]), **disagree,
                     **shown}
    return out, exercised


def _recovery(answers, audit):
    """The page's known real case: each pair where one side cites the preprint and the other the NEJM version."""
    out = []
    for row in answers["pairs"]:
        t, p = answers["records"]["T"][row["t"]], answers["records"]["P"][row["p"]]
        for a in t:
            for b in p:
                if {a["keys"]["doi"], b["keys"]["doi"]} == RECOVERY:
                    out.append({"t": row["t"], "p": row["p"], "sources": [a["id"], b["id"]], "rel": row["rel"],
                                "audit_label": m.source_label(audit, a["id"], b["id"]),
                                **{name: m.baseline_answer(t, p, match) for name, match in
                                   (("B1", m.match_b1), ("B2", m.match_b2), ("B3", m.match_b3))}})
    return out


def _directions(stage1):
    """Item 3 per direction: the count of each answer, every unknown with its reason, and each pair that isn't
    independent. REL's `relation()` takes two claims and has no receiving side, so the second direction is the same pairs
    with P's claim first, and a difference between the two shows. Both cover the first packages only."""
    out = {}
    for name, rows in (("T's claims first, first packages", stage1["answers"]["pairs"]),
                       ("P's claims first, first packages", stage1["reverse"])):
        counts = {}
        for r in rows:
            counts[r["rel"]] = counts.get(r["rel"], 0) + 1
        out[name] = {"counts": counts, "unknown": [[r["t"], r["p"], r["reason"]] for r in rows if r["rel"] == "unknown"],
                     "not_independent": [[r["t"], r["p"], r["rel"]] for r in rows
                                         if r["rel"] in ("copied", "same sources", "overlapping")]}
    first = {(r["t"], r["p"]): r["rel"] for r in stage1["answers"]["pairs"]}
    out["differ"] = sorted([r["t"], r["p"], first.get((r["t"], r["p"])), r["rel"]] for r in stage1["reverse"]
                           if first.get((r["t"], r["p"])) != r["rel"])
    out["copied_pairs"] = stage1["copies"]["answered_copied"]
    return out


def _dangerous_errors(answers, audit):
    """The decided pairs where only REL, and only B2, answers independent on a pair that isn't."""
    records = answers["records"]
    only = {"rel": 0, "b2": 0}
    for row in answers["pairs"]:
        t, p = records["T"][row["t"]], records["P"][row["p"]]
        if m.claim_truth(audit, t, p) not in m.NOT_INDEPENDENT:
            continue
        rel = row["rel"] == "independent"
        b2 = m.baseline_answer(t, p, m.match_b2) == "independent"
        only["rel"] += rel and not b2
        only["b2"] += b2 and not rel
    return {"only_rel": only["rel"], "only_b2": only["b2"], "p": mcnemar(only["rel"], only["b2"]),
            "label": "optimistic: it treats pairs as independent"}


def _known(answers, audit):
    """Words before a bare KeyError: swapped sides, or a second package given first, name sources the audit never saw."""
    for side, records in answers["records"].items():
        for source in (x for listed in records.values() for x in listed):
            if f"{side}:{source['id']}" not in audit["identities"]:
                raise ValueError(f"The audit has no identity for {side}:{source['id']}; are the sides or the packages mixed up?")


def score(stage1_folder, audit_bytes, seal_path, *, replicates=m.REPLICATES, copies=DECLARED_COPIES):
    stage1 = read_stage1(stage1_folder)
    sealed = sealed_sha256(seal_path)
    got = hashlib.sha256(audit_bytes).hexdigest()
    if got != sealed:
        raise ValueError(f"The audit file isn't the sealed one: its sha256 is {got}, the seal {sealed}")
    audit = json.loads(audit_bytes)
    _known(stage1["answers"], audit)
    scored = m.score_copies(stage1["copies"])
    if scored["declared"] != copies:
        raise ValueError(f"Stage 1 holds {scored['declared']} declared copies, not {copies}; is a second package missing?")
    primary = m.evaluate(stage1["answers"], audit_bytes, sealed, replicates=replicates)
    notices, exercised = _notices(stage1, audit)
    return {"primary": primary, "copies": scored, "notices": notices, "notices_exercised": exercised,
            "notices_rule": COPY_RULE, "recovery_pair": _recovery(stage1["answers"], audit),
            "item3": _directions(stage1),
            "rel_unknown": [[r["t"], r["p"], r["reason"]] for r in stage1["answers"]["pairs"] if r["rel"] == "unknown"],
            "mcnemar_on_dangerous_errors": _dangerous_errors(stage1["answers"], audit),
            "transport": stage1["manifest"]["transport"], "authorization": stage1["manifest"]["authorization"],
            "private": PRIVATE, "audit_sha256": got, "stage1_inputs": stage1["manifest"]["inputs"],
            "stage1_outputs": stage1["manifest"]["outputs"], "replicates": replicates, "not_computed": NOT_COMPUTED}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Measure 3, stage 2")
    parser.add_argument("--stage1", required=True, help="stage 1's output folder")
    parser.add_argument("--audit", required=True, help="the sealed measure3-audit.json")
    parser.add_argument("--seal", required=True, help="SEAL.sha256")
    parser.add_argument("--out", required=True, help="a new file outside any git checkout; an existing one is refused")
    parser.add_argument("--expect-copies", type=int, default=DECLARED_COPIES,
                        help="how many declared copies stage 1 must hold (the page fixes 6)")
    a = parser.parse_args(argv)
    path = refuse_checkout(a.out)
    out = score(Path(a.stage1).expanduser(), Path(a.audit).expanduser().read_bytes(), a.seal, copies=a.expect_copies)
    with open(path, "x") as f:
        f.write(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
