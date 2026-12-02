"""Tree offsets that compose with any rotations and scales (development, after the registered grid).

The registered `offsets_tree` carries each child's offset with the edge's own translation v, fitted together with the
edge's own u, so it is consistent only when the child's frame is the parent's times u: the tree rotations and scales.
`offsets_tree_refit` refits each child's offset to the frames it is given, at the stations it shares with its parent.
Seeds 9200 to 9204: neither reserved (6000-6019) nor spent (3000-3304).
"""
from __future__ import annotations

import numpy as np
import pytest

from swarm.maps import drive, fits
from swarm.maps import stages as st
from swarm.ports import PortError


def tree_frames(g):
    return st.rotations_tree(g) * st.scales_tree(g)


def sheaf_frames(g):
    return st.rotations_sheaf(g) * st.scales_log(g)


def centroid_misfit(g, z, w, parent, child):
    """The mean, over the stations parent and child share, of the child's placement minus the parent's."""
    common = sorted(set(g.maps[parent]) & set(g.maps[child]))
    return np.mean([z[child] * g.maps[child][s] + w[child] - z[parent] * g.maps[parent][s] - w[parent]
                    for s in common])


def test_on_the_chain_s_own_frames_the_refit_is_the_registered_tree_offsets():
    world, g, _ = drive.setup(9200, 150, 1e-2)
    z = tree_frames(g)
    assert np.allclose(st.offsets_tree_refit(g, z), st.offsets_tree(g, z), rtol=0, atol=1e-12)


def test_with_other_frames_every_child_sits_on_its_parent_at_their_shared_stations():
    world, g, _ = drive.setup(9200, 150, 1e-2)
    z = sheaf_frames(g)
    refit, carried = st.offsets_tree_refit(g, z), st.offsets_tree_unchecked(g, z)  # the registered arithmetic
    worst = max(abs(centroid_misfit(g, z, refit, p, c)) for p, c, _, _ in g.tree)
    assert worst < 1e-12
    assert max(abs(centroid_misfit(g, z, carried, p, c)) for p, c, _, _ in g.tree) > 1e-6  # control: carried misses


def test_a_small_turn_of_one_child_moves_the_carried_offsets_and_not_the_refit_at_the_shared_stations():
    world, g, _ = drive.setup(9201, 150, 1e-3)
    z = tree_frames(g)
    parent, child, _, _ = g.tree[len(g.tree) // 2]
    z[child] *= np.exp(1j * 1e-3)
    assert abs(centroid_misfit(g, z, st.offsets_tree_refit(g, z), parent, child)) < 1e-12
    assert abs(centroid_misfit(g, z, st.offsets_tree_unchecked(g, z), parent, child)) > 1e-6


def test_at_zero_noise_the_refit_on_sheaf_frames_is_exact():
    world, g, evaluated = drive.setup(9202, 150, 0.0)
    z = sheaf_frames(g)
    assert fits.error(world, g, z, st.offsets_tree_refit(g, z), evaluated) < 1e-9


def test_the_anchor_keeps_offset_0_and_bad_frames_are_refused():
    world, g, _ = drive.setup(9200, 50, 1e-3)
    assert st.offsets_tree_refit(g, sheaf_frames(g))[g.anchor] == 0
    for bad in (np.zeros(len(g.agents)), np.ones(len(g.agents) + 1), np.full(len(g.agents), np.nan)):
        with pytest.raises(PortError, match="frame"):
            st.offsets_tree_refit(g, bad)


def test_the_registered_fits_are_unchanged():
    assert fits.FITS["A4"] == ("sheaf", "log", "tree") and fits.OFFSETS["tree"] is st.offsets_tree
    assert "tree_refit" not in fits.OFFSETS  # development only: no registered or secondary fit uses it
