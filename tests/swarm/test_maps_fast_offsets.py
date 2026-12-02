"""offsets_global_pairs: offsets_global's normal equations summed per pair, not per shared station (profile
2026-12-02-maps-stage-profile: offsets_global peaked at 237 MiB at 1350 agents, from Python lists with one entry per
shared station). A second implementation of the offsets port; nothing registered uses it. It runs the port's whole
conformance suite through test_maps_ports.OFFSETS; this file holds it to the registered stage. Development seeds
9300-9303 only.
"""
from __future__ import annotations

import tracemalloc
from functools import lru_cache

import numpy as np
import pytest

from swarm.maps import drive, fits
from swarm.maps import stages as st

CASES = ((9300, 450, 1e-3), (9301, 150, 1e-2), (9302, 50, 1e-4), (9303, 150, 0.0))


@lru_cache(maxsize=None)
def setup(seed, agents, noise):
    return drive.setup(seed, agents, noise)


def scale(g, z):
    return np.abs(z).max() * max(abs(p) for m in g.maps for p in m.values())


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("frames", [("sheaf", "log"), ("tree", "tree"), ("tree", "log")])
def test_it_agrees_with_the_registered_global_offsets(case, frames):
    world, g, _ = setup(*case)
    z = fits.ROTATIONS[frames[0]](g) * fits.SCALES[frames[1]](g)
    registered, pairs = st.offsets_global(g, z), st.offsets_global_pairs(g, z)
    assert pairs[g.anchor] == 0
    assert np.abs(pairs - registered).max() <= 1e-12 * scale(g, z)
    assert np.abs(registered).max() > 1e-6 * scale(g, z)  # control: the offsets are not all near 0


def test_it_is_declared_on_the_offsets_port_and_is_not_registered():
    assert fits.OFFSET_EDGES["global_pairs"] == "shared" and fits.OFFSET_RANGE["global_pairs"] is None
    assert "global_pairs" not in fits.OFFSETS


def peak(f, *args):
    tracemalloc.start()
    try:
        f(*args)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_its_peak_memory_is_well_below_the_registered_stage_s():
    world, g, _ = setup(9300, 450, 1e-3)  # registered: 26 MiB (stage_profile.out)
    z = st.rotations_sheaf(g) * st.scales_log(g)
    registered, pairs = peak(st.offsets_global, g, z), peak(st.offsets_global_pairs, g, z)
    assert registered > 10 * 2**20  # control: the registered stage's peak is what the profile measured
    assert pairs < registered / 4, (pairs, registered)
