"""Scores the weighing's direct share (README.md) against its 9 predictions and its rule, in words. Written and
committed before any of the Pi's rows existed. From the repository root:

    python docs/superpowers/results/2026-12-03-maps-weigh-direct/score_direct.py \
        docs/superpowers/results/2026-12-03-maps-weigh-direct/direct_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

CONFIRM_V_S = 258.0595  # the confirm's V at 100,000, seed 9813, run 1
STUB_WAY = 0.2828  # decision 7's weighing share, 1 - W / V, by the median of its three runs
BAR, CLOSE = 0.30, 0.03  # a Rust spec if the direct share's median is at least 0.3; within 3 points is said to be close
RUNS = (1, 2, 3)
WEIGHING = ("weigh_v", "weigh_fallback")  # V's weighing and its fallback to A, which are not "other" steps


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
    """Prediction 1 for one row: the same Graph three ways, P's on the Pi, inside the lock, finished."""
    return (r.get("builds_agree") is True and r.get("copy_same") is True and r.get("same_as_p") is True
            and r.get("locked") is True and r.get("returncode") == 0 and not r.get("killed"))


def accounted(r: dict) -> bool:
    return isinstance(r.get("accounted"), (int, float)) and 0.98 <= r["accounted"] <= 1.01


def direct(r: dict) -> float:
    """The weighing's seconds over V's, from the row's seconds (to 1e-4 s), not its rounded shares, so the bar
    meets a value rounded by at most about 1e-6 (Rio Grande, e5d1af4b). The weighing is V's and A's fallback."""
    return (r["steps_s"]["weigh_v"] + r["steps_s"].get("weigh_fallback", 0.0)) / r["v_s"]


def fallbacks(rs: list[dict]) -> int:
    return sum(r.get("counts", {}).get("fallback_agents", 0) for r in rs)


def other_steps(r: dict) -> dict[str, float]:
    return {k: v for k, v in r.get("share_of_v", {}).items() if k not in WEIGHING}


def median_of(runs: dict[int, dict], key: str) -> float:
    return statistics.median(r[key] for r in runs.values())


def predictions(rows: list[dict]) -> list[str]:
    runs = by_run(rows)
    if len(runs) < len(RUNS):
        return [f"PREDICTIONS: not yet, rows for runs {sorted(set(RUNS) - set(runs))} are missing"]
    rs = list(runs.values())
    if not all("steps_s" in r and "v_s" in r for r in rs):
        failed = "; ".join(str(r.get("failed", ""))[:80] for r in rs if "steps_s" not in r)
        return [f"PREDICTIONS: a run has no measurement (failed): {failed}"]
    d = statistics.median(direct(r) for r in rs)
    w, est = (median_of(runs, k) for k in ("w_loop_share", "stub_way_estimate"))
    largest = [max(other_steps(r).items(), key=lambda kv: kv[1]) for r in rs]
    held = [
        all(controls(r) for r in rs),
        all(accounted(r) for r in rs),
        all(abs(r["v_s"] / CONFIRM_V_S - 1) <= 0.03 for r in rs),
        0.29 <= d <= 0.34,
        0.015 <= w <= 0.035,
        all(k == "assemble_similarity" and 0.28 <= x <= 0.42 for k, x in largest),
        max(r.get("peak_mb", 1e9) for r in rs) < 4000,
        0.27 <= est <= 0.31,
        fallbacks(rs) == 0,
    ]
    said = [
        "every run's two whole builds agree, its copy builds the same Graph, the Graph is P's, inside the lock, "
        f"finished: {[controls(r) for r in rs]}",
        f"the steps and W's loop account for the copy's time: {[r.get('accounted') for r in rs]}",
        f"V {[r['v_s'] for r in rs]} s, of the confirm's {CONFIRM_V_S} s: "
        f"{[round(r['v_s'] / CONFIRM_V_S, 4) for r in rs]}",
        f"the direct share's median is {d:.5f} (each run {[round(direct(r), 5) for r in rs]})",
        f"W's loop's median share is {w:.4f} (each run {[r['w_loop_share'] for r in rs]})",
        f"the largest other step in each run: {[(k, x) for k, x in largest]}",
        f"largest peak {max(r.get('peak_mb', 0) for r in rs)} MB",
        f"the stub way's estimate, (V's weighing - W's loop) / V, has median {est:.4f}, beside decision 7's "
        f"{STUB_WAY}",
        f"V hands {fallbacks(rs)} agents back to A across the runs",
    ]
    return [f"{k}. {'HELD' if h else 'FAILED'}: {x}" for k, (h, x) in enumerate(zip(held, said), 1)]


def decide(rows: list[dict]) -> list[str]:
    """The rule (README.md): the median of the three runs' direct shares against the bar, the controls holding."""
    runs = by_run(rows)
    if len(runs) < len(RUNS):
        return [f"DIRECT SHARE: not yet, rows for runs {sorted(set(RUNS) - set(runs))} are missing"]
    rs = list(runs.values())
    if not all("steps_s" in r and "v_s" in r for r in rs) or not all(controls(r) and accounted(r) for r in rs):
        return ["DIRECT SHARE: a run's controls failed (predictions 1 and 2), so the copy didn't measure the build: "
                "these rows decide nothing"]
    d = statistics.median(direct(r) for r in rs)
    each = ", ".join(f"run {k} {direct(r):.5f}" for k, r in sorted(runs.items()))
    close = f", within {CLOSE} of the bar" if abs(d - BAR) <= CLOSE else ""
    if fallbacks(rs):  # A's fallback is weighing too, and is in the share (Rio Grande, e5d1af4b)
        close += f"; A's fallback weighed {fallbacks(rs)} agents, counted as weighing"
    if d >= BAR:
        return [f"DIRECT SHARE: the weighing's direct share {d:.5f} by the median of runs 1 to 3 (each alone: {each}"
                f"{close}) is at least {BAR}: the weighing needs a port, and a spec for it in Rust follows"]
    medians = {k: statistics.median(other_steps(r).get(k, 0.0) for r in rs) for k in other_steps(rs[0])}
    nxt = max(medians, key=lambda k: medians[k])
    return [f"DIRECT SHARE: the weighing's direct share {d:.5f} by the median of runs 1 to 3 (each alone: {each}"
            f"{close}) is under {BAR}: the weighing stays in Python, written down; the next cost is the largest other "
            f"step, {nxt}, {medians[nxt]:.4f} of V's build by its median"]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
