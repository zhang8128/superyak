"""Scores the weighing's share (README.md) against its 6 predictions and spec decision 7, in words. Written and
committed before any of its rows existed. From the repository root:

    python docs/superpowers/results/2026-12-03-maps-weigh-share/score_share.py \
        docs/superpowers/results/2026-12-03-maps-weigh-share/share_pi.jsonl
"""
from __future__ import annotations

import json
import statistics
import sys

CONFIRM_V_S = 258.0595  # the confirm's V at 100,000, seed 9813, run 1
CEILING_W_S, CEILING_WS_S = 188.6712, 102.003  # the ceiling's W and WS at 100,000, seed 9701
BAR, BAND = 0.30, 0.03  # decision 7: a Rust spec if the weighing is at least 0.3 of the build; 3 points re-run


def load(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def run_times(rows: list[dict], run: int) -> dict | None:
    """One run's seconds: V's graph_s (the faster of its two builds), and the faster of the two W and WS processes."""
    mine = [r for r in rows if r.get("run") == run and "graph_s" in r]
    got = {w: [r["graph_s"] for r in mine if r["what"] == w] for w in ("V", "W", "WS")}
    if len(got["V"]) != 1 or len(got["W"]) != 2 or len(got["WS"]) != 2:
        return None
    return {w: min(t) for w, t in got.items()}


def shares(t: dict) -> dict:
    return {"weighing": 1 - t["W"] / t["V"], "similarities": (t["W"] - t["WS"]) / t["V"], "rest": t["WS"] / t["V"]}


def predictions(rows: list[dict]) -> list[str]:
    t = run_times(rows, 1)
    if t is None:
        return ["PREDICTIONS: not yet, a run 1 row is missing"]
    one = [r for r in rows if r.get("run") == 1]
    v = next(r for r in one if r["what"] == "V")
    stubs = [r for r in one if r["what"] in ("W", "WS")]
    s = shares(t)
    held = [
        v.get("same_as_p") is True and v.get("builds_agree") is True,
        abs(t["V"] / CONFIRM_V_S - 1) <= 0.05,
        len({r.get("pairs") for r in stubs}) == 1 and stubs[0].get("pairs", 0) > v.get("pairs", 0)
        and abs(t["W"] / CEILING_W_S - 1) <= 0.05 and abs(t["WS"] / CEILING_WS_S - 1) <= 0.05,
        0.22 <= s["weighing"] <= 0.32,
        0.28 <= s["similarities"] <= 0.40 and 0.34 <= s["rest"] <= 0.46,
        all(not r.get("killed") and r.get("returncode") == 0 and r.get("peak_mb", 1e9) < 3500 for r in one),
    ]
    said = [
        f"V's Graph is P's (same_as_p {v.get('same_as_p')}), its builds agree {v.get('builds_agree')}",
        f"V {t['V']:.2f} s, {t['V'] / CONFIRM_V_S:.4f} of the confirm's {CONFIRM_V_S} s",
        f"W {t['W']:.2f} s ({t['W'] / CEILING_W_S:.4f} of the ceiling's), WS {t['WS']:.2f} s "
        f"({t['WS'] / CEILING_WS_S:.4f}), stub pairs {sorted({r.get('pairs', -1) for r in stubs})}, "
        f"V's {v.get('pairs')}",
        f"the weighing's share 1 - W / V is {s['weighing']:.4f}",
        f"the similarities' share {s['similarities']:.4f}, the rest's {s['rest']:.4f}",
        f"largest peak {max(r.get('peak_mb', 0) for r in one)} MB, killed or failed "
        f"{sum(bool(r.get('killed')) or r.get('returncode') != 0 for r in one)}",
    ]
    return [f"{k}. {'HELD' if h else 'FAILED'}: {x}" for k, (h, x) in enumerate(zip(held, said), 1)]


def decide(rows: list[dict]) -> list[str]:
    """Decision 7: run 1's shares, or each share's median over runs 1 to 3 once all three are in."""
    runs = [run_times(rows, k) for k in (1, 2, 3)]
    if runs[0] is None:
        return ["DECISION 7: not yet, a run 1 row is missing"]
    v_pairs = {r.get("pairs") for r in rows if r.get("what") == "V"}
    stub_pairs = {r.get("pairs") for r in rows if r.get("what") in ("W", "WS")}
    if stub_pairs & v_pairs:  # a stub that took ties every candidate and keeps more pairs than V (the ceiling's README)
        return ["DECISION 7: a stub kept V's pairs, so it never ran (graph_capped's default isn't P's arm?): "
                "these rows decide nothing"]
    full = all(r is not None for r in runs)
    numbered = [(k, shares(r)) for k, r in zip((1, 2, 3), runs) if r is not None]
    each = [x for _, x in numbered]
    s = {k: statistics.median(x[k] for x in each) if full else each[0][k] for k in ("weighing", "similarities", "rest")}
    how = "the median of runs 1 to 3" if full else "run 1"
    alone = ", ".join(f"run {k} {x['weighing']:.4f}" for k, x in numbered)
    if len(each) > 1:  # each run's own share beside the median, so a reader sees whether it sits on the edge
        how += f" (each alone: {alone})"
    if not full and abs(s["weighing"] - BAR) <= BAND:
        return [f"DECISION 7: the weighing's share {s['weighing']:.4f} by run 1 is within 3 points of {BAR}: "
                "run `again`; run 1 decides nothing yet"]
    nxt = max(("similarities", "rest"), key=lambda k: s[k])
    if s["weighing"] >= BAR:
        return [f"DECISION 7: the weighing's share {s['weighing']:.4f} by {how} is at least {BAR}: a Rust spec follows"]
    return [f"DECISION 7: the weighing's share {s['weighing']:.4f} by {how} is under {BAR}: the weighing no longer "
            f"needs a port, written down; the next cost is the {nxt}, {s[nxt]:.4f} of V's build"]


if __name__ == "__main__":
    rows = load(sys.argv[1])
    print("\n".join(predictions(rows) + decide(rows)))
