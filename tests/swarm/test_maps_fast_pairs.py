"""A closed-form pair fit, a second implementation of graph's pair similarity (the stage profile,
docs/superpowers/results/2026-12-02-maps-stage-profile/, named the per-pair least squares). The registered path keeps
pair_similarity, so the grid's rows still reproduce exactly; this one is held to it here. Development seeds only.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pytest

from swarm.maps import drive, world
from swarm.maps import stages as st
from swarm.ports import PortError


@lru_cache(maxsize=None)
def maps(seed, agents, noise):
    return world.nested(seed, agents, noise).maps


def close(a, b, rel=1e-12):
    return abs(a - b) <= rel * max(1.0, abs(b))


@pytest.mark.parametrize("case", [(9300, 450, 1e-3), (9301, 150, 1e-2), (9302, 50, 1e-4), (9303, 150, 0.0)])
def test_on_every_pair_sharing_two_or_more_stations_it_gives_the_least_squares_fit(case):
    m = maps(*case)
    checked = 0
    for (a, b), k in st.shared_counts(m).items():
        if k >= 2:
            u, v = st.pair_similarity(m[a], m[b])
            cu, cv = st.pair_similarity_closed(m[a], m[b])
            assert close(cu, u) and close(cv, v), (a, b, u, cu, v, cv)
            checked += 1
    assert checked > 100  # control: the loop saw pairs


def test_a_graph_built_with_it_has_the_same_shape_and_frames_to_1e_12():
    m = maps(9300, 450, 1e-3)
    anchor = drive.fits.anchor(m)
    g, h = st.graph(m, anchor), st.graph(m, anchor, similarity=st.pair_similarity_closed)
    assert (g.agents, g.anchor, g.shared) == (h.agents, h.anchor, h.shared)
    assert [e[:2] for e in g.tree] == [e[:2] for e in h.tree] and [p[:2] for p in g.pairs] == [p[:2] for p in h.pairs]
    for x, y in zip(g.tree + g.pairs, h.tree + h.pairs):
        assert close(y[2], x[2]) and close(y[3], x[3])


def test_the_default_graph_keeps_the_registered_least_squares():
    m = maps(9302, 50, 1e-4)
    anchor = drive.fits.anchor(m)
    assert st.graph(m, anchor) == st.graph(m, anchor, similarity=st.pair_similarity)


@pytest.mark.parametrize("near, far", [
    ({1: 0j, 2: 1 + 0j}, {1: 0j, 2: 0j}),            # the shared stations coincide in far: no frame
    ({1: 1j, 2: 2j}, {1: 3 + 0j, 2: 3 + 0j}),
    ({1: 0j}, {1: 1 + 0j}),                          # one shared station fixes no frame
    ({1: 0j, 2: 1j}, {3: 0j, 4: 1j}),                # none shared
    ({1: complex("nan"), 2: 1j}, {1: 0j, 2: 1j}),    # not finite
    ({1: 0j, 2: 1j}, {1: complex("inf"), 2: 1j}),
    ({1: 5 + 5j, 2: 5 + 5j}, {1: 0j, 2: 1j}),        # near coincides: u = 0, every far point onto one
    ({1: 1e150 + 0j, 2: -1e150 + 0j}, {1: 1e-160 + 0j, 2: -1e-160 + 0j}),  # u overflows, v is then not a number
    ({1: 0j, 2: 1j}, {1: 1e308 + 0j, 2: -1e308 + 0j}),                      # the spread overflows
    ({1: "a", 2: 1j}, {1: 0j, 2: 1j}),               # not a number
    (None, {1: 0j, 2: 1j}),                          # not a map
    ({1: 0j, "x": 1j}, {1: 0j, "x": 1j, 2: 0j}),     # keys that cannot be ordered
], ids=["far-coincide", "far-coincide-2", "one-station", "none-shared", "nan", "inf", "u-zero", "u-overflow",
        "huge-far", "string", "none", "unordered-keys"])
def test_a_pair_that_fixes_no_frame_is_refused(near, far):
    with pytest.raises(PortError, match="fix no frame"):
        st.pair_similarity_closed(near, far)


def test_a_known_answer():
    far = {1: 0j, 2: 1 + 0j, 3: 1j}
    u, v = 2j, 3 - 1j
    near = {s: u * p + v for s, p in far.items()}
    cu, cv = st.pair_similarity_closed(near, far)
    assert close(cu, u, 1e-15) and close(cv, v, 1e-15)


def test_graph_takes_every_pair_s_frame_from_the_similarity_it_is_given():
    # The two implementations agree to 1e-12, so only a stand-in shows that each call site uses the one given.
    m = maps(9302, 50, 1e-4)
    calls = []

    def marked(near, far):
        calls.append(1)
        return 2 + 0j, 7j

    g = st.graph(m, drive.fits.anchor(m), similarity=marked)
    assert g.tree and g.pairs and len(calls) == len(g.tree) + len(g.pairs)
    assert all((u, v) == (2 + 0j, 7j) for *_, u, v in g.tree + g.pairs)
