"""Exploratory, not registered: where V's weighing spends its time inside `_weighed_at_once`, for the weighing's Rust
spec. Same world and draw as the next cost's copy (results/2026-12-04-maps-next-cost/next_cost_build.py). For each
agent, a copy of `_weighed_at_once` with a timer around each of its parts; its answer is checked against the real
function's on every agent (computed untimed). Prints one JSON row.

    PYTHONPATH=. python split_weigh.py <seed> <agents>
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

from swarm.maps import fits, partners as pa, scale, stages as st, world

PARTS = ("index", "positions", "math", "out")


def split(maps, a, weighed, t):
    clock = time.perf_counter
    if not weighed:
        return []
    t0 = clock()
    sizes = np.array([len(stations) for _, stations in weighed])
    starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))
    t1 = clock(); t["index"] += t1 - t0
    held = maps[a]
    mine = np.array([complex(held[s]) for _, stations in weighed for s in stations])
    theirs = np.array([complex(maps[b][s]) for b, stations in weighed for s in stations])
    t2 = clock(); t["positions"] += t2 - t1
    spreads = []
    with np.errstate(all="ignore"):
        for p in (mine, theirs):
            spread = np.add.reduceat(np.abs(p - np.repeat(np.add.reduceat(p, starts) / sizes, sizes)) ** 2, starts)
            if not ((spread >= pa.SPREAD_LOW) & (spread <= pa.SPREAD_HIGH)
                    & (spread > pa.SPREAD_SHARE * np.add.reduceat(np.abs(p) ** 2, starts))).all():
                t["math"] += clock() - t2
                return None
            spreads.append(spread)
        w = 1 / (1 / spreads[0] + 1 / spreads[1])
    t3 = clock(); t["math"] += t3 - t2
    out = [(float(x), b) for x, (b, _) in zip(w, weighed)]
    t["out"] += clock() - t3
    return out


def main(seed: int, agents: int) -> dict:
    maps = pa._maps(world.nested(seed, agents, 1e-3).maps)
    st._checked_maps(maps)
    held_by = pa.holders(maps)
    t = dict.fromkeys(PARTS, 0.0)
    whole = 0.0
    entries = weighed_n = agents_v = handed_back = mismatch = 0
    for a, drawn in pa._draw(maps, held_by, scale.M, seed):
        weighed = [(b, s) for b in drawn if len(s := pa._shared(maps, a, b)) >= 2]
        t0 = time.perf_counter()
        mine = split(maps, a, weighed, t)
        whole += time.perf_counter() - t0
        real = pa._weighed_at_once(maps, a, weighed)
        mismatch += mine != real
        weighed_n += len(weighed)
        entries += sum(len(s) for _, s in weighed)
        agents_v += 1
        handed_back += real is None
    return {"seed": seed, "agents": agents, "split_s": {k: round(v, 4) for k, v in t.items()},
            "split_whole_s": round(whole, 4), "share_of_weigh": {k: round(v / whole, 4) for k, v in t.items()},
            "weighed_pairs": weighed_n, "station_entries": entries, "agents_drawn": agents_v, "handed_back": handed_back,
            "mismatches": mismatch}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]))))
