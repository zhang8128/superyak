"""rotations_sheaf_sparse: the sheaf rotations by a sparse matrix and Lanczos, taking only the top two eigenvalues
and the top eigenvector, which is all rotations_sheaf uses (profile 2026-12-02-maps-stage-profile: the dense
eigendecomposition took 1.15 s at 1350 agents on one thread, and grew fastest). A second implementation of the
rotations port; nothing registered uses it. test_maps_ports runs the port's conformance suite on it; this file holds
it to the registered stage. Development seeds 9300-9303 only.
"""
from __future__ import annotations

import tracemalloc
from functools import lru_cache

import numpy as np
import pytest

from swarm.maps import drive, fits
from swarm.maps import stages as st
from swarm.ports import PortError

CASES = ((9300, 450, 1e-3), (9301, 150, 1e-2), (9302, 50, 1e-4), (9303, 150, 0.0))


@lru_cache(maxsize=None)
def setup(seed, agents, noise):
    return drive.setup(seed, agents, noise)


def ring(n, closing):
    """n agents in a loop, every pair's rotation 1 except the closing pair's: -1 composes to a half turn."""
    pairs = tuple((i, i + 1, 1 + 0j, 0j) for i in range(n - 1)) + ((0, n - 1, closing, 0j),)
    return st.Graph(maps=({},) * n, agents=tuple(range(n)), anchor=0, pairs=pairs, tree=(), shared=())


@pytest.mark.parametrize("case", CASES)
def test_it_agrees_with_the_registered_sheaf_rotations(case):
    world, g, _ = setup(*case)
    assert np.abs(st.rotations_sheaf_sparse(g) - st.rotations_sheaf(g)).max() <= 1e-10


@pytest.mark.parametrize("case", CASES)
def test_it_is_deterministic(case):
    # On these worlds ARPACK asks for no fresh vector, so nothing here is drawn from the OS-seeded generator
    # (Rio Grande, b25a765c). The stage's docstring says why that is practice, not construction.
    world, g, _ = setup(*case)
    assert np.array_equal(st.rotations_sheaf_sparse(g), st.rotations_sheaf_sparse(g))


@pytest.mark.parametrize("n", [40, 200, 400, 1000])  # the deflated run once shared the first start: it missed the
@pytest.mark.parametrize("stage", [st.rotations_sheaf, "sparse"])  # repeat at 200 and 400 agents
def test_a_ring_whose_rotations_compose_to_a_half_turn_is_refused(stage, n):
    stage = st.rotations_sheaf_sparse if stage == "sparse" else stage
    with pytest.raises(PortError, match="repeated"):
        stage(ring(n, -1 + 0j))
    closed = stage(ring(n, 1 + 0j))  # control: the loop closes, every rotation 1
    assert np.allclose(closed, 1, atol=1e-10)


def torn(m, closing):
    """m agents all paired with rotation 1, and one more agent paired with agents 0 and 1: rotation 1 to agent 0 and
    `closing` to agent 1. With closing -1 the loop through the extra agent composes to a half turn, so agents 0 and 1
    disagree by a half turn about its rotation, and the top eigenvector is 0 there exactly (swapping 0 and 1 and
    negating the extra agent's entry maps the matrix to itself, and the top eigenvector is the clique's own, kept by
    that map). The top eigenvalue, m - 1, is not repeated: the next is 1 at most."""
    pairs = tuple((i, j, 1 + 0j, 0j) for i in range(m) for j in range(i + 1, m)) + ((0, m, 1 + 0j, 0j),
                                                                                  (1, m, closing, 0j))
    return st.Graph(maps=({},) * (m + 1), agents=tuple(range(m + 1)), anchor=0, pairs=pairs, tree=(), shared=())


@pytest.mark.parametrize("m", [4, 40])
@pytest.mark.parametrize("stage", [st.rotations_sheaf, "sparse"])
def test_an_agent_whose_partners_disagree_by_a_half_turn_is_refused(stage, m):
    # The partners run reached this refusal on simulated worlds (2026-12-02-maps-partners-dev, k = 5); this is the
    # smallest constructed case found by hand.
    stage = st.rotations_sheaf_sparse if stage == "sparse" else stage
    with pytest.raises(PortError, match="vanishes"):
        stage(torn(m, -1 + 0j))
    agreed = stage(torn(m, 1 + 0j))  # control: the partners agree, and every agent gets rotation 1
    assert np.allclose(agreed, 1, atol=1e-10)


@pytest.mark.parametrize("stage", [st.rotations_sheaf, "sparse"])
def test_agents_with_no_pairs_are_refused(stage):
    stage = st.rotations_sheaf_sparse if stage == "sparse" else stage
    with pytest.raises(PortError, match="don't join every placed agent to the anchor: 5 of the 6"):  # was "repeated"
        stage(st.Graph(maps=({},) * 6, agents=tuple(range(6)), anchor=0, pairs=(), tree=(), shared=()))


def test_a_rotation_that_is_not_a_number_is_refused():
    # The registered stage refuses it the same way now, by the shared check (test_maps_refusals.py).
    pairs = ((0, 1, complex("nan"), 0j), (1, 2, 1 + 0j, 0j), (2, 3, 1 + 0j, 0j), (3, 4, 1 + 0j, 0j))
    with pytest.raises(PortError, match="not a frame ratio"):
        st.rotations_sheaf_sparse(st.Graph(maps=({},) * 5, agents=tuple(range(5)), anchor=0, pairs=pairs, tree=(),
                                           shared=()))


@pytest.mark.parametrize("n", [1, 2, 3])
def test_on_a_few_agents_it_is_the_registered_stage(n):
    g = ring(n, 1j) if n == 3 else st.Graph(maps=({},) * n, agents=tuple(range(n)), anchor=0,
                                            pairs=((0, 1, 1j, 0j),) if n == 2 else (), tree=(), shared=())
    assert np.array_equal(st.rotations_sheaf_sparse(g), st.rotations_sheaf(g))


def test_it_is_not_registered():
    assert st.rotations_sheaf_sparse not in fits.ROTATIONS.values()


def peak(f, *args):
    tracemalloc.start()
    try:
        f(*args)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_its_peak_memory_is_well_below_the_dense_stage_s():
    world, g, _ = setup(9300, 450, 1e-3)  # registered: 6.2 MiB (stage_profile.out)
    dense, sparse = peak(st.rotations_sheaf, g), peak(st.rotations_sheaf_sparse, g)
    assert dense > 3 * 2**20  # control: the dense stage's peak is what the profile measured
    assert sparse < dense / 4, (sparse, dense)


@pytest.mark.parametrize("fails_on", [1, 2])
def test_a_lanczos_run_that_does_not_converge_is_refused(monkeypatch, fails_on):
    from scipy.sparse.linalg import ArpackNoConvergence
    real, calls = st.eigsh, []

    def eigsh(*args, **kwargs):
        calls.append(1)
        if len(calls) == fails_on:
            raise ArpackNoConvergence("no convergence", np.zeros(0), np.zeros((0, 0)))
        return real(*args, **kwargs)

    monkeypatch.setattr(st, "eigsh", eigsh)
    with pytest.raises(PortError, match="Lanczos found no"):
        st.rotations_sheaf_sparse(ring(40, 1 + 0j))
    assert len(calls) == fails_on


def test_the_deflated_operator_handed_to_lanczos_is_hermitian_as_eigsh_requires(monkeypatch):
    # For an exact eigenvector x, M and the projection commute and projecting once would do; x is only as exact as
    # Lanczos's tolerance, so the operator must be Hermitian for any unit x. Here x is a little off.
    real, handed = st.eigsh, []

    def eigsh(A, *args, **kwargs):
        handed.append(A)
        lam, x = real(A, *args, **kwargs)
        if len(handed) == 1:
            x = x + 1e-3 * np.random.default_rng(7).standard_normal(x.shape)
            x = x / np.linalg.norm(x)
        return lam, x

    monkeypatch.setattr(st, "eigsh", eigsh)
    world, g, _ = setup(9301, 150, 1e-2)
    st.rotations_sheaf_sparse(g)
    assert len(handed) == 2
    rng = np.random.default_rng(5)
    u, v = (rng.standard_normal(len(g.agents)) + 1j * rng.standard_normal(len(g.agents)) for _ in range(2))
    A = handed[1]
    assert abs(np.vdot(A @ u, v) - np.vdot(u, A @ v)) <= 1e-12 * np.linalg.norm(u) * np.linalg.norm(v)


def test_a_top_eigenvector_of_any_length_gives_the_same_rotations(monkeypatch):
    # eigsh's vectors have length 1, but its documentation doesn't promise it; the deflation needs it.
    world, g, _ = setup(9301, 150, 1e-2)
    expected = st.rotations_sheaf_sparse(g)
    real, calls = st.eigsh, []

    def eigsh(*args, **kwargs):
        calls.append(1)
        lam, x = real(*args, **kwargs)
        return (lam, 3 * x) if len(calls) == 1 else (lam, x)

    monkeypatch.setattr(st, "eigsh", eigsh)
    assert np.abs(st.rotations_sheaf_sparse(g) - expected).max() <= 1e-12
