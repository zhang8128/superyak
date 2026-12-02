"""Time and peak traced memory of each maps stage as N grows (dev seed 9300, noise 1e-3). One thread: the four
thread variables are set before Python starts, or it refuses to run."""
import os
import sys

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):  # BLAS reads them once, when numpy loads
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts: "
             "swarm.maps.drive.one_thread() binds only child processes, since BLAS has read them by the time it runs")

import time, tracemalloc
import numpy as np
from swarm.maps import drive, fits
from swarm.maps import stages as st

def measure(f, *args, repeat=3):
    """Time without tracemalloc (it slows every allocation), then one separate pass for the traced peak."""
    best = float("inf")
    for _ in range(repeat):
        t = time.perf_counter()
        out = f(*args)
        best = min(best, time.perf_counter() - t)
    tracemalloc.start()
    f(*args)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return out, best, peak

for agents in [int(a) for a in sys.argv[1:]]:
    rep = 3 if agents <= 450 else 1
    (world, g, evaluated), t_setup, m_setup = measure(drive.setup, 9300, agents, 1e-3, repeat=rep)
    rows = [("setup (world + graph)", t_setup, m_setup)]
    rt, t, m = measure(st.rotations_tree, g, repeat=rep); rows.append(("rotations_tree", t, m))
    rs, t, m = measure(st.rotations_sheaf, g, repeat=rep); rows.append(("rotations_sheaf", t, m))
    kt, t, m = measure(st.scales_tree, g, repeat=rep); rows.append(("scales_tree", t, m))
    kl, t, m = measure(st.scales_log, g, repeat=rep); rows.append(("scales_log", t, m))
    _, t, m = measure(st.offsets_tree, g, rt * kt, repeat=rep); rows.append(("offsets_tree", t, m))
    z = rs * kl
    _, t, m = measure(st.offsets_tree_refit, g, z, repeat=rep); rows.append(("offsets_tree_refit", t, m))
    w, t, m = measure(st.offsets_global, g, z, repeat=rep); rows.append(("offsets_global", t, m))
    _, t, m = measure(fits.error, world, g, z, w, evaluated, repeat=rep); rows.append(("error", t, m))
    print(f"agents {agents}: placed {len(g.agents)}, pairs {len(g.pairs)}, shared pairs {len(g.shared)}, "
          f"shared stations {sum(len(s) for _, _, s in g.shared)}", flush=True)
    for name, t, m in rows:
        print(f"   {name:24s} {t * 1e3:10.2f} ms  {m / 2**20:8.2f} MiB", flush=True)
