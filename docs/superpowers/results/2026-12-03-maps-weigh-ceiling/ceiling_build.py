"""One timed build of the capped graph for the weighing's ceiling (README.md): the solve runs' world and graph
(`../2026-12-03-maps-solve-dev/solve_dev.py`: world.nested at noise 1e-3, the anchor from the 50-agent world of the
same seed, graph_capped at k = 20 and m = 4 drawn with the seed), built once as it stands or with a stage replaced by a
constant. Prints one JSON row.

    PYTHONPATH=. python ceiling_build.py <seed> <agents> <P|W|WS>

P is the build as it stands. W replaces stages._weigh with a constant 1.0. WS replaces pair_similarity too, with
(1, 0). A stubbed build is timing only: every candidate ties, so its kept pairs differ from P's and are not used.
P's row carries a sha256 of its Graph (agents, anchor, pairs, tree, shared, by repr) for the arms that follow.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time

from swarm.maps import fits, partners as pa, stages as st, world

K, M, SMALL, NOISE = 20, 4, 50, 1e-3
STUBS = ("P", "W", "WS")


def main(seed: int, agents: int, stub: str) -> dict:
    if stub not in STUBS:
        raise SystemExit(f"the stub must be one of {STUBS}")
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    w = world.nested(seed, agents, NOISE)
    similarity = st.pair_similarity
    if stub in ("W", "WS"):
        st._weigh = lambda name, sides, stations: 1.0
    if stub == "WS":
        similarity = lambda near, far: (1 + 0j, 0j)  # noqa: E731
    row: dict = {"seed": seed, "agents": agents, "noise": NOISE, "stub": stub}
    t0 = time.perf_counter()
    g = pa.graph_capped(w.maps, anchor, K, M, seed, similarity)
    row.update(graph_s=round(time.perf_counter() - t0, 4), placed=len(g.agents), pairs=len(g.pairs))
    if stub == "P":
        text = repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()
        row["graph_sha256"] = hashlib.sha256(text).hexdigest()
    return row


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])), flush=True)
