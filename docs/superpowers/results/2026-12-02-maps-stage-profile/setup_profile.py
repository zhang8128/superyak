"""Split drive.setup's time with cProfile at each agent count given (dev seed 9300, noise 1e-3). setup_profile.out
is the run at 1350 agents only: `setup_profile.py 1350`. One thread: the four thread variables are set before
Python starts, or it refuses to run."""
import os
import sys

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):  # BLAS reads them once, when numpy loads
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts: "
             "swarm.maps.drive.one_thread() binds only child processes, since BLAS has read them by the time it runs")

import cProfile, pstats, sys, io
from swarm.maps import drive
for agents in [int(a) for a in sys.argv[1:]]:
    pr = cProfile.Profile(); pr.enable(); drive.setup(9300, agents, 1e-3); pr.disable()
    out = io.StringIO(); pstats.Stats(pr, stream=out).sort_stats("tottime").print_stats(8)
    lines = [l for l in out.getvalue().splitlines() if l.strip()]
    start = next(i for i, l in enumerate(lines) if "ncalls" in l)
    print(f"agents {agents}: " + lines[next(i for i, l in enumerate(lines) if "function calls" in l)].strip())
    for l in lines[start:start + 9]:
        print("   " + l[:150])
