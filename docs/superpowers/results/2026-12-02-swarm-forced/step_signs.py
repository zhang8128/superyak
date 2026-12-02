"""Per run, how many scored steps each counter is above, at or below the planted truth, from the run's errors.jsonl.

    python step_signs.py GRID_DIR > step-signs.jsonl

Run on the Pi over ~/swarm-forced-041783ea-out (the per-step files stay there). Each line is one kept run, in
rows.jsonl's order: branching, copy_rate, run, steps, and per counter {above, exact, below}. Every run's three counts
sum to its steps, which equal its summary's.
"""
import json
import sys
from pathlib import Path

COUNTERS = ("walks", "routes", "witnesses", "forced")
grid = Path(sys.argv[1])
for line in open(grid / "rows.jsonl", encoding="utf-8"):
    row = json.loads(line)
    if row["excluded"] is not None:
        continue
    out = grid / "runs" / f"b{row['branching']}-c{row['copy_rate']}-run{row['run']}" / "out"
    errors = [json.loads(step)["errors"] for step in open(out / "errors.jsonl", encoding="utf-8")]
    steps = json.loads(open(out / "summary.jsonl", encoding="utf-8").readline())["steps"]
    assert steps == len(errors) > 0, out
    signs = {name: {"above": sum(e[name] > 0 for e in errors), "exact": sum(e[name] == 0 for e in errors),
                    "below": sum(e[name] < 0 for e in errors)} for name in COUNTERS}
    print(json.dumps({"branching": row["branching"], "copy_rate": row["copy_rate"], "run": row["run"], "steps": steps,
                      "signs": signs}))
