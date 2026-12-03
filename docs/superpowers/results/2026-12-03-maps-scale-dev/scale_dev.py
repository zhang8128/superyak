"""Development run: what the all-pairs graph costs past 1350 agents (README.md). One size per process, so each peak is
its own; run each under the memory watchdog:

    python -m swarm.watchdog --limit-mb 2048 -- python scale_dev.py AGENTS >> scale_dev.jsonl

Prints one JSON row: the times of the world, of shared_counts alone, and of the graph with the closed pair fit (which
counts the shared stations again inside), with the pairs and the counted shared stations. Seed 9460, noise 1e-3."""
from __future__ import annotations

import json
import sys
import time

from swarm.maps import fits, world
from swarm.maps import stages as st

SEED, NOISE = 9460, 1e-3


def main(agents: int) -> dict:
    t0 = time.perf_counter()
    w = world.nested(SEED, agents, NOISE)
    t1 = time.perf_counter()
    counts = st.shared_counts(w.maps)
    t2 = time.perf_counter()
    pairs_counted, shared_counted = len(counts), sum(counts.values())
    del counts
    anchor = fits.anchor(world.nested(SEED, 50, NOISE).maps)  # as drive.setup: the 50-agent world's anchor
    t3 = time.perf_counter()
    g = st.graph(w.maps, anchor, similarity=st.pair_similarity_closed)
    t4 = time.perf_counter()
    held = [len(m) for m in w.maps]
    return {"seed": SEED, "noise": NOISE, "agents": agents, "placed": len(g.agents), "pairs": len(g.pairs),
            "pairs_counted": pairs_counted, "shared_counted": shared_counted,
            "stations_per_agent": sum(held) / agents,
            "world_s": round(t1 - t0, 3), "shared_counts_s": round(t2 - t1, 3), "graph_closed_s": round(t4 - t3, 3)}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]))), flush=True)
