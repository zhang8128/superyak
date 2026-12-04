"""One run of the next cost (README.md; spec docs/superpowers/specs/2026-12-04-maps-next-cost.md): `scale.graph`'s
build at one seed and size, timed whole and step by step in one process. The world is the solve runs' (world.nested at
noise 1e-3, the anchor from the 50-agent world of the same seed), unshifted. Prints one JSON row.

    PYTHONPATH=. python next_cost_build.py <seed> <agents> [a known graph_sha256]

First `scale.graph` builds twice, whole; the faster is the build's time. Then `copy` runs its steps (graph_capped at
scale.K and scale.M, weighing V, each pair fitted alone by the closed form) one agent at a time, a timer around each
step, and builds the same Graph, which is a control (spec decision 3). The steps are the direct measurement's twelve
(results/2026-12-03-maps-weigh-direct/direct_build.py), with the closed form wherever the build calls the similarity:
in place and in assemble_similarity. W's loop isn't run (spec decision 2). The direct share is the weighing's time over
the build's: `_weighed_at_once`'s, and A's fallback for any agent V hands back. The copy streams the draw, as
graph_capped does, so it holds no more than graph_capped holds.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import defaultdict

from swarm.maps import fits, partners as pa, scale, stages as st, world
from swarm.ports import show

SMALL, NOISE = 50, 1e-3
STEPS = ("check", "holders", "draw", "gather", "weigh_v", "weigh_fallback", "topk", "near", "place", "assemble_sort",
         "assemble_similarity", "assemble_shared")
SIMILARITY = st.pair_similarity_closed  # what scale.graph passes graph_capped (decision 9 of the pair fit spec)


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()).hexdigest()


def copy(maps: list, anchor: int, seed: int) -> tuple[st.Graph, dict, dict]:
    """scale.graph(maps, anchor, seed)'s steps with a timer around each."""
    clock = time.perf_counter
    t = dict.fromkeys(STEPS, 0.0)
    n: dict[str, int] = defaultdict(int)
    t0 = clock()
    maps = pa._maps(maps)
    st._checked_maps(maps)
    st._stations_in_order(maps)
    t["check"] += clock() - t0
    t0 = clock(); held_by = pa.holders(maps); t["holders"] += clock() - t0
    draws = pa._draw(maps, held_by, scale.M, seed)
    kept: set[tuple[int, int]] = set()
    while True:
        t0 = clock(); item = next(draws, None); t["draw"] += clock() - t0
        if item is None:
            break
        a, drawn = item
        n["drawn"] += len(drawn)
        t0 = clock()
        weighed = [(b, s) for b in drawn if len(s := pa._shared(maps, a, b)) >= 2]
        t["gather"] += clock() - t0
        n["weighed"] += len(weighed)
        t0 = clock(); at = pa._weighed_at_once(maps, a, weighed); t["weigh_v"] += clock() - t0
        if at is None:  # V sends this agent to A, as _weighed does
            n["fallback_agents"] += 1
            t0 = clock()
            at = [(st._weigh_checked(f"the pair ({show(min(a, b))}, {show(max(a, b))})", ((a, maps[a]), (b, maps[b])),
                                     s), b) for b, s in weighed]
            t["weigh_fallback"] += clock() - t0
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


def main(seed: int, agents: int, known: str | None) -> dict:
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    maps = world.nested(seed, agents, NOISE).maps
    whole, hashes = [], []
    for _ in range(2):
        t0 = time.perf_counter()
        g = scale.graph(maps, anchor, seed)
        whole.append(time.perf_counter() - t0)
        hashes.append(sha(g))
        placed, pairs = len(g.agents), len(g.pairs)
        del g
    c0 = time.perf_counter()
    g, t, counts = copy(maps, anchor, seed)
    copy_s = time.perf_counter() - c0
    copy_sha = sha(g)
    del g
    build = min(whole)
    steps = sum(t.values())
    weighing = t["weigh_v"] + t["weigh_fallback"]  # V's weighing, and A's for an agent V hands back
    row = {"seed": seed, "agents": agents, "noise": NOISE, "build_s": round(build, 4),
           "whole_s": [round(x, 4) for x in whole], "placed": placed, "pairs": pairs, "graph_sha256": hashes[0],
           "builds_agree": hashes[0] == hashes[1], "copy_same": copy_sha == hashes[0], "copy_s": round(copy_s, 4),
           "steps_sum_s": round(steps, 4), "accounted": round(steps / copy_s, 4),
           "steps_s": {k: round(x, 4) for k, x in t.items()},
           "share_of_build": {k: round(x / build, 4) for k, x in t.items()},
           "direct_share": round(weighing / build, 4), "counts": counts}
    if known is not None:
        row["same_as_known"] = hashes[0] == known
    return row


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit("usage: next_cost_build.py <seed> <agents> [a known graph_sha256]")
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3] if len(sys.argv) == 4 else None)))
