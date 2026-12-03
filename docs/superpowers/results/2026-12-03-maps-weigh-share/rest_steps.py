"""Exploratory, not registered: V's graph build at one size, timed step by step in one process.

    PYTHONPATH=. python rest_steps.py <seed> <agents>

Controls: the step-by-step copy's Graph must hash as graph_capped's V build does, and its steps must add up to
about the whole build. Also times what the stubbed W build pays per weighed candidate on P's path (the pair's name
and a call to a constant), which V never pays, to estimate decision 7's stub bias at this size.
"""
from __future__ import annotations

import hashlib
import json
import resource
import sys
import time
from collections import defaultdict

from swarm.maps import fits, partners as pa, stages as st, world
from swarm.ports import show

K, M, SMALL, NOISE = 20, 4, 50, 1e-3


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()).hexdigest()


def main(seed: int, n: int) -> dict:
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    maps = world.nested(seed, n, NOISE).maps
    whole = []
    for _ in range(2):
        t0 = time.perf_counter()
        g = pa.graph_capped(maps, anchor, K, M, seed, weighing="V")
        whole.append(time.perf_counter() - t0)
    ref = sha(g)

    t: dict[str, float] = defaultdict(float)
    counts = defaultdict(int)
    c0 = time.perf_counter()
    t0 = time.perf_counter(); maps_ = pa._maps(maps); st._checked_maps(maps_); st._stations_in_order(maps_)
    t["check"] += time.perf_counter() - t0
    t0 = time.perf_counter(); held_by = pa.holders(maps_); t["holders"] += time.perf_counter() - t0
    t0 = time.perf_counter(); draws = list(pa._draw(maps_, held_by, M, seed)); t["draw"] += time.perf_counter() - t0
    kept: set[tuple[int, int]] = set()
    gathered = []
    for a, drawn in draws:
        counts["drawn"] += len(drawn)
        t0 = time.perf_counter()
        weighed = [(b, s) for b in drawn if len(s := pa._shared(maps_, a, b)) >= 2]
        t["gather"] += time.perf_counter() - t0
        counts["weighed"] += len(weighed)
        t0 = time.perf_counter(); at = pa._weighed_at_once(maps_, a, weighed); t["weigh_v"] += time.perf_counter() - t0
        if at is None:
            counts["fallback_agents"] += 1
            t0 = time.perf_counter()
            at = [(st._weigh_checked(f"the pair ({show(min(a, b))}, {show(max(a, b))})", ((a, maps_[a]), (b, maps_[b])),
                                     s), b) for b, s in weighed]
            t["weigh_fallback"] += time.perf_counter() - t0
        t0 = time.perf_counter()
        ws = sorted((-x, b) for x, b in at)
        kept.update((min(a, b), max(a, b)) for _, b in ws[:K])
        t["topk"] += time.perf_counter() - t0
        gathered.append((a, weighed))
    t0 = time.perf_counter()
    near = defaultdict(list)
    for a, b in kept:
        near[a].append(b); near[b].append(a)
    t["near"] += time.perf_counter() - t0
    t0 = time.perf_counter(); agents, index, tree = st._place(maps_, anchor, near, st.pair_similarity)
    t["place"] += time.perf_counter() - t0
    t0 = time.perf_counter(); order = [(a, b) for a, b in sorted(kept) if a in index]; t["assemble_sort"] += time.perf_counter() - t0
    t0 = time.perf_counter()
    pairs = [(index[a], index[b], *st.pair_similarity(maps_[a], maps_[b])) for a, b in order]
    t["assemble_similarity"] += time.perf_counter() - t0
    t0 = time.perf_counter(); shared = [(index[a], index[b], pa._shared(maps_, a, b)) for a, b in order]
    t["assemble_shared"] += time.perf_counter() - t0
    g2 = st.Graph(tuple(maps_[a] for a in agents), agents, index[anchor], tuple(pairs), tree, tuple(shared))
    copy_s = time.perf_counter() - c0

    stub = lambda name, sides, stations: 1.0  # noqa: E731  (W's constant, as ceiling_build.py sets it)
    t0 = time.perf_counter()
    for a, weighed in gathered:
        [(stub(f"the pair ({show(min(a, b))}, {show(max(a, b))})", ((a, maps_[a]), (b, maps_[b])), s), b)
         for b, s in weighed]
    p_stub = time.perf_counter() - t0

    v = min(whole)
    steps = sum(t.values())
    return {"seed": seed, "agents": n, "whole_s": [round(x, 4) for x in whole], "same_graph": sha(g2) == ref,
            "copy_s": round(copy_s, 4), "steps_sum_s": round(steps, 4),
            "steps_s": {k: round(x, 4) for k, x in t.items()}, "share_of_v": {k: round(x / v, 4) for k, x in t.items()},
            "p_stub_loop_s": round(p_stub, 4), "counts": dict(counts, kept=len(kept), pairs=len(g2.pairs)),
            "weigh_v_share": round(t["weigh_v"] / v, 4),
            "stub_method_weighing_share_est": round((t["weigh_v"] - p_stub) / v, 4),
            "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20, 1)}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]))))
