"""EXPLORATORY, not registered: the ceiling of assembling scale.graph's kept pairs from the maps' layout.

The current assembly (graph_capped with fitting "each") fits each placed kept pair (a, b) by
st.pair_similarity_closed(maps[a], maps[b]) and lists its shared stations by partners._shared, one pair at a time.
L does both for every pair at once from layout.build's arrays: each side's row entries keyed pair * S + code (S the
stations; a row's codes increase, so the keys come out sorted), one searchsorted to find the shared entries, then the
closed form's sums by np.add.reduceat as partners._chunk_at_once makes them, 65,536 pairs at a time. No margins:
a ceiling.

    PYTHONPATH=<checkout> python assemble_ceiling.py <seed> <agents> [repeats]

Prints one JSON row: the current assembly's and L's best times over the repeats, the layout's build time (not in L's
time: N has built it already), whether L's shared stations are the Graph's exactly, and the largest gap in (u, v).
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

from swarm.maps import fits, layout, partners as pa, scale, stages as st, world

SMALL, NOISE = 50, 1e-3


def current(maps, order):
    pairs = [st.pair_similarity_closed(maps[a], maps[b]) for a, b in order]
    shared = [pa._shared(maps, a, b) for a, b in order]
    return pairs, shared


def rows(lay, agents):
    """For each agent in `agents` (an int64 array), its row's entries: the indices into code/pos, and which item."""
    start, size = lay.ptr[agents], lay.ptr[agents + 1] - lay.ptr[agents]
    item = np.repeat(np.arange(len(agents), dtype=np.int64), size)
    first = np.zeros(len(agents), dtype=np.int64)
    np.cumsum(size[:-1], out=first[1:])
    at = np.arange(int(size.sum()), dtype=np.int64) - np.repeat(first, size) + np.repeat(start, size)
    return at, item


CHUNK = pa.CHUNK  # 65,536 pairs at a time, as _fitted_at_once fits them
SPLIT = {"numeric": 0.0, "tuples": 0.0}


def from_layout(lay, A, B):
    pairs, shared = [], []
    for start in range(0, len(A), CHUNK):
        p, s = chunk(lay, A[start:start + CHUNK], B[start:start + CHUNK])
        pairs += p
        shared += s
    return pairs, shared


def chunk(lay, A, B):
    t0 = time.perf_counter()
    S = len(lay.stations)
    at_a, item_a = rows(lay, A)
    at_b, item_b = rows(lay, B)
    key_a = item_a * S + lay.code[at_a]
    key_b = item_b * S + lay.code[at_b]
    where = np.searchsorted(key_b, key_a)
    where[where == len(key_b)] = 0
    hit = key_b[where] == key_a
    near, far = lay.pos[at_a[hit]], lay.pos[at_b[where[hit]]]
    item, code = item_a[hit], lay.code[at_a[hit]]
    sizes = np.bincount(item, minlength=len(A))
    starts = np.zeros(len(A), dtype=np.int64)
    np.cumsum(sizes[:-1], out=starts[1:])
    fm, nm = np.add.reduceat(far, starts) / sizes, np.add.reduceat(near, starts) / sizes
    df, dn = far - np.repeat(fm, sizes), near - np.repeat(nm, sizes)
    sxx = np.add.reduceat(np.abs(df) ** 2, starts)
    num = np.add.reduceat(df.conjugate() * dn, starts)
    u = num / sxx
    v = nm - u * fm
    fitted = list(zip(u.tolist(), v.tolist()))
    t1 = time.perf_counter()
    names = np.asarray(lay.stations)[code]
    shared = list(map(tuple, map(np.ndarray.tolist, np.split(names, starts[1:]))))
    SPLIT["numeric"] += t1 - t0
    SPLIT["tuples"] += time.perf_counter() - t1
    return fitted, shared


def best(f, repeats):
    times, out = [], None
    for _ in range(repeats):
        t0 = time.perf_counter(); out = f(); times.append(time.perf_counter() - t0)
    return min(times), times, out


def main(seed: int, agents: int, repeats: int) -> dict:
    w = world.nested(seed, agents, NOISE)
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    g = scale.graph(w.maps, anchor, seed)
    maps = pa._maps(w.maps)
    order = [(g.agents[i], g.agents[j]) for i, j, _, _ in g.pairs]
    t0 = time.perf_counter(); lay = layout.build(maps); lay_s = time.perf_counter() - t0
    A = np.fromiter((a for a, _ in order), np.int64, len(order))
    B = np.fromiter((b for _, b in order), np.int64, len(order))
    ref = [(u, v) for _, _, u, v in g.pairs]
    ref_shared = [s for _, _, s in g.shared]
    c_s, c_times, (c_pairs, c_shared) = best(lambda: current(maps, order), repeats)
    current_is_graph = c_pairs == ref and c_shared == ref_shared
    del c_pairs, c_shared
    SPLIT.update(numeric=0.0, tuples=0.0)
    l_s, l_times, (l_pairs, l_shared) = best(lambda: from_layout(lay, A, B), repeats)
    split = {k: round(x / repeats, 4) for k, x in SPLIT.items()}
    gap = max(max(abs(u - x) / max(abs(x), 1.0), abs(v - y) / max(abs(y), 1.0)) for (u, v), (x, y) in zip(l_pairs, ref))
    return {"seed": seed, "agents": agents, "pairs": len(order), "current_s": round(c_s, 4),
            "current_times": [round(x, 4) for x in c_times], "layout_s": round(l_s, 4),
            "layout_times": [round(x, 4) for x in l_times], "layout_build_s": round(lay_s, 4),
            "speedup": round(c_s / l_s, 2), "current_is_graph": current_is_graph, "mean_split_s": split,
            "shared_exact": l_shared == ref_shared, "worst_relative_gap": gap,
            "entries": int(sum(map(len, l_shared)))}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 3)))
