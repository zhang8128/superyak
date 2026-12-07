"""Scores the assembly measurement's rows (README.md) against its predictions and the spec's decision 6, in words.
Written and committed with the predictions, before any row from the Pi existed; the Mac's development rows had been
read. From the repository root:

    python docs/superpowers/results/2026-12-07-maps-assemble/score_assemble.py \
        docs/superpowers/results/2026-12-07-maps-assemble/assemble_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

ARMS = ("C", "D")
KNOWN = {"C": "3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622",  # decision 2, seed 9823 at 100,000:
         "D": "1a1db81556ed27b7fcaf6ce497c34be009f4b8720783253592e1e93fd4e477c1"}  # C's Graph, and B's for D
BAR, CLOSE = 0.85, 0.03  # decision 6: D at most 0.85 of C's build; within 3 points of the bar is close
N_MEDIAN_S = 141.9455  # N's median build at 100,000 on the Pi in the layout's three runs (layout_pi.jsonl)


def load(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def controls(row: dict) -> list[str]:
    """What fails decision 5's controls in one run's row: none, or each failure in words."""
    bad = []
    if row.get("returncode") != 0 or row.get("killed"):
        bad.append(f"exit {row.get('returncode')}, killed {row.get('killed')}")
    if not row.get("locked"):
        bad.append("outside the heavy-work lock")
    for a in ARMS:
        arm = row.get(a, {})
        if arm.get("graph_sha256") != KNOWN[a] or not arm.get("builds_agree"):
            bad.append(f"{a}'s Graph isn't {'C' if a == 'C' else 'B'}'s known one in both builds")
    return bad


def runs_in(rows: list[dict]) -> dict:
    """Runs 1 to 3 at 100,000 by run number, or an empty dict while one is missing."""
    runs = {r["run"]: r for r in rows if r.get("agents") == 100000}
    return runs if set(runs) == {1, 2, 3} else {}


def medians(runs: dict) -> dict:
    return {a: statistics.median(runs[k][a]["graph_s"] for k in (1, 2, 3)) for a in ARMS}


def decide(rows: list[dict]) -> list[str]:
    """Decision 6 by the medians of runs 1 to 3 at 100,000, once all three are in and hold every control."""
    runs = runs_in(rows)
    if not runs:
        return [f"DECISION 6: not yet, runs {sorted(r.get('run') for r in rows if r.get('agents') == 100000)} of 1, 2 "
                "and 3 are in"]
    failed = {k: controls(r) for k, r in runs.items() if controls(r)}
    if failed:
        return [f"DECISION 6: run {k} fails its controls: {'; '.join(v)}; it decides nothing" for k, v in
                failed.items()]
    s = medians(runs)
    ratio = s["D"] / s["C"]
    keeps = ratio <= BAR
    near = " (close: within 3 points of the bar; it decides all the same)" if abs(ratio - BAR) <= CLOSE else ""
    return [f"DECISION 6: medians: C {s['C']:.3f} s, D {s['D']:.3f} s",
            f"DECISION 6: D / C {ratio:.4f} against {BAR}: "
            + ("D keeps its place" if keeps else "a tie, written down; D doesn't") + near,
            "DECISION 6: " + ('scale.graph passes fitting "layout"' if keeps else 'scale.graph keeps fitting "each"')]


def predictions(rows: list[dict]) -> list[str]:
    """The README's five predictions, by the medians of runs 1 to 3."""
    runs = runs_in(rows)
    if not runs:
        return ["PREDICTIONS: not yet, a run at 100,000 is missing"]
    s = medians(runs)
    passed = next((line for line in decide(rows) if "scale.graph" in line), "nothing passes: a control failed")
    peak = max(r.get("peak_mb", 1e9) for r in runs.values())
    held = [
        not any(controls(r) for r in runs.values()),
        abs(s["C"] / N_MEDIAN_S - 1) <= 0.10,
        0.68 <= s["D"] / s["C"] <= 0.82,
        passed.endswith('passes fitting "layout"'),
        peak < 3500,
    ]
    said = [
        "every run holds every control: " + ("; ".join(f"run {k}: {', '.join(controls(r))}" for k, r in runs.items()
                                                       if controls(r)) or "none fails"),
        f"C's median {s['C']:.2f} s, {s['C'] / N_MEDIAN_S:.4f} of N's {N_MEDIAN_S} s in the layout's runs",
        f"D / C {s['D'] / s['C']:.4f}",
        passed.removeprefix("DECISION 6: "),
        f"largest peak {peak} MB",
    ]
    return [f"{k}. {'HELD' if h else 'FAILED'}: {t}" for k, (h, t) in enumerate(zip(held, said), 1)]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
