"""rotations_sheaf against rotations_sheaf_sparse: time as the best of
several runs without tracemalloc, then peak traced memory in a separate pass (dev seeds 9300-9302, noise 1e-3). One
thread: the four thread variables are set before Python starts, or it refuses to run.
Run from the repo root:
    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-stage-profile/sheaf_gain.py 150 450 1350
"""
import os
import sys

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):  # BLAS reads them once, when numpy loads
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts: "
             "swarm.maps.drive.one_thread() binds only child processes, since BLAS has read them by the time it runs")

import time
import tracemalloc

import numpy as np

from swarm.maps import drive
from swarm.maps import stages as st


def best_time(repeat, f, *args):
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f(*args)
        times.append(time.perf_counter() - t)
    return min(times)


def peak(f, *args):
    tracemalloc.start()
    try:
        f(*args)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


for agents in [int(a) for a in sys.argv[1:]]:
    for seed in (9300, 9301, 9302):
        _, g, _ = drive.setup(seed, agents, 1e-3)
        gap = np.abs(st.rotations_sheaf(g) - st.rotations_sheaf_sparse(g)).max()
        repeat = 3 if agents <= 450 else 2
        slow, fast = best_time(repeat, st.rotations_sheaf, g), best_time(repeat, st.rotations_sheaf_sparse, g)
        big, small = peak(st.rotations_sheaf, g), peak(st.rotations_sheaf_sparse, g)
        print(f"agents {agents} seed {seed}: time {slow * 1e3:7.1f} -> {fast * 1e3:6.1f} ms ({slow / fast:5.1f}x), "
              f"peak {big / 2**20:6.1f} -> {small / 2**20:5.1f} MiB ({big / small:4.1f}x), largest gap {gap:.1e}",
              flush=True)
