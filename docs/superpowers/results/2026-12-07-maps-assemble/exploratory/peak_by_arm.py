"""EXPLORATORY, not registered: each arm's build alone in its own process, so the watchdog's peak is that arm's.
The development run's process builds C and D twice and B once, so its peak can't say which arm holds the memory.
Here one build of one arm, as assemble_build.py builds it (weighing N, the next cost's world and anchor). Run under
the memory watchdog, which prints the peak; prints one JSON row.

    PYTHONPATH=<checkout> python peak_by_arm.py <seed> <agents> <arm: C|D|B>
"""
from __future__ import annotations

import json
import sys
import time

from swarm.maps import fits, partners as pa, scale, stages as st, world

SMALL, NOISE = 50, 1e-3
FITTING = {"C": "each", "D": "layout", "B": "at_once"}


def main(seed: int, agents: int, arm: str) -> dict:
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    maps = world.nested(seed, agents, NOISE).maps
    t0 = time.perf_counter()
    g = pa.graph_capped(maps, anchor, scale.K, scale.M, seed, similarity=st.pair_similarity_closed, weighing="N",
                        fitting=FITTING[arm])
    return {"seed": seed, "agents": agents, "arm": arm, "build_s": round(time.perf_counter() - t0, 4),
            "pairs": len(g.pairs)}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])), flush=True)
