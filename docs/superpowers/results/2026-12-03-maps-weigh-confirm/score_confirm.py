"""Scores the confirm's rows (README.md) against its 6 predictions and decision 8, in words. Written and committed
before any row at 100,000 existed; the rows at 36,450 had been read. From the repository root:

    python docs/superpowers/results/2026-12-03-maps-weigh-confirm/score_confirm.py \
        docs/superpowers/results/2026-12-03-maps-weigh-confirm/weigh_confirm_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

SIZES = (36450, 100000)
CEILING_P_S = 613.46  # the ceiling's P at 100,000 on the Pi, seed 9701, one build
BAR_A, BAR_V, BAND = 0.90, 0.85, 0.03  # decision 8: at least 10% and 15% faster; 3 points either side re-runs


def load(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def times(rows: list[dict], agents: int) -> dict:
    """Each arm's graph_s at that size by run: {arm: {run: seconds}}."""
    out: dict = {}
    for r in rows:
        if r.get("agents") == agents and "graph_s" in r:
            out.setdefault(r["arm"], {})[r["run"]] = r["graph_s"]
    return out


def decide(rows: list[dict]) -> list[str]:
    """Decision 8 at 100,000: run 1's times, or each arm's median over runs 1 to 3 once all three are in."""
    at = [r for r in rows if r.get("agents") == 100000]
    t = times(rows, 100000)
    if not all(a in t and 1 in t[a] for a in "PAV"):
        return ["DECISION 8: not yet, a row at 100,000 is missing"]
    full = all(set(t[a]) >= {1, 2, 3} for a in "PAV")
    s = {a: statistics.median(t[a][k] for k in (1, 2, 3)) if full else t[a][1] for a in "PAV"}
    same = {a: all(r.get("same_as_p") is True for r in at if r["arm"] == a) for a in "AV"}
    how = "the median of runs 1 to 3" if full else "run 1"
    out, rerun = [], False
    a_p = s["A"] / s["P"]
    a_keeps = same["A"] and a_p <= BAR_A
    if not full and same["A"] and abs(a_p - BAR_A) <= BAND:
        rerun = True
    out.append(f"A / P {a_p:.4f} by {how}: " + ("A's Graph differs from P's, A fails" if not same["A"] else
               "A keeps its place" if a_keeps else "a tie, written down; P stays"))
    base = "A" if a_keeps else "P"
    v_b = s["V"] / s[base]
    if not full and same["V"] and abs(v_b - BAR_V) <= BAND:
        rerun = True
    out.append(f"V / {base} {v_b:.4f} by {how}: " + ("V's Graph differs from P's, V fails" if not same["V"] else
               "V keeps its place" if v_b <= BAR_V else f"a tie, written down; {base} stays"))
    if rerun:
        out.append("WITHIN 3 POINTS OF A BAR: run `again 100000`; run 1 decides nothing yet")
    return ["DECISION 8: " + line for line in out]


def predictions(rows: list[dict]) -> list[str]:
    one = [r for r in rows if r.get("run") == 1]
    t = {n: times(one, n) for n in SIZES}
    if not all(a in t[n] for n in SIZES for a in "PAV"):
        return ["PREDICTIONS: not yet, a run 1 row is missing"]
    r = {n: (t[n]["A"][1] / t[n]["P"][1], t[n]["V"][1] / t[n]["A"][1]) for n in SIZES}
    p100 = next(x for x in one if x["agents"] == 100000 and x["arm"] == "P")
    held = [
        all(x.get("same_as_p") is True for x in one if x["arm"] in "AV")
        and all(x.get("builds_agree") is True for x in one),
        p100.get("placed") == 100000 and abs(p100["graph_s"] / CEILING_P_S - 1) <= 0.15,
        0.80 <= r[100000][0] <= 0.90,
        0.45 <= r[100000][1] <= 0.65,
        abs(r[36450][0] - r[100000][0]) <= 0.03 and abs(r[36450][1] - r[100000][1]) <= 0.03,
        all(not x.get("killed") and x.get("returncode") == 0 and x.get("peak_mb", 1e9) < 3500 for x in one),
    ]
    said = [
        "every A and V row has P's Graph, every row's builds agree",
        f"P at 100,000 placed {p100.get('placed')}, {p100['graph_s']:.2f} s, {p100['graph_s'] / CEILING_P_S:.4f} of "
        f"the ceiling's {CEILING_P_S} s",
        f"A / P at 100,000 is {r[100000][0]:.4f}",
        f"V / A at 100,000 is {r[100000][1]:.4f}",
        f"at 36,450 A / P {r[36450][0]:.4f} and V / A {r[36450][1]:.4f}",
        f"largest peak {max(x.get('peak_mb', 0) for x in one)} MB, killed or failed "
        f"{sum(bool(x.get('killed')) or x.get('returncode') != 0 for x in one)}",
    ]
    return [f"{k}. {'HELD' if h else 'FAILED'}: {s}" for k, (h, s) in enumerate(zip(held, said), 1)]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
