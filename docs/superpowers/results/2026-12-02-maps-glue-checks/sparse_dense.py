"""The registered check "Sparse against dense" (pre-registration 2026-12-02-maps-glue, "Checks of the instrument").

In the nested world at 150 agents and noise 1e-2, on development seeds 3300 to 3304 (no new seeds), the sparse
offsets solve (`stages.offsets_global`, normal equations by spsolve) and a dense least-squares solve of the same
per-station system (`stages.offsets_global_dense`) must give evaluated station positions within 1e-9 RMS of each
other, for `sync`, `A1` and `A2`. Evaluated agents are those the chain places in the 50-agent world, whose anchor
every agent count shares.

A control shows the comparison can fail: the sparse solve of a system with one shared station removed (from the
first pair sharing 2 or more) must differ from the dense solve of the whole system by more than 1e-9 RMS.

Run from the repository root: python docs/superpowers/results/2026-12-02-maps-glue-checks/sparse_dense.py
"""
from __future__ import annotations

import dataclasses
import sys
import time

import numpy as np

from swarm.maps import fits
from swarm.maps import stages as st
from swarm.maps import world as mw

SEEDS = (3300, 3301, 3302, 3303, 3304)
AGENTS, NOISE, BOUND = 150, 1e-2, 1e-9
CHECKED = ("sync", "A1", "A2")


def positions(g: st.Graph, z: np.ndarray, w: np.ndarray, evaluated: tuple[int, ...]) -> np.ndarray:
    index = {a: i for i, a in enumerate(g.agents)}
    return np.array([z[index[a]] * p + w[index[a]] for a in evaluated for _, p in sorted(g.maps[index[a]].items())])


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.abs(x) ** 2)))


def one_station_removed(g: st.Graph) -> st.Graph:
    shared = list(g.shared)
    k = next(i for i, (_, _, stations) in enumerate(shared) if len(stations) >= 2)
    a, b, stations = shared[k]
    shared[k] = (a, b, stations[:-1])
    return dataclasses.replace(g, shared=tuple(shared))


def main() -> int:
    print("seed | placed rows | " + ", ".join(f"{f} RMS" for f in CHECKED) + " | control RMS (sync) | seconds")
    worst, weakest_control = 0.0, float("inf")
    for seed in SEEDS:
        start = time.perf_counter()
        maps50 = mw.nested(seed, 50, NOISE).maps
        anchor = fits.anchor(maps50)
        evaluated = st.graph(maps50, anchor).agents
        world = mw.nested(seed, AGENTS, NOISE)
        g = st.graph(world.maps, anchor)
        assert set(evaluated) <= set(g.agents), "an agent placed at 50 is unplaced at 150"
        rows = sum(len(s) for _, _, s in g.shared)
        cells, control = [], float("nan")
        for name in CHECKED:
            rotations, scales, offsets = fits.FITS[name]
            assert offsets == "global"
            z = fits.ROTATIONS[rotations](g) * fits.SCALES[scales](g)
            sparse = positions(g, z, st.offsets_global(g, z), evaluated)
            dense = positions(g, z, st.offsets_global_dense(g, z), evaluated)
            d = rms(sparse - dense)
            worst = max(worst, d)
            cells.append(d)
            if name == "sync":
                broken = positions(g, z, st.offsets_global(one_station_removed(g), z), evaluated)
                control = rms(broken - dense)
                weakest_control = min(weakest_control, control)
        seconds = time.perf_counter() - start
        print(f"{seed} | {len(g.agents)} {rows} | " + ", ".join(f"{c:.2e}" for c in cells)
              + f" | {control:.2e} | {seconds:.1f}")
    holds = worst <= BOUND
    control_fails = weakest_control > BOUND
    print(f"largest RMS {worst:.2e} against the bound {BOUND:.0e}: {'HOLDS' if holds else 'FAILS'}")
    print(f"smallest control RMS {weakest_control:.2e}: the comparison {'can fail' if control_fails else 'CANNOT FAIL'}")
    return 0 if holds and control_fails else 1


if __name__ == "__main__":
    sys.exit(main())
