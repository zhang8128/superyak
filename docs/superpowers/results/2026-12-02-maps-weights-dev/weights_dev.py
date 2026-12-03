"""Weighting each pair by how well its shared stations fix it. Development seeds 9320-9322 only; arms and predictions
in README.md, committed first (2ac08359). One thread: the four thread variables are set before Python starts, or it
refuses to run. Run from the repo root:
    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-weights-dev/weights_dev.py
"""
import os
import sys
from pathlib import Path

THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
if any(os.environ.get(name) != "1" for name in THREADS):  # BLAS reads them once, when numpy loads
    sys.exit("set " + " ".join(f"{name}=1" for name in THREADS) + " before Python starts")

import json
from collections import defaultdict

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "2026-12-02-maps-partners-dev"))
from partners_dev import limited  # noqa: E402
from swarm.maps import drive, fits  # noqa: E402
from swarm.maps import stages as st  # noqa: E402
from swarm.ports import PortError  # noqa: E402

SEEDS, AGENTS, NOISES = (9320, 9321, 9322), (450, 1350), (1e-3, 1e-2)


def spread(m, stations):
    p = np.array([m[s] for s in stations])
    return float(np.sum(np.abs(p - p.mean()) ** 2))


def weights(g):
    """Per pair (i, j): the count of shared stations, and w = 1 / (1/S_near + 1/S_far). In a pair, i is near."""
    shared = {(i, j): stations for i, j, stations in g.shared}
    count, w = {}, {}
    for i, j, *_ in g.pairs:
        stations = shared[i, j]
        count[i, j] = float(len(stations))
        w[i, j] = 1 / (1 / spread(g.maps[i], stations) + 1 / spread(g.maps[j], stations))
    return count, w


def rotations(g, weight):
    n = len(g.agents)
    M = np.zeros((n, n), dtype=complex)
    for a, b, u, _ in g.pairs:
        M[a, b] = weight[a, b] * np.exp(-1j * np.angle(u)); M[b, a] = np.conj(M[a, b])
    lam, vectors = np.linalg.eigh(M)
    return st._unit_rotations(g, lam, vectors[:, -1])


def scales(g, weight):
    n = len(g.agents)
    rhs = np.zeros(n)
    rows, cols, vals = [], [], []
    for a, b, u, _ in g.pairs:
        c = weight[a, b]
        rhs[b] += c * np.log(abs(u)); rhs[a] -= c * np.log(abs(u))
        rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [c, c, -c, -c]
    return np.exp(st._anchored_solve(n, g.anchor, rows, cols, vals, rhs))


def capped(g, k, score):
    """limited()'s rule with partners ranked by score instead of shared stations: each agent keeps its k partners
    with the highest score (ties by index); a pair stays when either agent keeps the other."""
    near = defaultdict(list)
    for i, j, *_ in g.pairs:
        near[i].append(j); near[j].append(i)
    top = {i: set(sorted(js, key=lambda j: (-score[min(i, j), max(i, j)], j))[:k]) for i, js in near.items()}
    kept = {(i, j) for i, j, *_ in g.pairs if j in top[i] or i in top[j]}
    return st.Graph(g.maps, g.agents, g.anchor, tuple(p for p in g.pairs if (p[0], p[1]) in kept), g.tree,
                    tuple(s for s in g.shared if (s[0], s[1]) in kept))


def sync_error(world, h, weight, evaluated):
    try:
        z = rotations(h, weight) * scales(h, weight)
        return fits.error(world, h, z, st.offsets_global_pairs(h, z), evaluated)
    except PortError as error:
        return "refused: " + str(error)[:80]


def unevenness(h, weight):
    """Largest over smallest of each agent's summed weight over its pairs."""
    total = defaultdict(float)
    for a, b, *_ in h.pairs:
        total[a] += weight[a, b]; total[b] += weight[a, b]
    return max(total.values()) / min(total.values())


def main():
    for seed in SEEDS:
        for agents in AGENTS:
            for noise in NOISES:
                world, g, evaluated = drive.setup(seed, agents, noise)
                count, w = weights(g)
                one = {p: 1.0 for p in count}
                # control: unweighted, these are the registered stages
                gap = max(np.abs(rotations(g, one) - st.rotations_sheaf(g)).max(),
                          np.abs(scales(g, one) - st.scales_log(g)).max())
                assert gap <= 1e-9, gap
                d, e = limited(g, 20), capped(g, 20, w)
                row = {"seed": seed, "agents": agents, "noise": noise, "control_gap": gap,
                       "spearman": float(spearmanr([count[p] for p in count], [w[p] for p in count])[0]),
                       "A": sync_error(world, g, one, evaluated), "B": sync_error(world, g, count, evaluated),
                       "C": sync_error(world, g, w, evaluated), "D": sync_error(world, d, one, evaluated),
                       "E": sync_error(world, e, one, evaluated), "E_pairs": len(e.pairs), "D_pairs": len(d.pairs)}
                if agents == 1350:
                    for k in (5, 10):
                        h = limited(g, k)
                        for name, weight in (("one", one), ("count", count), ("w", w)):
                            row[f"F{k}_{name}"] = sync_error(world, h, weight, evaluated)
                            row[f"F{k}_{name}_uneven"] = unevenness(h, weight)
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
