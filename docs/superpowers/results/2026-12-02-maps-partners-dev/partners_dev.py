"""How many partners does each agent need? Development seeds 9320-9322 only; predictions in README.md, committed
first (e5f94d3f). One thread: the four thread variables are set before Python starts, or it refuses to run.
Run from the repo root:
    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-partners-dev/partners_dev.py
"""
import os
import sys

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):  # BLAS reads them once, when numpy loads
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts: "
             "swarm.maps.drive.one_thread() binds only child processes, since BLAS has read them by the time it runs")

import json
import time
from collections import defaultdict, deque

from swarm.maps import drive, fits
from swarm.maps import stages as st
from swarm.ports import PortError

SEEDS, AGENTS, NOISES, KS = (9320, 9321, 9322), (450, 1350), (1e-3, 1e-2), (5, 10, 20, 40, None)


def limited(g, k):
    """g with each agent's pairs cut to its k partners sharing the most stations (ties by index), a pair kept when
    either agent keeps the other; the shared entries of kept pairs only. k None: g itself."""
    if k is None:
        return g
    count = {(i, j): len(stations) for i, j, stations in g.shared}
    near = defaultdict(list)
    for i, j, *_ in g.pairs:
        near[i].append(j); near[j].append(i)
    top = {i: set(sorted(js, key=lambda j: (-count[min(i, j), max(i, j)], j))[:k]) for i, js in near.items()}
    kept = {(i, j) for i, j, *_ in g.pairs if j in top[i] or i in top[j]}
    return st.Graph(g.maps, g.agents, g.anchor, tuple(p for p in g.pairs if (p[0], p[1]) in kept), g.tree,
                    tuple(s for s in g.shared if (s[0], s[1]) in kept))


def joined(g):
    near = defaultdict(list)
    for i, j, *_ in g.pairs:
        near[i].append(j); near[j].append(i)
    seen, todo = {g.anchor}, deque([g.anchor])
    while todo:
        for j in near[todo.popleft()]:
            if j not in seen:
                seen.add(j); todo.append(j)
    return len(seen) == len(g.agents)


def sync(g):
    z = st.rotations_sheaf_sparse(g) * st.scales_log(g)
    return z, st.offsets_global_pairs(g, z)


def main():
    for seed in SEEDS:
        for agents in AGENTS:
            for noise in NOISES:
                world, g, evaluated = drive.setup(seed, agents, noise)
                chain = fits.error(world, g, *fits.frames(g, "chain"), evaluated)
                registered = fits.error(world, g, *fits.frames(g, "sync"), evaluated)
                for k in KS:
                    h = limited(g, k)
                    row = {"seed": seed, "agents": agents, "noise": noise, "k": k, "pairs": len(h.pairs),
                           "joined": joined(h), "chain": chain, "sync_registered": registered}
                    try:
                        times = []
                        for _ in range(2):
                            t = time.perf_counter()
                            z, w = sync(h)
                            times.append(time.perf_counter() - t)
                        row["sync"], row["stages_ms"] = fits.error(world, h, z, w, evaluated), min(times) * 1e3
                    except PortError as error:
                        row["raised"] = str(error)[:120]
                    print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
