"""The confirmatory run pre-registered in README.md (5f00ec87): seeds 9340-9349, 450 and 1350 agents, noise 1e-3 and
1e-2, arms A, C, E and G, with the development run's code. One thread: the four thread variables are set before
Python starts, or it refuses to run. Run from the repo root:
    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-weights-confirm/weights_confirm.py
"""
import os
import sys
from pathlib import Path

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):  # BLAS reads them once, when numpy loads
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts")

import json

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "2026-12-02-maps-weights-dev"))
from weights_dev import capped, rotations, scales, sync_error, weights  # noqa: E402
from swarm.maps import drive  # noqa: E402
from swarm.maps import stages as st  # noqa: E402

SEEDS, AGENTS, NOISES = range(9340, 9350), (450, 1350), (1e-3, 1e-2)


def main():
    for seed in SEEDS:
        for agents in AGENTS:
            for noise in NOISES:
                world, g, evaluated = drive.setup(seed, agents, noise)
                count, w = weights(g)
                one = {p: 1.0 for p in count}
                gap = max(np.abs(rotations(g, one) - st.rotations_sheaf(g)).max(),
                          np.abs(scales(g, one) - st.scales_log(g)).max())
                if not gap <= 1e-9:  # A must be the registered stages, or nothing here means what it says
                    sys.exit(f"seed {seed}, {agents} agents, noise {noise}: A is {gap:.1e} from the registered stages")
                e = capped(g, 20, w)
                row = {"seed": seed, "agents": agents, "noise": noise, "control_gap": gap, "pairs": len(g.pairs),
                       "capped_pairs": len(e.pairs), "A": sync_error(world, g, one, evaluated),
                       "C": sync_error(world, g, w, evaluated), "E": sync_error(world, e, one, evaluated),
                       "G": sync_error(world, e, w, evaluated)}
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
