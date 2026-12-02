"""graph() with the registered least squares against the closed form (dev seeds 9300-9302, noise 1e-3, one thread).
Run from the repo root:
    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-stage-profile/pairs_gain.py 150 450 1350
"""
import sys
import time

from swarm.maps import drive, fits, world
from swarm.maps import stages as st


def best_time(repeat, f, *args):
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f(*args)
        times.append(time.perf_counter() - t)
    return min(times)


with drive.one_thread():
    for agents in [int(a) for a in sys.argv[1:]]:
        for seed in (9300, 9301, 9302):
            m = world.nested(seed, agents, 1e-3).maps
            anchor = fits.anchor(m)
            repeat = 3 if agents <= 450 else 2
            slow = best_time(repeat, st.graph, m, anchor, st.pair_similarity)
            fast = best_time(repeat, st.graph, m, anchor, st.pair_similarity_closed)
            print(f"agents {agents} seed {seed}: graph lstsq {slow * 1e3:8.1f} ms, closed {fast * 1e3:8.1f} ms, "
                  f"{slow / fast:.2f}x", flush=True)
