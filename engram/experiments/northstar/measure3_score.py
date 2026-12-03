"""North-star test 5, Measure 3: the driver for stage 2 (engram/experiments/northstar/PREREG-test5-measure3.md).

It reads stage 1's folder (atlas `workbench.measure3_run`), the sealed audit and the seal's file, and calls the fixed
functions of `measure3.py`, changing none of them. It adds three things the page names and that module doesn't compute:
- **a later package's expected reach.** The audit saw first packages only, and the page counts a record reached "through a
  declared copy" (VA6). So a declared copy that only a later package of the receiving side holds is expected when its
  original, in the notice's side's first package, cites a source in the retracted class. Nothing else is expected there,
  and it's scored apart from the audit's own list;
- **McNemar's exact p** on the dangerous errors of REL and B2, labelled optimistic;
- **REL's unknowns,** with their reasons.

What the page names and this doesn't compute is listed in `not_computed`, never left out in silence.

Usage, from `engram/`: `python -m experiments.northstar.measure3_score --stage1 DIR --audit measure3-audit.json
--seal experiments/northstar/measure3/audit/SEAL.sha256 --out results.json`"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from . import measure3 as m

NOT_COMPUTED = ["registration rule's count (SW3)", "review against trial (VA4)", "C1's union",
                "the spot check's disagreements applied (VA8)"]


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
    for name in ("answers.json", "copies.json", "reach.json"):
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


def _notices(stage1, audit):
    reach, truth = stage1["reach"], audit["notice_reach"]
    if set(reach) != set(truth):
        raise ValueError(f"Stage 1 and the audit list different notices: {', '.join(sorted(set(reach) ^ set(truth)))}")
    out = {}
    for name, got in sorted(reach.items()):
        if truth[name]["class"] is None:
            out[name] = {"not_scored": truth[name]["reason"], "rel": got}
            continue
        first = m.score_reach({name: got}, {name: truth[name]["reached_records"]})[name]
        expected = expected_copies(got["issued_by"], truth[name]["class"], audit, stage1["answers"]["records"],
                                   stage1["copies"]["declared"])
        later = set(got["later_packages"])
        out[name] = {"first_package": first, "outcome": got["outcome"],
                     "later_packages": {"expected": expected, "missing": sorted(set(expected) - later),
                                        "extra": sorted(later - set(expected))}}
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


def score(stage1_folder, audit_bytes, seal_path, *, replicates=m.REPLICATES):
    stage1 = read_stage1(stage1_folder)
    primary = m.evaluate(stage1["answers"], audit_bytes, sealed_sha256(seal_path), replicates=replicates)
    audit = json.loads(audit_bytes)  # evaluate() has checked the bytes against the seal
    exercised = any(r["direct"] or r["later_packages"] or r["through_supports"] for r in stage1["reach"].values())
    return {"primary": primary, "copies": m.score_copies(stage1["copies"]), "notices": _notices(stage1, audit),
            "notices_exercised": exercised,
            "rel_unknown": [[r["t"], r["p"], r["reason"]] for r in stage1["answers"]["pairs"] if r["rel"] == "unknown"],
            "mcnemar_on_dangerous_errors": _dangerous_errors(stage1["answers"], audit),
            "transport": stage1["manifest"]["transport"], "authorization": stage1["manifest"]["authorization"],
            "stage1_inputs": stage1["manifest"]["inputs"], "not_computed": NOT_COMPUTED}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Measure 3, stage 2")
    parser.add_argument("--stage1", required=True, help="stage 1's output folder")
    parser.add_argument("--audit", required=True, help="the sealed measure3-audit.json")
    parser.add_argument("--seal", required=True, help="SEAL.sha256")
    parser.add_argument("--out", required=True, help="a new file; an existing one is refused")
    a = parser.parse_args(argv)
    out = score(a.stage1, Path(a.audit).read_bytes(), a.seal)
    with open(a.out, "x") as f:
        f.write(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
