"""Exploratory, not registered: the ceiling of weighing over arrays, for the weighing's spec. The maps are laid out once
as compressed rows (each agent's stations sorted, as integers, with their positions); then each agent's candidates are
gathered and weighed in numpy with no Python loop over stations. Its answer is checked against V's on every agent
(today's path: the copy's gather, then `_weighed_at_once`): the same candidates, in the same order, with the same w bit
for bit. Times V's gather + weighing against the layout's build + the arrays' gather + weighing. Same world and draw as
the next cost (results/2026-12-04-maps-next-cost). Prints one JSON row.

    PYTHONPATH=. python arrays_ceiling.py <seed> <agents>
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

from swarm.maps import partners as pa, scale, stages as st, world


def layout(maps):
    """Compressed rows: agent a's stations are code[ptr[a]:ptr[a+1]], sorted, and their positions pos[...]."""
    names = sorted(set().union(*maps))
    number = {s: i for i, s in enumerate(names)}
    ptr = np.zeros(len(maps) + 1, dtype=np.int64)
    codes, positions = [], []
    for a, held in enumerate(maps):
        keys = sorted(held)  # as _shared sorts a pair's stations
        codes.extend(number[s] for s in keys)
        positions.extend(complex(held[s]) for s in keys)
        ptr[a + 1] = len(codes)
    return names, ptr, np.array(codes, dtype=np.int64), np.array(positions, dtype=np.complex128)


def weigh_arrays(a, drawn, ptr, code, pos, slot):
    """(w, b) for each candidate b sharing 2 or more stations with a, in drawn's order, by V's arithmetic; None where V
    would hand the agent back. `slot` is a scratch array of -1s, one per station, returned as it came."""
    mine_lo, mine_hi = ptr[a], ptr[a + 1]
    slot[code[mine_lo:mine_hi]] = np.arange(mine_lo, mine_hi)
    try:
        d = np.asarray(drawn, dtype=np.int64)
        if d.size == 0:
            return []
        lengths = ptr[d + 1] - ptr[d]
        owner = np.repeat(np.arange(d.size), lengths)
        idx = np.repeat(ptr[d] - np.concatenate(([0], np.cumsum(lengths)[:-1])), lengths) + np.arange(lengths.sum())
        at_a = slot[code[idx]]
        hit = at_a >= 0
        counts = np.bincount(owner[hit], minlength=d.size)
        keep = hit & (counts[owner] >= 2)
        if not keep.any():
            return []
        mine, theirs = pos[at_a[keep]], pos[idx[keep]]
        sizes = counts[counts >= 2]
        starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))
        spreads = []
        with np.errstate(all="ignore"):
            for p in (mine, theirs):
                spread = np.add.reduceat(np.abs(p - np.repeat(np.add.reduceat(p, starts) / sizes, sizes)) ** 2,
                                         starts)
                if not ((spread >= pa.SPREAD_LOW) & (spread <= pa.SPREAD_HIGH)
                        & (spread > pa.SPREAD_SHARE * np.add.reduceat(np.abs(p) ** 2, starts))).all():
                    return None
                spreads.append(spread)
            w = 1 / (1 / spreads[0] + 1 / spreads[1])
        return [(float(x), int(b)) for x, b in zip(w, d[counts >= 2])]
    finally:
        slot[code[mine_lo:mine_hi]] = -1


def main(seed: int, agents: int) -> dict:
    maps = pa._maps(world.nested(seed, agents, 1e-3).maps)
    st._checked_maps(maps)
    held_by = pa.holders(maps)
    clock = time.perf_counter
    t0 = clock()
    names, ptr, code, pos = layout(maps)
    build_s = clock() - t0
    slot = np.full(len(names), -1, dtype=np.int64)
    v_s = arrays_s = 0.0
    mismatch = handed_back = 0
    for a, drawn in pa._draw(maps, held_by, scale.M, seed):
        t0 = clock()
        weighed = [(b, s) for b in drawn if len(s := pa._shared(maps, a, b)) >= 2]
        v = pa._weighed_at_once(maps, a, weighed)
        t1 = clock()
        x = weigh_arrays(a, drawn, ptr, code, pos, slot)
        t2 = clock()
        v_s += t1 - t0
        arrays_s += t2 - t1
        mismatch += v != x
        handed_back += v is None
    return {"seed": seed, "agents": agents, "stations": len(names), "entries": int(ptr[-1]),
            "v_gather_weigh_s": round(v_s, 4), "layout_s": round(build_s, 4), "arrays_gather_weigh_s": round(arrays_s, 4),
            "arrays_over_v": round((build_s + arrays_s) / v_s, 4), "mismatches": mismatch, "handed_back": handed_back}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]))))
