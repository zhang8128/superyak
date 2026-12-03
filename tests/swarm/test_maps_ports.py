"""One conformance suite per port of the maps glue (spec 2026-12-02-maps-stage-contracts.md).

Rotations and scales take the graph; offsets take the graph and frames, and give the least-squares optimum over the
stage's declared edges for every frames in its range. offsets_tree takes only the tree's own frames and refuses
others; the registered A4 alone runs its unchanged arithmetic, through fits.REGISTERED_EXCEPTIONS. Development seeds
9200-9204, except one test that reruns spent grid seed 6000 to match committed rows exactly (no new claim).

The same contracts hold on graph_capped's graphs (spec 2026-12-03-maps-pairs-per-agent.md, build step 4): arm E, every
holder drawn, and arm S(4), 4 per station, both at k = 20 from the case's anchor.
"""
from __future__ import annotations

import json
import platform
import warnings
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from swarm.maps import drive, fits
from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.ports import PortError

ROOT = Path(__file__).resolve().parents[2]
ROWS = ROOT / "docs/superpowers/results/2026-12-02-maps-glue-grid/grid/rows.jsonl"
CASES = ((9200, 150, 1e-2), (9201, 450, 1e-3), (9203, 50, 1e-4))
OFFSETS = {"tree": st.offsets_tree, "tree_refit": st.offsets_tree_refit, "global": st.offsets_global,
           "global_pairs": st.offsets_global_pairs}  # every implementation of the offsets port, by its declared name
ROTATIONS = {**fits.ROTATIONS, "sheaf_sparse": st.rotations_sheaf_sparse}  # every implementation of the port
TOLERANCE = 1e-9  # optimality, as a share of scale; measured at most 2.1e-13 (port_check.py)


@lru_cache(maxsize=None)
def setup(seed, agents, noise):
    return drive.setup(seed, agents, noise)


def edges(g, declared):
    if declared == "tree":
        return [(p, c) for p, c, _, _ in g.tree]
    assert declared == "shared", declared
    return [(a, b) for a, b, _ in g.shared]


def optimality(g, z, w, declared):
    """The largest gradient, over offsets other than the anchor's, of the misfit at shared stations summed over the
    declared edges, as a share of the largest |z p|. 0 at the least-squares optimum."""
    grad = np.zeros(len(g.agents), dtype=complex)
    for a, b in edges(g, declared):
        for s in sorted(set(g.maps[a]) & set(g.maps[b])):
            r = z[a] * g.maps[a][s] + w[a] - z[b] * g.maps[b][s] - w[b]
            grad[a] += r
            grad[b] -= r
    grad[g.anchor] = 0
    return np.abs(grad).max() / (np.abs(z).max() * max(abs(p) for m in g.maps for p in m.values()))


def in_range(name):
    """Every (rotations, scales) pair of names whose frames the offsets stage `name` takes."""
    taken = fits.OFFSET_RANGE[name]
    return [(r, s) for r in fits.ROTATIONS for s in fits.SCALES if taken is None or (r, s) in taken]


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("name", sorted(ROTATIONS))
def test_rotations_have_modulus_1_and_are_exactly_1_at_the_anchor(case, name):
    world, g, _ = setup(*case)
    z = ROTATIONS[name](g)
    assert z.shape == (len(g.agents),) and np.all(np.isfinite(z))
    assert np.abs(np.abs(z) - 1).max() < 1e-12
    assert z[g.anchor] == 1


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("name", sorted(fits.SCALES))
def test_scales_are_positive_reals_and_exactly_1_at_the_anchor(case, name):
    world, g, _ = setup(*case)
    k = np.asarray(fits.SCALES[name](g))
    assert k.shape == (len(g.agents),) and np.all(np.isfinite(k))
    assert np.all(np.imag(k) == 0) and np.all(np.real(k) > 0)
    assert k[g.anchor] == 1


def test_every_offsets_implementation_declares_its_edges_and_range():
    assert set(fits.OFFSET_EDGES) == set(fits.OFFSET_RANGE) == set(OFFSETS)
    assert fits.OFFSET_EDGES == {"tree": "tree", "tree_refit": "tree", "global": "shared", "global_pairs": "shared"}
    assert fits.OFFSET_RANGE == {"tree": {("tree", "tree")}, "tree_refit": None, "global": None, "global_pairs": None}
    assert set(fits.OFFSETS) <= set(OFFSETS) and all(fits.OFFSETS[n] is OFFSETS[n] for n in fits.OFFSETS)


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("name", sorted(OFFSETS))
def test_offsets_are_the_optimum_over_their_declared_edges_for_every_frames_in_their_range(case, name):
    world, g, _ = setup(*case)
    for rotations, scales in in_range(name):
        z = fits.ROTATIONS[rotations](g) * fits.SCALES[scales](g)
        w = OFFSETS[name](g, z)
        assert w[g.anchor] == 0
        assert optimality(g, z, w, fits.OFFSET_EDGES[name]) < TOLERANCE, (rotations, scales)


@pytest.mark.parametrize("case", CASES)
def test_control_the_unchecked_tree_offsets_miss_the_optimum_on_sheaf_frames(case):
    world, g, _ = setup(*case)
    z = st.rotations_sheaf(g) * st.scales_log(g)
    assert optimality(g, z, st.offsets_tree_unchecked(g, z), "tree") > 1e-3  # measured 1.6e-2 to 2.1


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("frames", [("sheaf", "log"), ("tree", "log"), ("sheaf", "tree")])
def test_tree_offsets_refuse_frames_that_are_not_the_tree_s_own(case, frames):
    world, g, _ = setup(*case)
    z = fits.ROTATIONS[frames[0]](g) * fits.SCALES[frames[1]](g)
    with pytest.raises(PortError, match="tree's own frames"):
        st.offsets_tree(g, z)


@pytest.mark.parametrize("u", [complex("nan"), complex("inf"), 0j], ids=["nan", "inf", "zero"])
@pytest.mark.parametrize("edge", [0, 1])
def test_a_tree_edge_whose_u_is_not_a_frame_ratio_is_refused_without_a_warning(u, edge):
    # Python's max skips a NaN after the first item, so the check must hold on every edge, not on a maximum.
    tree = [(0, 1, 1 + 0j, 0j), (1, 2, 1 + 0j, 0j)]
    tree[edge] = (*tree[edge][:2], u, 0j)
    g = st.Graph(maps=({}, {}, {}), agents=(0, 1, 2), anchor=0, pairs=(), tree=tuple(tree), shared=())
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(PortError, match="tree's own frames"):
            st.offsets_tree(g, np.ones(3, dtype=complex))
        assert np.array_equal(st.offsets_tree(st.Graph(maps=({}, {}, {}), agents=(0, 1, 2), anchor=0, pairs=(),
                                                       tree=((0, 1, 1 + 0j, 0j), (1, 2, 1 + 0j, 0j)), shared=()),
                                              np.ones(3, dtype=complex)), np.zeros(3))  # control: u = 1 is taken


@pytest.mark.parametrize("case", CASES)
def test_on_the_tree_s_own_frames_the_checked_and_unchecked_tree_offsets_agree_exactly(case):
    world, g, _ = setup(*case)
    z = st.rotations_tree(g) * st.scales_tree(g)
    assert np.array_equal(st.offsets_tree(g, z), st.offsets_tree_unchecked(g, z))


def test_at_zero_noise_sheaf_frames_are_the_tree_s_own_and_are_taken():
    world, g, evaluated = setup(9202, 150, 0.0)
    z = st.rotations_sheaf(g) * st.scales_log(g)  # within 3.2e-14 of the tree's own frames (port_check.py)
    assert fits.error(world, g, z, st.offsets_tree(g, z), evaluated) < 1e-9


@pytest.mark.parametrize("name", ["unchecked", *sorted(OFFSETS)])
def test_every_offsets_implementation_refuses_frames_that_are_not_frames(name):
    stage = st.offsets_tree_unchecked if name == "unchecked" else OFFSETS[name]
    world, g, _ = setup(9200, 50, 1e-3)
    for bad in (np.zeros(len(g.agents)), np.ones(len(g.agents) + 1), np.full(len(g.agents), np.nan)):
        with pytest.raises(PortError, match="frame"):
            stage(g, bad)


def test_composes_by_value_and_a4_is_the_only_registered_exception():
    for name in ("chain", "sync", "A1", "A2", "A3", "sync_w"):
        assert fits.composes(name) is True, name
    assert fits.composes("A4") is False
    assert set(fits.REGISTERED_EXCEPTIONS) == {"A4"}
    assert fits.REGISTERED_EXCEPTIONS["A4"] is st.offsets_tree_unchecked
    every = {**fits.FITS, **fits.SECONDARY, **fits.ADDED}
    assert {n for n in every if not fits.composes(n)} == set(fits.REGISTERED_EXCEPTIONS)


def test_composes_reads_a_range_as_rotations_then_scales(monkeypatch):
    # The registered range, ("tree", "tree"), is symmetric, so it can't show the order (Rio Grande's survivor,
    # 915dff9f).
    monkeypatch.setitem(fits.OFFSET_RANGE, "tree", {("sheaf", "log")})
    monkeypatch.setitem(fits.FITS, "X", ("sheaf", "log", "tree"))
    monkeypatch.setitem(fits.FITS, "Y", ("tree", "tree", "tree"))
    assert fits.composes("X") is True and fits.composes("Y") is False


def test_composes_refuses_a_name_that_is_not_a_fit():
    for bad in ("A5", "", None, 3, "x" * 100_000, ["sync_w"]):  # a list can't be a dict key: a TypeError unguarded
        with pytest.raises(PortError) as refused:
            fits.composes(bad)
        assert len(str(refused.value)) < 1_000


@pytest.mark.parametrize("name", sorted({**fits.FITS, **fits.SECONDARY, **fits.ADDED}))
def test_each_fit_s_offsets_come_from_its_own_stage_and_only_a4_runs_unchecked(name):
    world, g, _ = setup(9201, 450, 1e-3)
    rotations, scales, offsets = {**fits.FITS, **fits.SECONDARY, **fits.ADDED}[name]
    z, w = fits.frames(g, name)
    assert np.array_equal(z, fits.ROTATIONS[rotations](g) * fits.SCALES[scales](g))
    stage = fits.REGISTERED_EXCEPTIONS.get(name, fits.OFFSETS[offsets])
    assert stage is (st.offsets_tree_unchecked if name == "A4" else fits.OFFSETS[offsets])
    assert np.array_equal(w, stage(g, z))


def test_the_registered_rows_of_seed_6000_at_50_agents_reproduce():
    """Exactly on the grid's own setup (the Pi: Linux aarch64, the stamp's versions); elsewhere to 1e-9, since another
    BLAS sums in another order (the Mac: up to 4.1e-13 relative). The thread count isn't set here: in-process,
    drive.one_thread() comes after numpy has loaded. Rio Grande ran this test alone on the Pi with
    OPENBLAS_NUM_THREADS at 1, 2 and 4, and it took the exact path each time (915dff9f)."""
    stamp = json.loads((ROWS.parent / "run.json").read_text())
    exact = (platform.system(), platform.machine()) == ("Linux", "aarch64") and drive.versions() == stamp["versions"]
    committed = [json.loads(line) for line in ROWS.read_text().splitlines()]
    mine = [r for r in committed if r["seed"] == 6000 and r["agents"] == 50]
    assert [r["noise"] for r in mine] == [1e-4, 1e-3, 1e-2] and len(mine[0]["errors"]) == 5
    for row in mine:
        got = drive.run(6000, 50, row["noise"])
        if exact:
            assert got == row
        else:
            rest = {k: v for k, v in row.items() if k != "errors"}
            assert {k: v for k, v in got.items() if k != "errors"} == rest
            assert got["errors"].keys() == row["errors"].keys()
            assert all(abs(got["errors"][f] - e) <= 1e-9 * e for f, e in row["errors"].items())


ARMS = {"E": None, "S(4)": 4}  # the capped arms' m: None for every holder, which is the exact cap
K = 20  # the cap the confirm run measured, which the spec keeps


@lru_cache(maxsize=None)
def capped(case, arm):
    """The case's world, its graph from graph_capped at k = 20 from the same anchor, and the evaluated agents."""
    world, g, evaluated = setup(*case)
    m = ARMS[arm] or len(world.maps)
    return world, pa.graph_capped(world.maps, g.agents[g.anchor], K, m, case[0]), evaluated


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("arm", sorted(ARMS))
def test_on_capped_graphs_every_rotations_stage_keeps_its_contract(case, arm):
    world, h, _ = capped(case, arm)
    for name, stage in sorted(ROTATIONS.items()):
        z = stage(h)
        assert z.shape == (len(h.agents),) and np.all(np.isfinite(z)), name
        assert np.abs(np.abs(z) - 1).max() < 1e-12, name
        assert z[h.anchor] == 1, name


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("arm", sorted(ARMS))
def test_on_capped_graphs_every_scales_stage_keeps_its_contract(case, arm):
    world, h, _ = capped(case, arm)
    for name, stage in sorted(fits.SCALES.items()):
        k = np.asarray(stage(h))
        assert k.shape == (len(h.agents),) and np.all(np.isfinite(k)), name
        assert np.all(np.imag(k) == 0) and np.all(np.real(k) > 0), name
        assert k[h.anchor] == 1, name


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("arm", sorted(ARMS))
def test_on_capped_graphs_every_offsets_stage_is_the_optimum_over_its_declared_edges(case, arm):
    world, h, _ = capped(case, arm)
    for name in sorted(OFFSETS):
        for rotations, scales in in_range(name):
            z = fits.ROTATIONS[rotations](h) * fits.SCALES[scales](h)
            w = OFFSETS[name](h, z)
            assert w[h.anchor] == 0, name
            assert optimality(h, z, w, fits.OFFSET_EDGES[name]) < TOLERANCE, (name, rotations, scales)


def _sync(g):
    """The arms' one fit (the spec's decision 3): sync, unweighted, by its sparse stages."""
    z = st.rotations_sheaf_sparse(g) * st.scales_log(g)
    return z, st.offsets_global_pairs(g, z)


def _weights_runs_cap(g, k):
    """The weights runs' exact cap (results/2026-12-02-maps-weights-dev/weights_dev.py, capped()), rebuilt: each agent
    keeps its k partners with the largest w, ties by index, a pair kept when either keeps it. g's agents and tree."""
    w = dict(zip(((a, b) for a, b, *_ in g.pairs), st.pair_weights(g)))
    near = {}
    for a, b, *_ in g.pairs:
        near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    top = {a: set(sorted(bs, key=lambda b: (-w[min(a, b), max(a, b)], b))[:k]) for a, bs in near.items()}
    kept = {(a, b) for a, b, *_ in g.pairs if b in top[a] or a in top[b]}
    return st.Graph(g.maps, g.agents, g.anchor, tuple(p for p in g.pairs if p[:2] in kept), g.tree,
                    tuple(s for s in g.shared if s[:2] in kept))


@pytest.mark.parametrize("case", CASES)
def test_arm_e_is_the_weights_runs_exact_cap_and_its_fit_is_theirs_bit_for_bit(case):
    world, g, evaluated = setup(*case)
    world, h, _ = capped(case, "E")
    exact = _weights_runs_cap(g, K)
    assert h.agents == exact.agents and h.anchor == exact.anchor  # every agent placed over the kept pairs
    assert (h.maps, h.pairs, h.shared) == (exact.maps, exact.pairs, exact.shared)
    (z, w), (z_exact, w_exact) = _sync(h), _sync(exact)
    assert np.array_equal(z, z_exact) and np.array_equal(w, w_exact)
    assert fits.error(world, h, z, w, evaluated) == fits.error(world, exact, z_exact, w_exact, evaluated)
    assert _weights_runs_cap(g, K - 1).pairs != exact.pairs or len(exact.pairs) == len(g.pairs)  # control: k matters
