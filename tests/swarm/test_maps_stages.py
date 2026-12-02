"""The gluing stages (pre-registration 2026-12-02-maps-glue, "The fits"): the pair graph, two versions each of the
rotations, scales and offsets, and the dense offsets solve kept for the "Sparse against dense" check. These tests never
use seeds 6000 to 6019."""
from __future__ import annotations

import numpy as np
import pytest

from swarm.ports import PortError
from swarm.maps import stages as st
from swarm.maps import world as mw


def _truth(w, g):
    """Each placed agent's true frame relative to the anchor's: (z_a / z_r, (w_a - w_r) / z_r)."""
    r = g.agents[g.anchor]
    z = np.array([w.z[a] / w.z[r] for a in g.agents])
    return z, np.array([(w.w[a] - w.w[r]) / w.z[r] for a in g.agents])


def _anchor(maps):
    """The registered anchor rule, computed here without the module: most partners sharing >= 2, lowest index."""
    partners = [sum(len(set(m) & set(o)) >= 2 for j, o in enumerate(maps) if j != i) for i, m in enumerate(maps)]
    return max(range(len(maps)), key=lambda i: (partners[i], -i))


def _placed(noise):
    w = mw.nested(11, 50, noise)
    return w, st.graph(w.maps, _anchor(w.maps))


def _hand_maps():
    """A shares stations 1 and 2 with B; C shares only station 3 with B; D shares nothing."""
    point = {s: complex(s, s * s) for s in range(7)}
    return [{s: point[s] for s in held} for held in ({0, 1, 2}, {1, 2, 3}, {3, 4}, {5, 6})]


def test_the_graph_places_exactly_the_agents_joined_by_two_shared_stations():
    g = st.graph(_hand_maps(), 0)
    assert g.agents == (0, 1) and g.anchor == 0
    assert [(a, b) for a, b, *_ in g.pairs] == [(0, 1)]
    assert [(p, c) for p, c, *_ in g.tree] == [(0, 1)]
    assert st.graph(_hand_maps(), 2).agents == (2,)  # C reaches no one by two stations


def test_the_graph_on_a_world_is_a_tree_over_every_placed_agent():
    w, g = _placed(1e-3)
    assert len(g.agents) == 26 and g.agents == tuple(sorted(g.agents))  # seed 11 is in the low tail; 24 left out
    assert len(g.tree) == len(g.agents) - 1
    assert {c for _, c, *_ in g.tree} == set(range(len(g.agents))) - {g.anchor}
    for a, b, *_ in g.pairs:
        assert a < b and len(set(g.maps[a]) & set(g.maps[b])) >= 2
    unplaced = set(range(50)) - set(g.agents)
    for x in unplaced:  # control: an agent left out shares at most one station with every placed agent
        assert all(len(set(w.maps[x]) & set(w.maps[a])) <= 1 for a in g.agents)


@pytest.mark.parametrize("rotations", [st.rotations_tree, st.rotations_sheaf])
@pytest.mark.parametrize("scales", [st.scales_tree, st.scales_log])
@pytest.mark.parametrize("offsets", [st.offsets_tree, st.offsets_global])
def test_every_stage_recovers_the_true_frames_without_noise(rotations, scales, offsets):
    w, g = _placed(0.0)
    z_true, w_true = _truth(w, g)
    r, s = rotations(g), scales(g)
    assert np.allclose(r, z_true / np.abs(z_true), atol=1e-9)
    assert np.allclose(s, np.abs(z_true), atol=1e-9)
    assert np.allclose(offsets(g, r * s), w_true, atol=1e-9)


@pytest.mark.parametrize("stage", [st.rotations_tree, st.rotations_sheaf, st.scales_tree, st.scales_log])
def test_the_anchor_is_the_gauge(stage):
    _, g = _placed(1e-2)
    assert stage(g)[g.anchor] == 1


@pytest.mark.parametrize("offsets, frames", [(st.offsets_tree, "tree"), (st.offsets_tree_unchecked, "sheaf"),
                                             (st.offsets_global, "sheaf")])
def test_the_anchors_offset_is_zero(offsets, frames):
    _, g = _placed(1e-2)  # offsets_tree takes only the tree's own frames (spec 2026-12-02-maps-stage-contracts)
    z = st.rotations_tree(g) * st.scales_tree(g) if frames == "tree" else st.rotations_sheaf(g) * st.scales_log(g)
    assert offsets(g, z)[g.anchor] == 0


def test_rotations_are_unit_and_scales_positive_under_noise():
    _, g = _placed(1e-2)
    for stage in (st.rotations_tree, st.rotations_sheaf):
        assert np.allclose(np.abs(stage(g)), 1, atol=1e-12)
    for stage in (st.scales_tree, st.scales_log):
        assert np.all(stage(g) > 0)


def test_the_sheaf_and_the_tree_differ_under_noise():
    _, g = _placed(1e-2)
    assert not np.allclose(st.rotations_sheaf(g), st.rotations_tree(g), atol=1e-6)
    assert not np.allclose(st.scales_log(g), st.scales_tree(g), atol=1e-6)


def test_the_sparse_offsets_equal_the_dense_solve_under_noise():
    _, g = _placed(1e-2)
    z = st.rotations_sheaf(g) * st.scales_log(g)
    assert np.allclose(st.offsets_global(g, z), st.offsets_global_dense(g, z), atol=1e-10)


def test_the_log_scales_are_the_least_squares_solution():
    _, g = _placed(1e-2)
    n = len(g.agents)
    A = np.zeros((len(g.pairs) + 1, n)); y = np.zeros(len(g.pairs) + 1)
    for k, (a, b, u, _) in enumerate(g.pairs):
        A[k, b], A[k, a], y[k] = 1.0, -1.0, np.log(abs(u))
    A[-1, g.anchor] = 1.0
    assert np.allclose(np.log(st.scales_log(g)), np.linalg.lstsq(A, y, rcond=None)[0], atol=1e-10)


def test_the_sheaf_rotations_are_the_top_eigenvector_of_the_pair_matrix():
    _, g = _placed(1e-2)
    n = len(g.agents)
    M = np.zeros((n, n), dtype=complex)
    for a, b, u, _ in g.pairs:
        M[a, b] = np.exp(-1j * np.angle(u)); M[b, a] = np.conj(M[a, b])
    x = np.linalg.eigh(M)[1][:, -1]
    x = x / np.abs(x)
    assert np.allclose(st.rotations_sheaf(g), x / x[g.anchor], atol=1e-9)


def test_one_placed_agent_is_its_own_frame():
    g = st.graph(_hand_maps(), 3)
    assert g.agents == (3,)
    for stage in (st.rotations_tree, st.rotations_sheaf, st.scales_tree, st.scales_log):
        assert list(stage(g)) == [1]
    for offsets in (st.offsets_tree, st.offsets_global):
        assert list(offsets(g, np.array([1 + 0j]))) == [0]


@pytest.mark.parametrize("maps", [None, "ab", 5, [], [[1, 2]], [None], [{0: 0j}, "ab"]], ids=repr)
def test_maps_that_are_not_a_list_of_maps_are_refused(maps):
    with pytest.raises(PortError):
        st.graph(maps, 0)


def test_a_pair_whose_shared_stations_coincide_fixes_no_frame():
    with pytest.raises(PortError):
        st.graph([{1: 0j, 2: 1 + 0j}, {1: 0j, 2: 0j}], 0)


def test_a_loop_whose_rotations_compose_to_a_half_turn_leaves_the_sheaf_undetermined():
    half = st.Graph(maps=({}, {}, {}), agents=(0, 1, 2), anchor=0,
                    pairs=((0, 1, 1 + 0j, 0j), (1, 2, 1 + 0j, 0j), (0, 2, -1 + 0j, 0j)), tree=(), shared=())
    with pytest.raises(PortError):
        st.rotations_sheaf(half)
    whole_turn = st.Graph(maps=({}, {}, {}), agents=(0, 1, 2), anchor=0,  # control: the loop closes
                          pairs=((0, 1, 1j, 0j), (1, 2, 1j, 0j), (0, 2, -1 + 0j, 0j)), tree=(), shared=())
    assert np.allclose(st.rotations_sheaf(whole_turn), [1, 1j, -1])


@pytest.mark.parametrize("anchor", [-1, 4, True, 1.0, "0", None])
def test_an_anchor_outside_the_agents_is_refused(anchor):
    with pytest.raises(PortError):
        st.graph(_hand_maps(), anchor)


@pytest.mark.parametrize("z", [np.ones(1), np.ones(3, dtype=complex), np.array([1, 0j]), np.array([1, np.nan])])
def test_frames_of_the_wrong_shape_or_value_are_refused(z):
    g = st.graph(_hand_maps(), 0)
    for offsets in (st.offsets_tree, st.offsets_global):
        with pytest.raises(PortError):
            offsets(g, z)
