"""Why the sheaf refuses at k = 5 and 10 with 1350 agents (partners_dev.jsonl), on one case, seed 9320 at noise 1e-3:
the dense eigendecomposition of each capped graph's sheaf matrix, its top two eigenvalues, the top eigenvector's
smallest and largest entries, how many agents' entries are below 1e-12, the range of partners per agent, and what
the registered (dense) stage does. Then which pairs the cap keeps, by shared stations. Same thread guard and run
line as partners_dev.py.
"""
import os
import sys
from pathlib import Path

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from partners_dev import limited  # noqa: E402
from swarm.maps import drive  # noqa: E402
from swarm.maps import stages as st  # noqa: E402

world, g, _ = drive.setup(9320, 1350, 1e-3)
for k in (5, 10, 20):
    h = limited(g, k)
    n = len(h.agents)
    M = np.zeros((n, n), dtype=complex)
    for a, b, u, _ in h.pairs:
        M[a, b] = np.exp(-1j * np.angle(u))
        M[b, a] = np.conj(M[a, b])
    lam, vectors = np.linalg.eigh(M)
    x = np.abs(vectors[:, -1])
    partners = np.count_nonzero(M, axis=1)
    try:
        st.rotations_sheaf(h)
        dense = "ok"
    except Exception as error:
        dense = f"{type(error).__name__}: {str(error)[:60]}"
    print(f"k={k}: top two eigenvalues {lam[-1]:.6f} {lam[-2]:.6f}; |x| from {x.min():.1e} to {x.max():.2e}; "
          f"{int((x < 1e-12).sum())} agents below 1e-12; partners {partners.min()} to {partners.max()}, "
          f"{partners[x.argmax()]} at the largest entry; registered stage: {dense}", flush=True)

# Which pairs the cap keeps: shared stations per pair, all pairs against the pairs kept at k = 20, seed 9320.
for agents in (450, 1350):
    world, g, _ = drive.setup(9320, agents, 1e-3)
    count = {(i, j): len(stations) for i, j, stations in g.shared}
    kept = {(p[0], p[1]) for p in limited(g, 20).pairs}
    every = np.array([count[p[0], p[1]] for p in g.pairs])
    capped = np.array([count[p[0], p[1]] for p in g.pairs if (p[0], p[1]) in kept])
    spread = "{:.0f}, {:.0f} and {:.0f}".format
    print(f"{agents} agents: shared stations per pair at the 10th, 50th and 90th percentile: all pairs "
          f"{spread(*np.percentile(every, [10, 50, 90]))}, "
          f"kept at k = 20 {spread(*np.percentile(capped, [10, 50, 90]))}; "
          f"sharing only 2 or 3: {np.mean(every <= 3):.1%} of all, {np.mean(capped <= 3):.1%} of kept", flush=True)
