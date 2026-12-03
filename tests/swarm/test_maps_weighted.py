"""The weighted sync fit (spec docs/superpowers/specs/2026-12-03-maps-weighted-fit.md, draft 2), build step 1:
pair_weights. For a pair (i, j) with shared stations C, S_k = sum over C of |p - mean p|^2 in agent k's own frame, and
w = 1 / (1/S_i + 1/S_j): the inverse of the variance of the pair's rotation angle and log |u| when every frame has
noise of one size (weights-dev README; confirmed 40 of 40, weights-confirm README).
"""
from __future__ import annotations

import warnings
from dataclasses import replace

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
    "nan": (lambda: with_agent_2({1: complex("nan"), 2: 3 + 0j}), r"the pair \(0, 2\).*not finite"),
    "inf": (lambda: with_agent_2({1: 0j, 2: complex(float("inf"), 0)}), r"the pair \(0, 2\).*not finite"),
    "overflows": (lambda: with_agent_2({1: 0j, 2: 1e200 + 0j}), r"the pair \(0, 2\).*not finite"),  # 1e400
    "no entry": (lambda: three(shared=((1, 2, (1, 2)), (0, 1, (0, 1, 2)))), r"the pair \(0, 2\).*no entry"),
    "one station": (lambda: three(shared=((1, 2, (1, 2)), (0, 2, (1,)), (0, 1, (0, 1, 2)))),
                    r"the pair \(0, 2\).*fewer than 2"),
    "not held": (lambda: three(shared=((1, 2, (1, 2)), (0, 2, (1, 2, 9)), (0, 1, (0, 1, 2)))),
                 r"the pair \(0, 2\).*does not hold station 9"),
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
