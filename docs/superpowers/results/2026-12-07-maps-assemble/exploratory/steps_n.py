"""EXPLORATORY, not registered: scale.graph's build with arm N in place, timed step by step, to name the next cost.

A copy of results/2026-12-04-maps-next-cost/next_cost_build.py's `copy` with V's gather and weighing replaced by N's
calls, as partners.graph_capped makes them for weighing="N": layout.build once, then layout.weigh for each agent, and
A one pair at a time for an agent N hands back. Its Graph must be scale.graph's (the control). Prints one JSON row.

    PYTHONPATH=<checkout> python steps_n.py <seed> <agents>
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import defaultdict

from swarm.maps import fits, layout, partners as pa, scale, stages as st, world
from swarm.ports import show

SMALL, NOISE = 50, 1e-3
STEPS = ("check", "layout_build", "holders", "draw", "weigh_n", "weigh_fallback", "topk", "near", "place",
         "assemble_sort", "assemble_similarity", "assemble_shared")
SIMILARITY = st.pair_similarity_closed


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr(g).encode()).hexdigest()


def copy(maps: list, anchor: int, seed: int) -> tuple[st.Graph, dict, dict]:
    clock = time.perf_counter
    t = dict.fromkeys(STEPS, 0.0)
    n: dict[str, int] = defaultdict(int)
    t0 = clock()
    maps = pa._maps(maps)
    st._checked_maps(maps)
    st._stations_in_order(maps)
    t["check"] += clock() - t0
    t0 = clock(); laid = layout.build(maps); t["layout_build"] += clock() - t0
    t0 = clock(); held_by = pa.holders(maps); t["holders"] += clock() - t0
    draws = pa._draw(maps, held_by, scale.M, seed)
    kept: set[tuple[int, int]] = set()
    while True:
        t0 = clock(); item = next(draws, None); t["draw"] += clock() - t0
        if item is None:
            break
        a, drawn = item
        n["drawn"] += len(drawn)
        t0 = clock(); at = layout.weigh(laid, a, drawn); t["weigh_n"] += clock() - t0
        if at is None:  # N hands this agent back: A, one pair at a time, as _weighed does
            n["fallback_agents"] += 1
            t0 = clock()
            at = pa._weighed(maps, a, drawn, "A")
            t["weigh_fallback"] += clock() - t0
        n["weighed"] += len(at)
        t0 = clock()
        ranked = sorted((-x, b) for x, b in at)
        kept.update((min(a, b), max(a, b)) for _, b in ranked[:scale.K])
        t["topk"] += clock() - t0
    t0 = clock()
    near = defaultdict(list)
    for a, b in kept:
        near[a].append(b)
        near[b].append(a)
    t["near"] += clock() - t0
    t0 = clock(); agents, index, tree = st._place(maps, anchor, near, SIMILARITY); t["place"] += clock() - t0
    t0 = clock(); order = [(a, b) for a, b in sorted(kept) if a in index]; t["assemble_sort"] += clock() - t0
    t0 = clock()
    pairs = [(index[a], index[b], *SIMILARITY(maps[a], maps[b])) for a, b in order]
    t["assemble_similarity"] += clock() - t0
    t0 = clock(); shared = [(index[a], index[b], pa._shared(maps, a, b)) for a, b in order]
    t["assemble_shared"] += clock() - t0
    g = st.Graph(tuple(maps[a] for a in agents), agents, index[anchor], tuple(pairs), tree, tuple(shared))
    return g, t, dict(n, kept=len(kept))


def main(seed: int, agents: int) -> dict:
    w = world.nested(seed, agents, NOISE)
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    builds = []
    for _ in range(2):
        t0 = time.perf_counter(); g = scale.graph(w.maps, anchor, seed); builds.append(time.perf_counter() - t0)
    build = min(builds)
    t0 = time.perf_counter(); c, t, counts = copy(w.maps, anchor, seed); copy_s = time.perf_counter() - t0
    steps = sum(t.values())
    return {"seed": seed, "agents": agents, "build_s": round(build, 4), "builds_s": [round(x, 4) for x in builds],
            "copy_s": round(copy_s, 4), "accounted": round(steps / copy_s, 4), "same_graph": c == g,
            "graph_sha256": sha(g), "steps_s": {k: round(x, 4) for k, x in t.items()},
            "shares": {k: round(x / build, 4) for k, x in t.items()}, "counts": counts}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]))))
