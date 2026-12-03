"""An iterative anchored solve (swarm/maps/solve.py): conjugate gradients with a Jacobi preconditioner, a second
implementation of the stages' direct solve (stages._anchored_solve, spsolve). The scale runs found the direct solve's
factorization the fit's superlinear cost (docs/superpowers/results/2026-12-03-maps-pairs-scale/). This one is held to
the direct solve here, refuses an answer whose true residual it can't vouch for, and keeps a place in a fit only by a
measured gain. Development seeds only.
"""
from __future__ import annotations

import inspect
from functools import lru_cache

import numpy as np
import pytest
import scipy.sparse as sp

from swarm.maps import drive, solve, world
from swarm.maps import stages as st
from swarm.ports import PortError


def laplacian(seed, n, extra, weighted):
    """A random connected graph's Laplacian as (rows, cols, vals): a random tree, `extra` more edges, weights 1 to 5."""
    rng = np.random.default_rng(seed)
    a, b = [int(rng.integers(i)) for i in range(1, n)], list(range(1, n))
    for _ in range(extra):
        i, j = rng.choice(n, 2, replace=False)
        a.append(int(i)); b.append(int(j))
    w = rng.uniform(1.0, 5.0, len(a)) if weighted else np.ones(len(a))
    return a + b + a + b, a + b + b + a, list(np.concatenate([w, w, -w, -w]))


def path(n):
    a, b = list(range(n - 1)), list(range(1, n))
    return a + b + a + b, a + b + b + a, [1.0] * (2 * (n - 1)) + [-1.0] * (2 * (n - 1))


def right_side(seed, n, kind):
    rng = np.random.default_rng(seed + 1)
    rhs = rng.normal(size=n)
    return rhs + 1j * rng.normal(size=n) if kind == "complex" else rhs


def reduced(n, anchor, rows, cols, vals):
    keep = [i for i in range(n) if i != anchor]
    return sp.coo_matrix((vals, (rows, cols)), shape=(n, n)).tocsr()[keep][:, keep], keep


CASES = [(9310, 2, 0, False), (9311, 50, 0, False), (9312, 300, 600, True), (9313, 1000, 5000, False),
         (9314, 400, 0, True)]


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("kind", ["real", "complex"])
def test_it_agrees_with_the_direct_solve_and_keeps_the_anchor_at_0(case, kind):
    seed, n, extra, weighted = case
    rows, cols, vals = laplacian(seed, n, extra, weighted)
    rhs, anchor = right_side(seed, n, kind), n // 2
    direct = st._anchored_solve(n, anchor, rows, cols, vals, rhs)
    x = solve.CG(rtol=1e-12)(n, anchor, rows, cols, vals, rhs)
    assert x.dtype == direct.dtype and x.shape == (n,) and x[anchor] == 0
    assert np.max(np.abs(x - direct)) <= 1e-8 * max(1.0, np.max(np.abs(direct)))


@pytest.mark.parametrize("case", CASES)
def test_the_residual_it_records_is_the_true_one_and_under_its_tolerance(case):
    seed, n, extra, weighted = case
    rows, cols, vals = laplacian(seed, n, extra, weighted)
    rhs = right_side(seed, n, "complex")
    cg = solve.CG(rtol=1e-9)
    x = cg(n, 0, rows, cols, vals, rhs)
    L, keep = reduced(n, 0, rows, cols, vals)
    true = np.linalg.norm(L @ x[keep] - rhs[keep]) / np.linalg.norm(rhs[keep])
    (iterations, residual), = cg.calls
    assert residual == pytest.approx(true, rel=1e-6, abs=1e-15) and residual <= 1e-9 and iterations >= 1


@pytest.mark.parametrize("kind", ["real", "complex"])
def test_without_the_preconditioner_it_still_agrees_with_the_direct_solve(kind):
    rows, cols, vals = laplacian(9326, 300, 600, True)
    rhs = right_side(9326, 300, kind)
    direct = st._anchored_solve(300, 7, rows, cols, vals, rhs)
    cg = solve.CG(rtol=1e-12, jacobi=False)
    x = cg(300, 7, rows, cols, vals, rhs)
    assert np.max(np.abs(x - direct)) <= 1e-8 * max(1.0, np.max(np.abs(direct))) and cg.calls[0][0] >= 1


def test_the_preconditioner_acts_where_the_weights_spread():
    """Weights from 1 to 10,000: the diagonal scaling should cut the iterations (it is a structure, so its gain on the
    maps' own graphs is for the measurement, not this test)."""
    n = 400
    rng = np.random.default_rng(9327)
    rows, cols, _ = laplacian(9327, n, 400, False)
    m = len(rows) // 4
    w = 10.0 ** rng.uniform(0, 4, m)
    vals = list(np.concatenate([w, w, -w, -w]))
    rhs = right_side(9327, n, "real")
    with_j, without = solve.CG(jacobi=True), solve.CG(jacobi=False)
    with_j(n, 0, rows, cols, vals, rhs)
    without(n, 0, rows, cols, vals, rhs)
    assert with_j.calls[0][0] < without.calls[0][0]


def test_the_default_runs_without_the_preconditioner_as_the_confirm_decided():
    """The solve confirm's rule: Jacobi keeps its place as the default only by a fit at least 15% faster than C0's at
    100,000 on the Pi. It was 10.8% (docs/superpowers/results/2026-12-03-maps-solve/README.md), so the default is
    off."""
    n = 400
    rows, cols, vals = laplacian(9334, n, 400, True)
    rhs = right_side(9334, n, "real")
    plain, off = solve.CG(), solve.CG(jacobi=False)
    plain(n, 0, rows, cols, vals, rhs)
    off(n, 0, rows, cols, vals, rhs)
    assert plain.jacobi is False and plain.calls[0][0] == off.calls[0][0]


def test_it_refuses_when_it_does_not_converge():
    rows, cols, vals = path(400)  # a path: CG needs about as many iterations as agents
    with pytest.raises(PortError, match="did not converge in 5 iterations"):
        solve.CG(maxiter=5)(400, 0, rows, cols, vals, right_side(9320, 400, "real"))


def test_it_refuses_an_answer_whose_true_residual_is_over_its_tolerance(monkeypatch):
    """CG's own stopping test reads a recurrence; the answer is checked against the matrix itself."""
    rows, cols, vals = laplacian(9321, 50, 20, False)
    monkeypatch.setattr(solve, "cg", lambda A, b, **kw: (np.zeros_like(b), 0))  # says it converged, and hasn't
    with pytest.raises(PortError, match="residual"):
        solve.CG()(50, 0, rows, cols, vals, right_side(9321, 50, "real"))


def test_it_refuses_an_answer_just_over_its_tolerance(monkeypatch):
    """The check is the tolerance itself, not a loose multiple of it: an answer at 3 x rtol is refused."""
    n, rtol = 60, 1e-9
    rows, cols, vals = laplacian(9324, n, 30, True)
    rhs = right_side(9324, n, "real")
    L, keep = reduced(n, 0, rows, cols, vals)
    y = st._anchored_solve(n, 0, rows, cols, vals, rhs)[keep]
    v = np.random.default_rng(9324).normal(size=len(keep))
    off = y + 3 * rtol * np.linalg.norm(rhs[keep]) / np.linalg.norm(L @ v) * v  # true residual about 3 x rtol
    monkeypatch.setattr(solve, "cg", lambda A, b, **kw: (off, 0))
    with pytest.raises(PortError, match="over its tolerance"):
        solve.CG(rtol=rtol)(n, 0, rows, cols, vals, rhs)


def test_an_agent_with_no_edge_is_refused_not_divided_by():
    """The stages refuse such a graph before they solve (_joined); a direct caller gets a refusal too."""
    rows, cols, vals = laplacian(9325, 20, 5, False)
    with pytest.raises(PortError, match="no edge"):
        solve.CG()(21, 0, rows, cols, vals, right_side(9325, 21, "real"))  # agent 20 has no edge


def two_pieces(n1, n2, weighted):
    """The anchor's piece, agents 0 to n1 - 1, and a piece apart from it, agents n1 to n1 + n2 - 1, each connected."""
    r1, c1, v1 = laplacian(9330, n1, n1, weighted)
    r2, c2, v2 = laplacian(9331, n2, n2, weighted)
    return r1 + [i + n1 for i in r2], c1 + [j + n1 for j in c2], v1 + v2


def fits_the_piece_apart(n1, n2):
    """A right side that sums to 0 over the piece apart, so CG's system there is consistent: without a check, CG
    answers it with a free constant on that piece and a tiny residual."""
    rhs = right_side(9332, n1 + n2, "real")
    rhs[n1:] -= rhs[n1:].mean()
    return rhs


@pytest.mark.parametrize("anchor, count, first", [(0, 25, 40), (43, 40, 0)])  # the anchor in either piece
@pytest.mark.parametrize("rhs", ["fits", "does not fit", "zero"])
def test_a_piece_apart_from_the_anchor_is_refused_whatever_the_right_side(rhs, anchor, count, first):
    """Nothing fixes the piece's values relative to the anchor. Unchecked, CG answered a right side that fits with a
    free constant there, silently, and refused one that doesn't as "did not converge"; the direct solve gives NaN."""
    n1, n2 = 40, 25
    rows, cols, vals = two_pieces(n1, n2, True)
    b = {"fits": fits_the_piece_apart(n1, n2), "does not fit": right_side(9332, n1 + n2, "real"),
         "zero": np.zeros(n1 + n2)}[rhs]
    cg = solve.CG()
    with pytest.raises(PortError, match=rf"{count} of the {n1 + n2} agents lie apart from the anchor \(the first is "
                                        rf"agent {first}\)"):
        cg(n1 + n2, anchor, rows, cols, vals, b)
    assert cg.calls == []


def test_an_edge_of_weight_0_joins_nothing():
    """Its entries are stored, as zeros, so the matrix's pattern joins the pieces while L x = rhs doesn't."""
    n1, n2 = 40, 25
    rows, cols, vals = two_pieces(n1, n2, False)
    rows, cols, vals = rows + [0, n1, 0, n1], cols + [0, n1, n1, 0], vals + [0.0, 0.0, 0.0, 0.0]
    with pytest.raises(PortError, match=r"25 of the 65 agents lie apart from the anchor \(the first is agent 40\)"):
        solve.CG()(n1 + n2, 0, rows, cols, vals, fits_the_piece_apart(n1, n2))


def test_an_anchor_with_no_edge_leaves_every_other_agent_apart():
    rows, cols, vals = laplacian(9330, 30, 30, False)
    shifted = ([i + 1 for i in rows], [j + 1 for j in cols], vals)  # agent 0, the anchor, has no edge
    with pytest.raises(PortError, match=r"30 of the 31 agents lie apart from the anchor \(the first is agent 1\)"):
        solve.CG()(31, 0, *shifted, right_side(9330, 31, "real"))


def test_the_pieces_check_passes_a_connected_graph_whose_anchor_is_not_agent_0():
    """The control for the two tests above: one piece, the anchor in its middle, solved as before."""
    rows, cols, vals = laplacian(9330, 65, 65, True)
    b = right_side(9332, 65, "real")
    x = solve.CG()(65, 33, rows, cols, vals, b)
    assert x[33] == 0.0 and np.allclose(x, st._anchored_solve(65, 33, rows, cols, vals, b), rtol=0, atol=1e-8)


def test_a_lone_anchor_and_a_zero_right_side_need_no_iterations():
    cg = solve.CG()
    assert cg(1, 0, [], [], [], np.zeros(1)).tolist() == [0.0]
    rows, cols, vals = laplacian(9322, 30, 10, True)
    x = cg(30, 3, rows, cols, vals, np.zeros(30, dtype=complex))
    assert x.dtype == complex and not np.any(x) and cg.calls == [(0, 0.0), (0, 0.0)]


@pytest.mark.parametrize("bad", [np.inf, -np.inf, np.nan])
def test_a_right_side_that_is_not_finite_is_refused_not_solved(bad):
    rows, cols, vals = laplacian(9323, 20, 5, False)
    rhs = right_side(9323, 20, "real")
    rhs[4] = bad
    with pytest.raises(PortError, match="not finite"):
        solve.CG()(20, 0, rows, cols, vals, rhs)


@pytest.mark.parametrize("settings", [{"rtol": 0.0}, {"rtol": -1e-9}, {"rtol": float("nan")}, {"rtol": 1.0},
                                      {"rtol": float("inf")}, {"rtol": "1e-9"}, {"rtol": 1}, {"maxiter": 0},
                                      {"maxiter": -3}, {"maxiter": 2.5}, {"maxiter": True}, {"maxiter": "9"},
                                      {"rtol": 10**5000}, {"maxiter": -10**5000},  # repr of these raises ValueError
                                      {"jacobi": 1}, {"jacobi": "no"}, {"jacobi": None}])
def test_settings_that_cannot_hold_are_refused(settings):
    with pytest.raises(PortError):
        solve.CG(**settings)


@lru_cache(maxsize=None)
def nested_graph():
    m = world.nested(9300, 450, 1e-3).maps
    return st.graph(m, drive.fits.anchor(m))


def test_the_stages_fit_alike_with_it_to_1e_8():
    g, cg = nested_graph(), solve.CG()
    s, t = st.scales_log(g), st.scales_log(g, solve=cg)
    assert np.max(np.abs(t / s - 1)) <= 1e-8
    z = st.rotations_sheaf(g) * s
    for offsets in (st.offsets_global, st.offsets_global_pairs):
        w, v = offsets(g, z), offsets(g, z, solve=cg)
        assert np.max(np.abs(v - w)) <= 1e-8 * max(1.0, np.max(np.abs(w)))
    assert len(cg.calls) == 3 and all(k >= 1 for k, _ in cg.calls)


def test_the_stages_keep_the_direct_solve_by_default():
    g = nested_graph()
    for stage in (st.scales_log, st.offsets_global, st.offsets_global_pairs):
        assert inspect.signature(stage).parameters["solve"].default is st._anchored_solve
    z = st.rotations_sheaf(g) * st.scales_log(g)
    assert np.array_equal(st.scales_log(g), st.scales_log(g, solve=st._anchored_solve))
    for offsets in (st.offsets_global, st.offsets_global_pairs):
        assert np.array_equal(offsets(g, z), offsets(g, z, solve=st._anchored_solve))
