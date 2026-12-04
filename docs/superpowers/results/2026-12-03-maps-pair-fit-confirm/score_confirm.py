"""Scores the pair fit's confirm (README.md) against its 7 predictions and the spec's decision 8, in words. Written and
committed before any of the confirm's rows existed. From the repository root:

    python docs/superpowers/results/2026-12-03-maps-pair-fit-confirm/score_confirm.py \
        docs/superpowers/results/2026-12-03-maps-pair-fit-confirm/pair_fit_confirm_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

RUNS = (1, 2, 3)
ARMS = ("L", "C", "B")
REFERENCE_L_S = 258.060  # the weighing confirm's V at 100,000 on the Pi, seed 9813: L's build, by the median of 3
BAR_C, BAR_B = 0.90, 0.85  # decision 8: C at least 10% faster than L; B at least 15% faster than C (or L)


def load(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def builds(rows: list[dict]) -> dict:
    """Each arm's build row by run: {arm: {run: row}}."""
    out: dict = {}
    for r in rows:
        if r.get("kind") != "compare" and r.get("arm") in ARMS:
            out.setdefault(r["arm"], {})[r["run"]] = r
    return out


def compares(rows: list[dict]) -> dict:
    return {r["run"]: r for r in rows if r.get("kind") == "compare"}


def complete(rows: list[dict]) -> bool:
    b, c = builds(rows), compares(rows)
    return all(set(b.get(a, {})) >= set(RUNS) for a in ARMS) and set(c) >= set(RUNS)


def decide(rows: list[dict]) -> list[str]:
    """Decision 8: each arm's median graph_s over the three runs, and the pass condition in every run."""
    if not complete(rows):
        return ["DECISION 8: not yet, a row is missing"]
    b, c = builds(rows), compares(rows)
    s = {a: statistics.median(b[a][k]["graph_s"] for k in RUNS) for a in ARMS}
    passes = {a: all(c[k].get(f"{a}_vs_L_passes") is True for k in RUNS) for a in ("C", "B")}
    c_l = s["C"] / s["L"]
    c_keeps = passes["C"] and c_l <= BAR_C
    out = [f"medians: L {s['L']:.3f} s, C {s['C']:.3f} s, B {s['B']:.3f} s",
           f"C / L {c_l:.4f}: " + ("C fails the pass condition in a run" if not passes["C"] else
                                   "C keeps its place" if c_keeps else "a tie, written down; L stays")]
    base = "C" if c_keeps else "L"
    b_base = s["B"] / s[base]
    out.append(f"B / {base} {b_base:.4f}: " + ("B fails the pass condition in a run" if not passes["B"] else
                                               "B keeps its place" if b_base <= BAR_B else
                                               f"a tie, written down; {base} stays"))
    return ["DECISION 8: " + line for line in out]


def predictions(rows: list[dict]) -> list[str]:
    if not complete(rows):
        return ["PREDICTIONS: not yet, a row is missing"]
    b, c = builds(rows), compares(rows)
    every = [b[a][k] for a in ARMS for k in RUNS]
    agents = every[0]["agents"]
    s = {a: statistics.median(b[a][k]["graph_s"] for k in RUNS) for a in ARMS}
    spread = {a: max(b[a][k]["graph_s"] for k in RUNS) / min(b[a][k]["graph_s"] for k in RUNS) for a in ARMS}
    l_times = [b["L"][k]["graph_s"] for k in RUNS]
    build_peak = max(r.get("peak_mb", 1e9) for r in every)
    compare_peak = max(c[k].get("peak_mb", 1e9) for k in RUNS)
    procs = every + [c[k] for k in RUNS]
    held = [
        all(r.get("builds_agree") is True and r.get("placed") == agents for r in every)
        and len({r.get("pairs") for r in every}) == 1
        and all(c[k].get(f"{a}_vs_L_passes") is True for k in RUNS for a in ("C", "B")),
        all(b["B"][k].get("chunks_fell_back") == 0 for k in RUNS),
        all(abs(t / REFERENCE_L_S - 1) <= 0.10 for t in l_times),
        0.78 <= s["C"] / s["L"] <= 0.88,
        0.70 <= s["B"] / s["C"] <= 0.85,
        all(x <= 1.03 for x in spread.values()),
        all(not r.get("killed") and r.get("returncode") == 0 for r in procs) and build_peak < 3500
        and compare_peak < 1500,
    ]
    worst = max(c[k].get(f"{a}_vs_L_worst") or 0.0 for k in RUNS for a in ("C", "B"))
    said = [
        f"every build agrees with itself and places {agents}, pairs {sorted({r.get('pairs') for r in every})}, C and B "
        f"pass against L in every run (worst {worst:.3g})",
        f"B's chunks fallen back by run: {[b['B'][k].get('chunks_fell_back') for k in RUNS]} of "
        f"{b['B'][1].get('chunks')}",
        f"L's builds {l_times} s against {REFERENCE_L_S} s: {[round(t / REFERENCE_L_S, 4) for t in l_times]}",
        f"C / L by the medians is {s['C'] / s['L']:.4f}",
        f"B / C by the medians is {s['B'] / s['C']:.4f}",
        "each arm's slowest of three over its fastest: " + ", ".join(f"{a} {spread[a]:.4f}" for a in ARMS),
        f"largest build peak {build_peak} MB, largest compare peak {compare_peak} MB, killed or failed "
        f"{sum(bool(r.get('killed')) or r.get('returncode') != 0 for r in procs)}",
    ]
    stations = sorted({b[a][k].get("mean_stations") for a in ARMS for k in RUNS})
    return [f"{k}. {'HELD' if h else 'FAILED'}: {line}" for k, (h, line) in enumerate(zip(held, said), 1)] + [
        f"REPORTED: mean stations per kept pair {stations}"]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
