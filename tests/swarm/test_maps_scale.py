"""The path toward 100,000 agents (swarm/maps/scale.py): the pairs runs' S(4) graph, and the fit whose two solves are
CG, as the solve confirm decided (docs/superpowers/results/2026-12-03-maps-solve/README.md). These tests use world
seeds 9360 to 9369, found nowhere else in tests/, swarm/ or docs/superpowers/ when they were written."""
from __future__ import annotations

import numpy as np
import pytest

from swarm.maps import fits
from swarm.maps import layout
from swarm.maps import partners as pa
from swarm.maps import scale
from swarm.maps import solve
from swarm.maps import stages as st
from swarm.maps import world
from swarm.ports import PortError


def case(seed: int, agents: int = 300, noise: float = 1e-3):
    w = world.nested(seed, agents, noise)
    anchor = fits.anchor(w.maps)
    return w, anchor, scale.graph(w.maps, anchor, seed)


def direct(g: st.Graph) -> tuple[np.ndarray, np.ndarray]:
    z = st.rotations_sheaf_sparse(g) * st.scales_log(g)
    return z, st.offsets_global_pairs(g, z)


def test_the_graph_is_the_pairs_runs_sampled_cap():
    """k = 20 and m = 4: the pairs confirm's S(4), drawn with the seed. The pairs' (a, b) are compared, as their u and
    v come from the closed form here (the pair fit's decision 9) and from least squares in graph_capped's default."""
    assert (scale.K, scale.M) == (20, 4)
    w, anchor, g = case(9360)
    h = pa.graph_capped(w.maps, anchor, 20, 4, 9360)
    assert g.agents == h.agents and g.anchor == h.anchor and g.shared == h.shared
    assert [(a, b) for a, b, _, _ in g.pairs] == [(a, b) for a, b, _, _ in h.pairs]


@pytest.mark.parametrize("seed", [9361, 9362])
def test_the_fit_is_the_direct_fit(seed):
    w, anchor, g = case(seed)
    z, off = scale.frames(g)
    zd, offd = direct(g)
    assert np.max(np.abs(z - zd)) <= 1e-8 * max(1.0, np.max(np.abs(zd)))
    assert np.max(np.abs(off - offd)) <= 1e-8 * max(1.0, np.max(np.abs(offd)))
    evaluated = list(g.agents[:50])
    assert abs(fits.error(w, g, z, off, evaluated) / fits.error(w, g, zd, offd, evaluated) - 1) <= 1e-8


def test_both_solves_go_through_the_cg_given():
    _, _, g = case(9363)
    cg = solve.CG()
    scale.frames(g, cg)
    assert len(cg.calls) == 2 and all(k >= 1 and r <= 1e-10 for k, r in cg.calls)  # scales_log's, then the offsets'


def test_by_default_it_makes_one_cg_without_jacobi(monkeypatch):
    made = []

    class Recorded(solve.CG):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

    monkeypatch.setattr(solve, "CG", Recorded)
    _, _, g = case(9364)
    scale.frames(g)
    assert len(made) == 1 and made[0].jacobi is False and len(made[0].calls) == 2


def test_it_never_builds_the_dense_sheaf(monkeypatch):
    """A path built on the dense sheaf passes the tests above (its mutant did, 2026-12-03), so no value here tells
    them apart. But the dense stage fills an agents-by-agents complex matrix, 100,000 squared times 16 bytes = 160 GB,
    before its eigh. The path must use the sparse one."""
    def dense(g):
        raise AssertionError("the dense sheaf was built")

    monkeypatch.setattr(st, "rotations_sheaf", dense)
    _, _, g = case(9367)
    z, _ = scale.frames(g)
    assert z.shape == (len(g.agents),)


@pytest.mark.parametrize("cg", ["CG", 1, True, st._anchored_solve, solve.CG, lambda *a: None, [solve.CG()]])
def test_frames_refuses_a_solve_that_is_not_a_cg(cg):
    _, _, g = case(9365, agents=60)
    with pytest.raises(PortError, match="cg must be a solve.CG"):
        scale.frames(g, cg)


def test_frames_refuses_what_is_not_a_graph():
    with pytest.raises(PortError, match="g must be a stages.Graph"):
        scale.frames({"agents": (0,)})


def test_the_graph_weighs_with_arm_n_and_builds_v_s_graph(monkeypatch):
    """Decision 7 of the layout spec (2026-12-06-maps-layout): on the Pi at 100,000 agents N kept its place (N / V
    0.6701 by the medians of three runs) and R tied (R / N 0.9573, over its 0.85 bar), so scale.graph passes N; the
    Graph is V's bit for bit, and graph_capped's default stays P (docs/superpowers/results/2026-12-06-maps-layout).
    N's answers equal V's, so the Graph can't tell them apart: which weighing runs is what's checked. V's Graph here
    is fitted at once, as scale.graph's is fitted by D (the assembly's decision 6, below)."""
    w = world.nested(9368, 300, 1e-3)
    anchor = fits.anchor(w.maps)
    real_n, real_v, n_calls, v_calls = layout.weigh, pa._weighed_at_once, [], []
    monkeypatch.setattr(layout, "weigh", lambda lay, a, drawn: n_calls.append(a) or real_n(lay, a, drawn))
    monkeypatch.setattr(pa, "_weighed_at_once", lambda *args: v_calls.append(args[1]) or real_v(*args))
    v_graph = pa.graph_capped(w.maps, anchor, 20, 4, 9368, st.pair_similarity_closed, "V", "at_once")
    assert v_calls and n_calls == []  # control: V's own build calls V, not N
    v_calls.clear()
    assert scale.graph(w.maps, anchor, 9368) == v_graph
    assert n_calls and v_calls == []
    n_calls.clear()
    assert pa.graph_capped(w.maps, anchor, 20, 4, 9368) == pa.graph_capped(w.maps, anchor, 20, 4, 9368, weighing="P")
    assert n_calls == [] and v_calls == []  # the default stays P: registered runs never run N or V


def test_the_graph_fits_the_kept_pairs_by_arm_d():
    """Decision 6 of the assembly spec (2026-12-07-maps-assemble): on the Pi at 100,000 agents D, the fit at once over
    the layout, kept its place (D / C 0.7170 by the medians of three runs), so scale.graph passes fitting "layout";
    its Graph is B's, the fit at once's, bit for bit (docs/superpowers/results/2026-12-07-maps-assemble). It replaced
    the pair fit spec's decision 9, the closed form pair by pair (C), which still fits the tree; graph_capped's
    defaults stay L. At the origin and on the maps moved by 1e6 (1 + 1j), where least squares is off on every pair."""
    w = world.nested(9369, 300, 1e-3)
    far = [{s: p + 1e6 * (1 + 1j) for s, p in m.items()} for m in w.maps]
    for maps in (w.maps, far):
        anchor = fits.anchor(maps)
        at_once = pa.graph_capped(maps, anchor, 20, 4, 9369, st.pair_similarity_closed, "V", "at_once")
        assert scale.graph(maps, anchor, 9369) == at_once
        assert pa.graph_capped(maps, anchor, 20, 4, 9369, weighing="V") != at_once  # control: L's Graph differs here
    anchor = fits.anchor(w.maps)
    closed = pa.graph_capped(w.maps, anchor, 20, 4, 9369, st.pair_similarity_closed, "V")
    assert closed != scale.graph(w.maps, anchor, 9369)  # control: C's Graph, pair by pair, differs at the origin


def test_the_graph_fits_by_layout_fitted_not_by_b_s_gather(monkeypatch):
    """D's Graph is B's bit for bit, so no Graph tells them apart: which fitting runs is what's checked. One call of
    layout.fitted, from N's layout; B's gather never runs."""
    w = world.nested(9368, 300, 1e-3)
    anchor = fits.anchor(w.maps)
    real, calls = layout.fitted, []
    monkeypatch.setattr(layout, "fitted", lambda *args: calls.append(len(args[2])) or real(*args))

    def broken(*_):
        raise AssertionError("B's gather ran")

    monkeypatch.setattr(pa, "_chunk_at_once", broken)
    g = scale.graph(w.maps, anchor, 9368)
    assert calls == [len(g.pairs)] and len(g.pairs) > 1000


def test_the_graph_refuses_a_bad_seed_as_graph_capped_does():
    w = world.nested(9366, 60, 1e-3)
    with pytest.raises(PortError):
        scale.graph(w.maps, fits.anchor(w.maps), -1)
