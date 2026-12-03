"""One cell of the weighing's development run (README.md): the capped graph built twice with one arm, on the ceiling's
world (world.nested at noise 1e-3, the anchor from the 50-agent world of the same seed, graph_capped at k = 20 and
m = 4 drawn with the seed), every position shifted by the same complex number in each agent's own frame. Prints one
JSON row.

    PYTHONPATH=. python weigh_dev_build.py <seed> <agents> <shift: 0|1e6|1e9> <arm: P|A|V> [P's graph_sha256]

The row's graph_s is the faster of the two builds; both are kept. Its graph_sha256 hashes the Graph (agents, anchor,
pairs, tree, shared, by repr, so every float to its last bit). Given P's hash for the same cell, an arm whose Graph
differs builds P again, untimed, and reports how many kept pairs differ, the largest difference in u and v over the
pairs both keep, and, for the unshifted world only, the fit's error beside P's (spec decision 5).
"""
from __future__ import annotations

import hashlib
import json
import sys
import time

from swarm.maps import fits, partners as pa, stages as st, world

K, M, SMALL, NOISE = 20, 4, 50, 1e-3
SHIFTS = {"0": 0j, "1e6": 1e6 * (1 + 1j), "1e9": 1e9 * (1 - 1j)}  # as tests/swarm/test_maps_weighing.py shifts


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()).hexdigest()


def kept(g: st.Graph) -> dict:
    """Each kept pair by its two agents' indices in the world, with its (u, v)."""
    return {(min(g.agents[i], g.agents[j]), max(g.agents[i], g.agents[j])): (u, v) for i, j, u, v in g.pairs}


def fit_error(w: world.World, g: st.Graph, evaluated: list) -> float:
    """The solve runs' fit (rotations, then scales and offsets by the anchored solve, D) and its error."""
    z = st.rotations_sheaf_sparse(g) * st.scales_log(g, solve=st._anchored_solve)
    return fits.error(w, g, z, st.offsets_global_pairs(g, z, solve=st._anchored_solve), evaluated)


def main(seed: int, agents: int, shift: str, arm: str, p_sha: str | None) -> dict:
    if shift not in SHIFTS or arm not in pa.WEIGHINGS:
        raise SystemExit(f"the shift must be one of {sorted(SHIFTS)} and the arm one of {pa.WEIGHINGS}")
    small = world.nested(seed, SMALL, NOISE)
    anchor = fits.anchor(small.maps)
    w = world.nested(seed, agents, NOISE)
    c = SHIFTS[shift]
    maps = w.maps if c == 0 else [{s: p + c for s, p in m.items()} for m in w.maps]  # shift 0: the world's own
    row: dict = {"seed": seed, "agents": agents, "noise": NOISE, "shift": shift, "arm": arm}
    times, hashes = [], []
    for _ in range(2):
        t0 = time.perf_counter()
        g = pa.graph_capped(maps, anchor, K, M, seed, weighing=arm)
        times.append(round(time.perf_counter() - t0, 4))
        hashes.append(sha(g))
    row.update(graph_s=min(times), builds_s=times, placed=len(g.agents), pairs=len(g.pairs), graph_sha256=hashes[0],
               builds_agree=hashes[0] == hashes[1])
    if p_sha is not None:
        row["same_as_p"] = hashes[0] == p_sha
        if hashes[0] != p_sha:
            p = pa.graph_capped(maps, anchor, K, M, seed)
            mine, theirs = kept(g), kept(p)
            both = mine.keys() & theirs.keys()
            row.update(pairs_differ=len(mine.keys() ^ theirs.keys()),
                       uv_max_diff=max((max(abs(mine[q][0] - theirs[q][0]), abs(mine[q][1] - theirs[q][1]))
                                        for q in both), default=None))
            if shift == "0":
                evaluated = list(st.graph(small.maps, anchor).agents)
                row.update(error=fit_error(w, g, evaluated), p_error=fit_error(w, p, evaluated))
    return row


if __name__ == "__main__":
    args = sys.argv[1:]
    print(json.dumps(main(int(args[0]), int(args[1]), args[2], args[3], args[4] if len(args) > 4 else None),
                     default=str), flush=True)
