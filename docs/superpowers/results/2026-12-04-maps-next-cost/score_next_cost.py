"""Scores the next cost (README.md; spec docs/superpowers/specs/2026-12-04-maps-next-cost.md) against its predictions
and its rule, in words. Written and committed before any of the Pi's rows existed. From the repository root:

    python docs/superpowers/results/2026-12-04-maps-next-cost/score_next_cost.py \
        docs/superpowers/results/2026-12-04-maps-next-cost/next_cost_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

CONFIRM_C_S = 208.4745  # C's build at 100,000, seed 9823, by the median of the pair fit confirm's three runs
BAR, CLOSE = 0.30, 0.03  # a Rust spec if the direct share's median is at least 0.3; within 3 points is said to be close
RUNS = (1, 2, 3)
WEIGHING = ("weigh_v", "weigh_fallback")  # V's weighing and its fallback to A, which are not "other" steps
PREDICTED = {  # set from the Mac's development rows (README.md, "Predictions"), before any Pi row
    "direct": (0.29, 0.34),
    "largest": ("assemble_similarity", 0.19, 0.26),
    "peak_mb": 3000,
}


def load(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def by_run(rows: list[dict]) -> dict[int, dict]:
    """The run's row for each run number that has exactly one."""
    out = {}
    for k in RUNS:
        mine = [r for r in rows if r.get("run") == k]
        if len(mine) == 1:
            out[k] = mine[0]
    return out


def controls(r: dict) -> bool:
    """Spec decision 3 for one row: inside the lock, not killed, exited 0; the same Graph three ways, and it is C's
    recorded Graph from the pair fit confirm."""
    return (r.get("locked") is True and "killed" in r and r["killed"] is None and r.get("returncode") == 0
            and r.get("builds_agree") is True and r.get("copy_same") is True and r.get("same_as_known") is True)


def accounted(r: dict) -> bool:
    return isinstance(r.get("accounted"), (int, float)) and 0.98 <= r["accounted"] <= 1.01


def measured(r: dict) -> bool:
    return isinstance(r.get("steps_s"), dict) and isinstance(r.get("build_s"), (int, float)) and r["build_s"] > 0


def direct(r: dict) -> float:
    """The weighing's seconds over the build's, from the row's seconds (to 1e-4 s), not its rounded shares, as the
    direct measurement's scorer did."""
    return (r["steps_s"]["weigh_v"] + r["steps_s"].get("weigh_fallback", 0.0)) / r["build_s"]


def fallbacks(rs: list[dict]) -> int:
    return sum(r.get("counts", {}).get("fallback_agents", 0) for r in rs)


def step_medians(rs: list[dict]) -> dict[str, float]:
    """Every step's median share of the build, from the rows' seconds (spec decision 5)."""
    return {k: statistics.median(r["steps_s"][k] / r["build_s"] for r in rs) for k in rs[0]["steps_s"]}


def largest_other(r: dict) -> tuple[str, float]:
    return max(((k, x / r["build_s"]) for k, x in r["steps_s"].items() if k not in WEIGHING), key=lambda kv: kv[1])


def complete(rows: list[dict], what: str) -> tuple[dict[int, dict], list[str]]:
    runs = by_run(rows)
    if len(runs) < len(RUNS):
        return runs, [f"{what}: not yet, rows for runs {sorted(set(RUNS) - set(runs))} are missing"]
    if not all(measured(r) for r in runs.values()):
        failed = "; ".join(str(r.get("failed", ""))[:80] for r in runs.values() if not measured(r))
        return runs, [f"{what}: a run has no measurement (failed): {failed}"]
    return runs, []


def predictions(rows: list[dict]) -> list[str]:
    runs, missing = complete(rows, "PREDICTIONS")
    if missing:
        return missing
    rs = list(runs.values())
    d = statistics.median(direct(r) for r in rs)
    lo, hi = PREDICTED["direct"]
    name, llo, lhi = PREDICTED["largest"]
    largest = [largest_other(r) for r in rs]
    peak = max(r.get("peak_mb", 1e9) for r in rs)
    held = [
        all(controls(r) for r in rs),
        all(accounted(r) for r in rs),
        all(abs(r["build_s"] / CONFIRM_C_S - 1) <= 0.03 for r in rs),
        lo <= d <= hi,
        all(k == name and llo <= x <= lhi for k, x in largest),
        peak < PREDICTED["peak_mb"],
        fallbacks(rs) == 0,
    ]
    said = [
        "every run inside the lock, not killed, exit 0, its two whole builds agreeing, its copy building the same "
        f"Graph, which is C's recorded Graph: {[controls(r) for r in rs]}",
        f"the steps account for the copy's time, 0.98 to 1.01: {[r.get('accounted') for r in rs]}",
        f"the build {[r['build_s'] for r in rs]} s, of the confirm's C {CONFIRM_C_S} s: "
        f"{[round(r['build_s'] / CONFIRM_C_S, 4) for r in rs]} (predicted within 0.03)",
        f"the direct share's median is {d:.5f} (each run {[round(direct(r), 5) for r in rs]}; predicted {lo} to {hi})",
        f"the largest other step in each run: {[(k, round(x, 4)) for k, x in largest]} (predicted {name}, {llo} to "
        f"{lhi})",
        f"largest peak {peak} MB (predicted under {PREDICTED['peak_mb']})",
        f"V hands {fallbacks(rs)} agents back to A across the runs (predicted 0)",
    ]
    return [f"{k}. {'HELD' if h else 'FAILED'}: {x}" for k, (h, x) in enumerate(zip(held, said), 1)]


def decide(rows: list[dict]) -> list[str]:
    """The rule (spec decisions 3 to 5): the median of the three runs' direct shares against the bar, every run's
    controls holding; every step's median share reported either way."""
    runs, missing = complete(rows, "NEXT COST")
    if missing:
        return missing
    rs = list(runs.values())
    if not all(controls(r) and accounted(r) for r in rs):
        return ["NEXT COST: a run's controls failed (spec decision 3; predictions 1 and 2), so these rows decide "
                "nothing"]
    d = statistics.median(direct(r) for r in rs)
    each = ", ".join(f"run {k} {direct(r):.5f}" for k, r in sorted(runs.items()))
    close = f", within {CLOSE} of the bar" if abs(d - BAR) <= CLOSE else ""
    if fallbacks(rs):  # A's fallback is weighing too, and is in the share
        close += f"; A's fallback weighed {fallbacks(rs)} agents, counted as weighing"
    medians = step_medians(rs)
    table = "STEP MEDIANS (share of the build): " + ", ".join(f"{k} {x:.4f}" for k, x in medians.items())
    if d >= BAR:
        return [f"NEXT COST: the weighing's direct share {d:.5f} by the median of runs 1 to 3 (each alone: {each}"
                f"{close}) is at least {BAR}: the weighing needs a port, and a spec for it in Rust follows", table]
    others = {k: x for k, x in medians.items() if k not in WEIGHING}
    nxt = max(others, key=lambda k: others[k])
    return [f"NEXT COST: the weighing's direct share {d:.5f} by the median of runs 1 to 3 (each alone: {each}{close}) "
            f"is under {BAR}: the weighing stays in Python, written down; the next cost is the largest other step, "
            f"{nxt}, {others[nxt]:.4f} of the build by its median", table]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
