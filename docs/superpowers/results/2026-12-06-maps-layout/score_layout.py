"""Scores the layout measurement's rows (README.md) against its predictions and the spec's decision 7, in words.
Written and committed with the predictions, before any row from the Pi existed; the Mac's development rows had been
read. From the repository root:

    python docs/superpowers/results/2026-12-06-maps-layout/score_layout.py \
        docs/superpowers/results/2026-12-06-maps-layout/layout_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

ARMS = ("V", "N", "R")
KNOWN = "3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622"  # decision 3, seed 9823 at 100,000
BAR_N, BAR_R, CLOSE = 0.90, 0.85, 0.03  # decision 7: N at most 0.90 of V's; R at most 0.85 of the kept arm's
NEXT_COST_V_S = 209.6748  # the median of the next cost's three builds at 100,000 on the Pi (next_cost_pi.jsonl)


def load(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def controls(row: dict) -> list[str]:
    """What fails decision 6's controls in one run's row: none, or each failure in words."""
    bad = []
    if row.get("returncode") != 0 or row.get("killed"):
        bad.append(f"exit {row.get('returncode')}, killed {row.get('killed')}")
    if not row.get("locked"):
        bad.append("outside the heavy-work lock")
    for a in ARMS:
        arm = row.get(a, {})
        if arm.get("graph_sha256") != KNOWN or not arm.get("builds_agree"):
            bad.append(f"{a}'s Graph isn't the known one in both builds")
    if row.get("library_sha256") != row.get("library_sha256_after"):
        bad.append("the library changed during the run")
    if not row.get("library_loaded"):  # layout_build.py exits 3 when the file loaded isn't the library built
        bad.append("no library was loaded")
    return bad


def runs_in(rows: list[dict]) -> dict:
    """Runs 1 to 3 at 100,000 by run number, or an empty dict while one is missing."""
    runs = {r["run"]: r for r in rows if r.get("agents") == 100000}
    return runs if set(runs) == {1, 2, 3} else {}


def medians(runs: dict) -> dict:
    return {a: statistics.median(runs[k][a]["graph_s"] for k in (1, 2, 3)) for a in ARMS}


def decide(rows: list[dict]) -> list[str]:
    """Decision 7 by the medians of runs 1 to 3 at 100,000, once all three are in and hold every control."""
    runs = runs_in(rows)
    if not runs:
        return [f"DECISION 7: not yet, runs {sorted(r.get('run') for r in rows if r.get('agents') == 100000)} of 1, 2 "
                "and 3 are in"]
    failed = {k: controls(r) for k, r in runs.items() if controls(r)}
    if failed:
        return [f"DECISION 7: run {k} fails its controls: {'; '.join(v)}; it decides nothing" for k, v in
                failed.items()]
    s = medians(runs)
    out = [f"medians: V {s['V']:.3f} s, N {s['N']:.3f} s, R {s['R']:.3f} s"]

    def verdict(name: str, ratio: float, bar: float, base: str) -> bool:
        keeps = ratio <= bar
        near = " (close: within 3 points of the bar; it decides all the same)" if abs(ratio - bar) <= CLOSE else ""
        out.append(f"{name} / {base} {ratio:.4f} against {bar}: " +
                   (f"{name} keeps its place" if keeps else f"a tie, written down; {name} doesn't") + near)
        return keeps

    n_keeps = verdict("N", s["N"] / s["V"], BAR_N, "V")
    base = "N" if n_keeps else "V"
    r_keeps = verdict("R", s["R"] / s[base], BAR_R, base)
    kept = [a for a, k in (("N", n_keeps), ("R", r_keeps)) if k]
    passed = min(kept, key=lambda a: s[a]) if kept else "V"
    out.append(f"scale.graph passes {passed}" + ("" if kept else ": neither arm keeps its place, V stays"))
    return ["DECISION 7: " + line for line in out]


def predictions(rows: list[dict]) -> list[str]:
    """The README's six predictions, by the medians of runs 1 to 3."""
    runs = runs_in(rows)
    if not runs:
        return ["PREDICTIONS: not yet, a run at 100,000 is missing"]
    s = medians(runs)
    passed = next((line for line in decide(rows) if "passes" in line), "no arm passes: a control failed")
    peak = max(r.get("peak_mb", 1e9) for r in runs.values())
    held = [
        not any(controls(r) for r in runs.values()),
        abs(s["V"] / NEXT_COST_V_S - 1) <= 0.10,
        0.55 <= s["N"] / s["V"] <= 0.75,
        0.93 <= s["R"] / s["N"] <= 1.07,
        passed.endswith("passes N"),
        peak < 3000,
    ]
    said = [
        "every run holds every control: " + ("; ".join(f"run {k}: {', '.join(controls(r))}" for k, r in runs.items()
                                                       if controls(r)) or "none fails"),
        f"V's median {s['V']:.2f} s, {s['V'] / NEXT_COST_V_S:.4f} of the next cost's {NEXT_COST_V_S} s",
        f"N / V {s['N'] / s['V']:.4f}",
        f"R / N {s['R'] / s['N']:.4f}",
        passed.removeprefix("DECISION 7: "),
        f"largest peak {peak} MB",
    ]
    return [f"{k}. {'HELD' if h else 'FAILED'}: {t}" for k, (h, t) in enumerate(zip(held, said), 1)]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
