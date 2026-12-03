"""The weighted sync fit (spec docs/superpowers/specs/2026-12-03-maps-weighted-fit.md, draft 2): build steps 1 to 7, and
Rio Grande's review of b6b25de5 (the weights' units). Step 1 is pair_weights. For a pair (i, j) with shared stations
C, S_k = sum over C of |p - mean p|^2 in agent k's own frame, and w = 1 / (1/S_i + 1/S_j): the inverse of the
variance of the pair's rotation angle and log |u| when every frame has noise of one size (weights-dev README;
confirmed 40 of 40, weights-confirm README).
"""
from __future__ import annotations

import decimal
import json
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from swarm.maps import stages as st
from swarm.ports import PortError


def quietly(call):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return call()


def three(maps=None, shared=None):
    """3 agents, every pair linked. Agent 0 holds stations 0, 1, 2 at 0, 2, 2i; agent 1 the same at half the size;
    agent 2 holds only 1 and 2, at 0 and 3. g.shared is listed in the reverse of g.pairs' order, so a weight taken by
    position instead of by pair lands on the wrong one."""
    maps = maps or ({0: 0j, 1: 2 + 0j, 2: 2j}, {0: 0j, 1: 1 + 0j, 2: 1j}, {1: 0j, 2: 3 + 0j})
    pairs = ((0, 1, 1 + 0j, 0j), (0, 2, 1 + 0j, 0j), (1, 2, 1 + 0j, 0j))
    shared = shared or ((1, 2, (1, 2)), (0, 2, (1, 2)), (0, 1, (0, 1, 2)))
    return st.Graph(maps=maps, agents=(0, 1, 2), anchor=0, pairs=pairs, tree=pairs[:2], shared=shared)


# By hand. (0, 1) on stations 0, 1, 2: S_0 = 8/9 + 20/9 + 20/9 = 16/3, S_1 = S_0 / 4 = 4/3, w = 1 / (3/16 + 12/16).
# (0, 2) on 1, 2: S_0 = 2 + 2 = 4, S_2 = 1.5^2 + 1.5^2 = 9/2, w = 1 / (1/4 + 2/9).
# (1, 2) on 1, 2: S_1 = 1/2 + 1/2 = 1, S_2 = 9/2, w = 1 / (1 + 2/9).
BY_HAND = [16 / 15, 36 / 17, 9 / 11]


def test_pair_weights_match_a_hand_computation_in_the_order_of_g_pairs():
    w = quietly(lambda: st.pair_weights(three()))
    assert isinstance(w, np.ndarray) and w.shape == (3,)
    assert np.allclose(w, BY_HAND, rtol=1e-13, atol=0)


def test_a_pair_s_weight_does_not_change_when_its_two_frames_swap():
    g = three()
    swapped = replace(g, maps=(g.maps[1], g.maps[0], g.maps[2]))
    assert quietly(lambda: st.pair_weights(swapped))[0] == quietly(lambda: st.pair_weights(g))[0]


def test_a_graph_with_no_pairs_has_no_weights():
    g = replace(three(), pairs=(), tree=(), shared=())
    assert quietly(lambda: st.pair_weights(g)).shape == (0,)


def with_agent_2(stations):
    return three(maps=three().maps[:2] + (stations,))


REFUSED = {
    # agent 2's two stations at one place: the pairs (0, 2) and (1, 2) fix nothing in its frame
    "no spread": (lambda: with_agent_2({1: 5 + 0j, 2: 5 + 0j}), r"the pair \(0, 2\).*no spread"),
    "nan": (lambda: with_agent_2({1: complex("nan"), 2: 3 + 0j}), r"the pair \(0, 2\).*station 1 .*not a finite pos"),
    "inf": (lambda: with_agent_2({1: 0j, 2: complex(float("inf"), 0)}),
            r"the pair \(0, 2\).*station 2 .*not a finite pos"),
    "overflows": (lambda: with_agent_2({1: 0j, 2: 1e200 + 0j}), r"the pair \(0, 2\).*not finite"),  # 1e400
    "no entry": (lambda: three(shared=((1, 2, (1, 2)), (0, 1, (0, 1, 2)))), r"the pair \(0, 2\).*no entry"),
    "one station": (lambda: three(shared=((1, 2, (1, 2)), (0, 2, (1,)), (0, 1, (0, 1, 2)))),
                    r"the pair \(0, 2\).*fewer than 2"),
    "not held": (lambda: three(shared=((1, 2, (1, 2)), (0, 2, (1, 2, 9)), (0, 1, (0, 1, 2)))),
                 r"the pair \(0, 2\).*does not hold station 9"),
    # Step 7's hostile pass: a position that isn't a number crashed pair_weights (TypeError, OverflowError,
    # ValueError) where the registered stages refuse it as "not a finite position", by _finite_number.
    **{f"position {name}": (lambda v=v: with_agent_2({1: v, 2: 3 + 0j}),
                            r"the pair \(0, 2\): station 1 in agent 2's map is at .*not a finite position")
       for name, v in (("str", "abc"), ("None", None), ("10**400", 10 ** 400), ("surrogate", "\ud800"),
                       ("list", [1, 2]), ("Decimal", decimal.Decimal(1)))},
    # Rio Grande on b6b25de5: an int position finite as a number but huge squares past float range in _spread; it
    # crashed with OverflowError, and is a spread that isn't finite
    **{f"int 10**{k}": (lambda k=k: with_agent_2({1: 10 ** k, 2: 3 + 0j}),
                        r"the pair \(0, 2\): its shared stations' spread in agent 2's frame is .*not finite")
       for k in (160, 300)},
    # spreads above 0 but so small that 1/S overflows: w would come out 0, a weight that drops the pair unsaid
    "out of range": (lambda: three(maps=({0: 0j, 1: 1e-155 + 0j, 2: 0j}, {0: 0j, 1: 1e-155 + 0j, 2: 1e-155j},
                                         {1: 0j, 2: 3 + 0j})),
                     r"the pair \(0, 1\).*floating point range"),
}


@pytest.mark.parametrize("fault", sorted(REFUSED))
def test_pair_weights_refuse_a_pair_they_cannot_weigh_with_a_port_error_naming_it(fault):
    build, message = REFUSED[fault]
    with pytest.raises(PortError, match=message):
        quietly(lambda: st.pair_weights(build()))
    assert np.allclose(quietly(lambda: st.pair_weights(three())), BY_HAND)  # control: the same graph, no fault


def test_a_tiny_spread_above_zero_is_honest_and_gets_a_tiny_finite_weight():
    # agent 2's stations 1e-150 apart: S_2 = 5e-301, a normal float, and 1/S_2 = 2e300 still fits
    w = quietly(lambda: st.pair_weights(with_agent_2({1: 0j, 2: 1e-150 + 0j})))
    assert np.all(np.isfinite(w)) and np.all(w > 0)
    assert 0 < w[1] < 1e-299 and w[0] == pytest.approx(BY_HAND[0], rel=1e-13)


# Build step 2: _weighted_sheaf(g, w) and _weighted_log(g, w), w in g.pairs' order.

DEVELOPMENT_SEEDS = (9400, 9401, 9402, 9403, 9404)  # the spec's; found only there, by a search that found 9340


@pytest.mark.parametrize("seed", DEVELOPMENT_SEEDS)
def test_with_every_weight_one_the_weighted_stages_are_the_registered_ones_bit_for_bit(seed):
    """Multiplying by 1.0 is exact, so the weighting is the only change."""
    from swarm.maps import drive
    _, g, _ = drive.setup(seed, 50, 1e-3)
    ones = np.ones(len(g.pairs))
    assert np.array_equal(quietly(lambda: st._weighted_sheaf(g, ones)), quietly(lambda: st.rotations_sheaf(g)))
    assert np.array_equal(quietly(lambda: st._weighted_log(g, ones)), quietly(lambda: st.scales_log(g)))


def four(u01=2 + 0j, u02=-1 + 0j, u12=2 + 0j, u23=3j):
    """4 agents: a triangle 0, 1, 2 and agent 3 hanging off 2. The stages read only g.pairs and the anchor."""
    pairs = ((0, 1, u01, 0j), (0, 2, u02, 0j), (1, 2, u12, 0j), (2, 3, u23, 0j))
    maps = tuple({0: 0j, 1: 1 + 0j} for _ in range(4))
    return st.Graph(maps=maps, agents=(0, 1, 2, 3), anchor=0, pairs=pairs, tree=pairs[:2] + pairs[3:], shared=())


def test_weighted_log_scales_match_a_hand_solved_weighted_least_squares():
    """|u| says s1/s0 = 2, s2/s1 = 2, s2/s0 = 1, s3/s2 = 3: the triangle disagrees. With x = log s / log 2, weights
    (1, 3, 2, 4) and x0 = 0, the normal equations are 3 x1 - 2 x2 = -1 and -2 x1 + 5 x2 = 2, so x1 = -1/11,
    x2 = 4/11; agent 3 hangs off 2 alone, so s3 = 3 s2 whatever its weight."""
    s = quietly(lambda: st._weighted_log(four(), np.array([1.0, 3.0, 2.0, 4.0])))
    assert np.allclose(s, [1, 2 ** (-1 / 11), 2 ** (4 / 11), 3 * 2 ** (4 / 11)], rtol=1e-12, atol=0)
    unweighted = quietly(lambda: st._weighted_log(four(), np.ones(4)))  # control: x1 = 1/3, x2 = 2/3
    assert np.allclose(unweighted, [1, 2 ** (1 / 3), 2 ** (2 / 3), 3 * 2 ** (2 / 3)], rtol=1e-12, atol=0)


def test_weighted_sheaf_breaks_the_weakest_edge_of_a_frustrated_triangle():
    """The triangle's phases (0, pi, 0) can't all hold: some edge breaks, and the top eigenvector breaks the one
    with least weight. Weights (3, 1, 2, 4) make it (0, 2), so r1 = r2 = r0 = 1, and r3 = r2 u23 / |u23| = i.
    Unweighted, it breaks (0, 1) instead (control)."""
    r = quietly(lambda: st._weighted_sheaf(four(), np.array([3.0, 1.0, 2.0, 4.0])))
    assert np.allclose(r, [1, 1, 1, 1j], rtol=0, atol=1e-12)
    assert np.allclose(quietly(lambda: st._weighted_sheaf(four(), np.ones(4))), [1, -1, -1, -1j], rtol=0, atol=1e-12)


def test_weighted_sheaf_matches_its_matrix_written_out_with_each_weight_on_its_pair():
    """Phases whose loop doesn't close, so every weight moves the answer: the rotations are the top eigenvector of
    this matrix, each entry the pair's weight times exp(-i angle u), made unit and turned so agent 0's is 1."""
    g = four(np.exp(0.3j), np.exp(1.0j), np.exp(0.5j), 2 * np.exp(0.2j))
    w = np.array([1.0, 3.0, 2.0, 4.0])
    M = np.zeros((4, 4), dtype=complex)
    M[0, 1], M[0, 2], M[1, 2], M[2, 3] = np.exp(-0.3j), 3 * np.exp(-1.0j), 2 * np.exp(-0.5j), 4 * np.exp(-0.2j)
    M = M + M.conj().T
    x = np.linalg.eigh(M)[1][:, -1]
    expected = (x / np.abs(x)) / (x[0] / abs(x[0]))
    assert np.allclose(quietly(lambda: st._weighted_sheaf(g, w)), expected, rtol=0, atol=1e-12)
    for other in ([3.0, 1.0, 2.0, 4.0], [1.0, 2.0, 3.0, 4.0], [1.0, 3.0, 4.0, 2.0]):  # control: weights moved show
        assert not np.allclose(quietly(lambda: st._weighted_sheaf(g, np.array(other))), expected, rtol=0, atol=1e-6)


@pytest.mark.parametrize("stage", ["_weighted_sheaf", "_weighted_log"])
def test_the_weighted_stages_refuse_a_pair_that_is_not_a_frame_ratio_and_name_it(stage):
    """Rule 4, as the registered stages refuse it: by _ratios, with the pair named, before any arithmetic."""
    with pytest.raises(PortError, match=r"the pair \(0, 2\).*not a frame ratio"):
        quietly(lambda: getattr(st, stage)(four(u02=complex("nan")), np.ones(4)))
    assert np.all(np.isfinite(quietly(lambda: getattr(st, stage)(four(), np.ones(4)))))  # control


def test_weighted_log_refuses_scales_past_float_range_without_a_warning():
    """A consistent triangle puts s2 at 1e200, and u23 = 1e200 puts s3 at 1e400: refused, not inf with a warning."""
    with pytest.raises(PortError, match="scales_log_w's scales leave floating point range"):
        quietly(lambda: st._weighted_log(four(1e200 + 0j, 1e200 + 0j, 1 + 0j, 1e200 + 0j), np.ones(4)))
    s = quietly(lambda: st._weighted_log(four(1e200 + 0j, 1e200 + 0j, 1 + 0j, 1e100 + 0j), np.ones(4)))
    assert np.all(np.isfinite(s)) and s[3] == pytest.approx(1e300, rel=1e-9)  # control: 1e300 fits


# Build step 3: the stages, in the tables, so the port and refusal suites run them as they run every stage.

def test_the_weighted_stages_are_in_the_tables_and_weigh_each_pair_by_pair_weights():
    from swarm.maps import drive, fits
    _, g, _ = drive.setup(9400, 50, 1e-3)
    w = quietly(lambda: st.pair_weights(g))
    w = w / w.max()  # the stages scale the weights so the largest is 1 (Rio Grande's review; tests at the end)
    assert np.array_equal(quietly(lambda: fits.ROTATIONS["sheaf_w"](g)), st._weighted_sheaf(g, w))
    assert np.array_equal(quietly(lambda: fits.SCALES["log_w"](g)), st._weighted_log(g, w))
    assert not np.allclose(fits.ROTATIONS["sheaf_w"](g), fits.ROTATIONS["sheaf"](g), rtol=0, atol=1e-12)  # control
    assert not np.allclose(fits.SCALES["log_w"](g), fits.SCALES["log"](g), rtol=0, atol=1e-12)  # the weights move it


# Build step 4: a reproduction on the confirm run's spent seeds, not a claim.

CONFIRM = (Path(__file__).resolve().parents[2] / "docs" / "superpowers" / "results" / "2026-12-02-maps-weights-confirm"
           / "weights_confirm.jsonl")


@pytest.mark.parametrize("noise", [1e-3, 1e-2])
def test_the_weighted_frames_reproduce_the_confirm_run_s_c_column_and_the_registered_ones_its_a(noise):
    """C was the weighted frames' error with offsets_global_pairs; sync_w takes offsets_global, which agrees with it
    to rounding (measured on the Mac: 1.5e-14 and 2.2e-15 from C here, and C bit for bit through global_pairs). A,
    the registered sheaf and log, is the control that the world, the offsets and the error are the run's own."""
    from swarm.maps import drive, fits
    row = next(json.loads(line) for line in CONFIRM.read_text().splitlines()
               if json.loads(line)["seed"] == 9340 and json.loads(line)["agents"] == 450
               and json.loads(line)["noise"] == noise)
    world, g, evaluated = drive.setup(9340, 450, noise)
    for rotations, scales, column in (("sheaf_w", "log_w", "C"), ("sheaf", "log", "A")):
        z = quietly(lambda: fits.ROTATIONS[rotations](g) * fits.SCALES[scales](g))
        error = fits.error(world, g, z, quietly(lambda: st.offsets_global(g, z)), evaluated)
        assert error == pytest.approx(row[column], rel=1e-9, abs=0), column
    assert abs(row["C"] / row["A"] - 1) > 0.05  # control: the two columns are far apart, so neither passes for both


# Build step 5: with no noise every pair agrees, so any positive weights must give the truth.

@pytest.mark.parametrize("agents", [50, 450])
def test_with_no_noise_the_weighted_frames_and_global_offsets_give_the_truth(agents):
    """Measured on the Mac at seed 9400: 3.6e-15 at 50 agents and 6.7e-14 at 450 (sync, unweighted, 1.4e-15 and
    5.1e-15: weights that differ condition the solve a little worse). This checks that the weighting keeps the fit
    exact on data that agree, not which weights it uses: there, any weights give the same answer."""
    from swarm.maps import drive, fits
    world, g, evaluated = drive.setup(9400, agents, 0.0)
    z = quietly(lambda: fits.ROTATIONS["sheaf_w"](g) * fits.SCALES["log_w"](g))
    assert fits.error(world, g, z, quietly(lambda: st.offsets_global(g, z)), evaluated) < 1e-9
    world, g, evaluated = drive.setup(9400, agents, 1e-3)  # control: with noise the same fit is far from 1e-9
    z = quietly(lambda: fits.ROTATIONS["sheaf_w"](g) * fits.SCALES["log_w"](g))
    assert fits.error(world, g, z, quietly(lambda: st.offsets_global(g, z)), evaluated) > 1e-6


# Build step 6: sync_w, a fit added after the grid, in fits.ADDED; the registered tables don't change.

def test_sync_w_is_an_added_fit_whose_frames_are_its_own_stages_and_the_registered_tables_are_untouched():
    from swarm.maps import drive, fits
    assert "sync_w" not in fits.FITS and "sync_w" not in fits.SECONDARY
    assert fits.composes("sync_w") is True
    _, g, _ = drive.setup(9401, 450, 1e-3)  # the confirm run's size; at 50 agents this seed is refused (below)
    z, w = quietly(lambda: fits.frames(g, "sync_w"))
    assert np.array_equal(z, st.rotations_sheaf_w(g) * st.scales_log_w(g))
    assert np.array_equal(w, st.offsets_global(g, z))
    with pytest.raises(PortError, match=r"added, \['sync_w'\]"):  # a wrong name is told every table's fits
        fits.frames(g, "sync_x")


def test_where_the_weights_localize_the_sheaf_s_top_eigenvector_sync_w_refuses_and_sync_does_not():
    """Found in step 6, written down. Without noise the top eigenvector's modulus is the Perron vector of the weight
    matrix (measured: equal to 6e-16), and weights spread over four orders of magnitude pile it onto the strongest
    pairs. At seed 9401, 50 agents, its smallest entry is 3e-14, under the vanish guard's 1e-12, so the fit is
    refused; sync, every weight 1, is not. On seeds 9400-9404: refused 2 of 5 at 50 agents at each noise 1e-4, 1e-3
    and 1e-2, none at 150 or 450 (smallest entries 2e-10 and 2e-8, against 7e-5 and 6e-4 unweighted)."""
    from swarm.maps import drive, fits
    _, g, _ = drive.setup(9401, 50, 1e-3)
    with pytest.raises(PortError, match="vanishes at an agent"):
        quietly(lambda: fits.frames(g, "sync_w"))
    assert np.all(np.isfinite(quietly(lambda: fits.frames(g, "sync")[0])))  # control: the unweighted fit is fine
    w = st.pair_weights(g)
    W = np.zeros((len(g.agents),) * 2)
    for k, (a, b, *_) in enumerate(g.pairs):
        W[a, b] = W[b, a] = w[k]
    assert np.abs(np.linalg.eigh(W)[1][:, -1]).min() < 1e-12  # the Perron vector itself nearly vanishes there


# Rio Grande's review of b6b25de5: w carries position squared, so the weighted stages depended on the world's units.
# _unit_rotations' floor, 1e-9 * max(1, |lam|), is absolute below 1, and a world scaled small was refused as "its top
# eigenvalue is repeated"; near the top of float range the sums overflowed. A fit depends on its weights only up to
# one factor, so the stages divide them by the largest.

def _scaled(g, c):
    return replace(g, maps=tuple({s: c * p for s, p in m.items()} for m in g.maps))


def test_the_weighted_stages_give_the_same_frames_whatever_the_world_s_units():
    from swarm.maps import drive
    _, g, _ = drive.setup(9401, 450, 1e-3)  # refused from c = 1e-4 before the scaling (9400 from 1e-5)
    w, z, s = (quietly(lambda: f(g)) for f in (st.pair_weights, st.rotations_sheaf_w, st.scales_log_w))
    for c in (1e2, 1e-2, 1e-4, 1e-6):
        gc = _scaled(g, c)
        assert np.allclose(quietly(lambda: st.pair_weights(gc)), c * c * w, rtol=1e-12, atol=0)  # control: units moved
        assert np.allclose(quietly(lambda: st.rotations_sheaf_w(gc)), z, rtol=0, atol=1e-9), c
        assert np.allclose(quietly(lambda: st.scales_log_w(gc)), s, rtol=1e-9, atol=0), c


def near_the_top(scale=5e153):
    """40 agents holding the same 3 stations, every pair linked, no noise, frames 0.5 to 1.5 in size: the weights reach
    5e307. The sums of the weighted log overflowed (24 warnings, then a wrong reason) and the sheaf warned."""
    rng = np.random.default_rng(1)
    truth = scale * np.array([0, 1, 1j])
    frames = [(0.5 + rng.random()) * np.exp(2j * np.pi * rng.random()) for _ in range(40)]  # one per agent
    maps = [{s: complex(truth[s] / z) for s in range(3)} for z in frames]
    return quietly(lambda: st.graph(maps, 0, similarity=st.pair_similarity_closed))


def test_near_the_top_of_float_range_the_weighted_stages_agree_with_the_unweighted_ones_without_a_warning():
    g = near_the_top()
    assert len(g.pairs) == 40 * 39 // 2 and quietly(lambda: st.pair_weights(g)).max() > 1e307  # control: the top
    # with no noise every pair is exact, so any weights give the truth: the unweighted stages are the reference
    assert np.allclose(quietly(lambda: st.rotations_sheaf_w(g)), st.rotations_sheaf(g), rtol=0, atol=1e-9)
    assert np.allclose(quietly(lambda: st.scales_log_w(g)), st.scales_log(g), rtol=1e-9, atol=0)


@pytest.mark.parametrize("stage", ["rotations_sheaf_w", "scales_log_w"])
@pytest.mark.parametrize("far", [1e150, 3e4])
def test_weights_spanning_more_than_float_range_are_refused_by_pair_not_rounded_to_zero(stage, far):
    # agent 0's stations 1e-150 apart, agent 1's and 2's `far`: the pairs with agent 0 weigh about 1e-300. At 1e150,
    # (1, 2) weighs 3e299 and the ratio, 3e-600, is 0 as a float: the pair would drop out unsaid. At 3e4, (1, 2) weighs
    # 3e8 and the ratios, 4.4e-309 and 3.3e-309, are below float's normal range but not 0 (a check for > 0 lets them by)
    g = three(maps=({0: 0j, 1: 1e-150 + 0j, 2: 1e-150j}, {0: 0j, 1: far + 0j, 2: far * 1j}, {1: 0j, 2: far + 0j}))
    assert np.all(quietly(lambda: st.pair_weights(g)) > 0)  # control: each weight alone is honest
    with pytest.raises(PortError, match=r"the pair \(0, 1\)'s weight, .*more than floating point range"):
        quietly(lambda: getattr(st, stage)(g))
    assert np.all(np.isfinite(quietly(lambda: getattr(st, stage)(three()))))  # control: the same graph, no fault


@pytest.mark.parametrize("stage", ["rotations_sheaf", "scales_log"])
def test_a_graph_of_one_agent_and_no_pairs_gets_what_the_unweighted_stage_gives(stage):
    g = st.Graph(maps=({0: 0j, 1: 1 + 0j},), agents=(0,), anchor=0, pairs=(), tree=(), shared=())
    assert np.array_equal(quietly(lambda: getattr(st, stage + "_w")(g)), getattr(st, stage)(g))  # [1], no max of none
