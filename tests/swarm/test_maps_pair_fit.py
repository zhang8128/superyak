"""The capped graph's pair fits (spec docs/superpowers/specs/2026-12-03-maps-pair-fit.md, build step 1): graph_capped's
`fitting` is "each" (`similarity` called once per kept pair, as it stands) or "at_once" (the closed form's formula for
every kept pair at once, in chunks, falling a chunk back to the closed form one pair at a time where its margins say
the two could disagree). An at-once Graph meets decision 6 against L's and C's; its refusals are C's, for the first
pair in C's order (decision 4). These tests use world seeds 9830 and 9831 only: never the grid's 6000 to 6019, a
registered run's, the weighing tests' 9820 to 9822 or this spec's development run's 9821 and 9822."""
from __future__ import annotations

import random

import numpy as np
import pytest

from swarm.maps import fits
from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.maps import world
from swarm.ports import PortError

K, M = 20, 4
NO_FRAME = "a pair's shared stations fix no frame between them"  # C's refusal, word for word


def close(a, b, rel=1e-12):  # the closed form's own tests' rule (tests/swarm/test_maps_fast_pairs.py), decision 6
    return abs(a - b) <= rel * max(1.0, abs(b))


def shifted(maps, by):
    return [{s: p + by for s, p in m.items()} for m in maps]


def meets_decision_6(g, ref):
    """g has ref's agents, anchor and shared exactly, the same (a, b) in its pairs and tree in the same order, and
    every u and v within `close` of ref's."""
    if (g.agents, g.anchor, g.shared, g.maps) != (ref.agents, ref.anchor, ref.shared, ref.maps):
        return False
    for mine, theirs in ((g.pairs, ref.pairs), (g.tree, ref.tree)):
        if [(a, b) for a, b, _, _ in mine] != [(a, b) for a, b, _, _ in theirs]:
            return False
        if not all(close(u, ru) and close(v, rv) for (_, _, u, v), (_, _, ru, rv) in zip(mine, theirs)):
            return False
    return True


@pytest.fixture(scope="module", params=[(9830, 150), (9831, 450)], ids=["150", "450"])
def a_world(request):
    seed, agents = request.param
    return seed, world.nested(seed, agents, 1e-3).maps


# --- graph_capped's `fitting` -------------------------------------------------------------------------------------

def test_at_the_origin_the_pairs_fitted_at_once_meet_decision_6_against_l_and_c(a_world):
    seed, maps = a_world
    anchor = fits.anchor(maps)
    plain = pa.graph_capped(maps, anchor, K, M, seed, weighing="V")
    closed = pa.graph_capped(maps, anchor, K, M, seed, st.pair_similarity_closed, "V")
    at_once = pa.graph_capped(maps, anchor, K, M, seed, st.pair_similarity_closed, "V", "at_once")
    assert meets_decision_6(at_once, plain)
    assert meets_decision_6(at_once, closed)
    assert at_once.tree == closed.tree  # the tree is C's, one edge at a time, in both


@pytest.mark.parametrize("by", [1e2 * (1 - 1j), 1e3 * (1 + 1j), 1e6 * (1 + 1j), 1e9 * (1 - 1j)],
                         ids=["1e2", "1e3", "1e6", "1e9"])
def test_far_from_the_origin_the_pairs_fitted_at_once_meet_decision_6_against_c(a_world, by):
    """Not against L: far from the origin L's uncentered least squares is the arm that's off. Measured in build step
    1 against the exact fit in rationals: at 1e6 every kept pair's L fit is off by more than 1e-12 (worst 1.00 by
    close's scale) and C's worst is 5.1e-14; at 1e9 L's worst is 2.00 and C's 6.7e-10 (spec, decision 6 amended)."""
    seed, maps = a_world
    maps = shifted(maps, by)
    anchor = fits.anchor(maps)
    closed = pa.graph_capped(maps, anchor, K, M, seed, st.pair_similarity_closed, "V")
    at_once = pa.graph_capped(maps, anchor, K, M, seed, st.pair_similarity_closed, "V", "at_once")
    assert meets_decision_6(at_once, closed)


def test_at_a_shift_of_1e2_b_still_decides_every_chunk_alone(a_world):
    """So the shifted test above runs B's own arithmetic away from the origin, not only C's by fallback. FIT_SHARE
    sends a chunk to C as the shift grows, as decision 4 means it to: at 1e3 the 150-agent world's closest pair (2
    stations, spread share 3.9e-14) does, and from 1e5 on every chunk of the 450-agent world does."""
    seed, maps = a_world
    maps = shifted(maps, 1e2 * (1 - 1j))
    g = pa.graph_capped(maps, fits.anchor(maps), K, M, seed, st.pair_similarity_closed, "V")
    placed = [(g.agents[a], g.agents[b]) for a, b, _, _ in g.pairs]
    _, fell_back = pa._fitted_at_once(maps, placed, [pa._shared(maps, a, b) for a, b in placed], 1000)
    assert len(placed) > 1000 and fell_back == 0


def test_fitting_each_is_the_default_and_today_s_build(a_world):
    seed, maps = a_world
    anchor = fits.anchor(maps)
    for similarity in (st.pair_similarity, st.pair_similarity_closed):
        today = pa.graph_capped(maps, anchor, K, M, seed, similarity, "V")
        assert pa.graph_capped(maps, anchor, K, M, seed, similarity, "V", "each") == today
        assert pa.graph_capped(maps, anchor, K, M, seed, similarity, "V", fitting="each") == today


def test_at_once_calls_the_closed_form_for_the_tree_alone(monkeypatch):
    """The kept pairs are fitted at once, not one by one: the closed form runs once per tree edge and no more."""
    seed, maps = 9830, world.nested(9830, 150, 1e-3).maps
    anchor = fits.anchor(maps)
    calls = []
    closed = st.pair_similarity_closed

    def counted(near, far):
        calls.append(1)
        return closed(near, far)

    monkeypatch.setattr(st, "pair_similarity_closed", counted)
    g = pa.graph_capped(maps, anchor, K, M, seed, st.pair_similarity_closed, "V", "at_once")
    assert len(g.pairs) > len(g.tree) > 0
    assert len(calls) == len(g.tree)


@pytest.mark.parametrize("fitting", ["", "Each", "EACH", "at once", "at-once", " each", "each ", "\ud800", None, 0, 1,
                                     True, b"each", ["each"], ("at_once",)])
def test_a_fitting_that_is_not_each_or_at_once_is_refused(fitting):
    maps = world.nested(9830, 150, 1e-3).maps
    with pytest.raises(PortError, match="fitting"):
        pa.graph_capped(maps, fits.anchor(maps), K, M, 9830, st.pair_similarity_closed, "V", fitting)


class EqualToEverything:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_a_fitting_that_claims_to_equal_each_is_refused():
    """Not a string, so refused, though it says it equals "each" and so is "in" FITTINGS (mutant m01)."""
    maps = world.nested(9830, 150, 1e-3).maps
    with pytest.raises(PortError, match="fitting"):
        pa.graph_capped(maps, fits.anchor(maps), K, M, 9830, st.pair_similarity_closed, "V", EqualToEverything())


@pytest.mark.parametrize("similarity", [st.pair_similarity, lambda near, far: (1 + 0j, 0j)], ids=["lstsq", "stub"])
def test_at_once_with_any_similarity_but_the_closed_form_is_refused(similarity):
    maps = world.nested(9830, 150, 1e-3).maps
    with pytest.raises(PortError, match="at_once.*pair_similarity_closed"):
        pa.graph_capped(maps, fits.anchor(maps), K, M, 9830, similarity, "V", "at_once")


# --- the at-once fit itself: pa._fitted_at_once(maps, pairs, stations, chunk) -> (fits, chunks fallen back) ---------

def one_pair(near, far):
    """maps, pairs and stations for one pair, near agent 0 and far agent 1, sharing stations 0 to n - 1."""
    return [dict(enumerate(near)), dict(enumerate(far))], [(0, 1)], [tuple(range(len(far)))]


def c_fit(near, far):
    return st.pair_similarity_closed(dict(enumerate(near)), dict(enumerate(far)))


def test_no_pairs_fit_to_nothing():
    assert pa._fitted_at_once([{}, {}], [], [], 3) == ([], 0)


@pytest.mark.parametrize("n", [0, 1])
def test_a_pair_sharing_fewer_than_two_stations_is_refused_with_c_s_message(n):
    """graph_capped never sends one, but _fitted_at_once refuses it as C does, not by a TypeError (mutant m08)."""
    near, far = [1 + 1j, 2 - 1j][:n], [3 + 0j, 1j][:n]
    with pytest.raises(PortError, match=NO_FRAME):
        c_fit(near, far)
    with pytest.raises(PortError, match=NO_FRAME):
        pa._fitted_at_once(*one_pair(near, far), 4)


def test_a_pair_sharing_exactly_two_stations_is_fitted_as_c_fits_it():
    near, far = [1 + 2j, 3 - 1j], [0.5 + 0j, -2 + 1j]
    got, fell_back = pa._fitted_at_once(*one_pair(near, far), 4)
    (u, v), = got
    cu, cv = c_fit(near, far)
    assert fell_back == 0 and close(u, cu) and close(v, cv)
    assert type(u) is complex and type(v) is complex


def test_a_pair_whose_u_is_exactly_0_is_refused_with_c_s_message():
    near, far = [0j, 1 + 0j, 0j], [0j, 1 + 0j, 2 + 0j]  # sum conj(f - mean f)(n - mean n) is exactly 0
    with pytest.raises(PortError, match=NO_FRAME):
        c_fit(near, far)
    with pytest.raises(PortError, match=NO_FRAME):
        pa._fitted_at_once(*one_pair(near, far), 4)


def test_a_pair_whose_v_is_exactly_0_is_fitted_as_c_fits_it():
    """C refuses no v of 0 (only a u of 0, or a u or v that isn't finite), so neither may B."""
    near, far = [x * (1 - 2j) for x in LINE], LINE
    assert c_fit(near, far) == (1 - 2j, 0j)
    got, _ = pa._fitted_at_once(*one_pair(near, far), 4)
    assert got == [(1 - 2j, 0j)]


def raw_at_once(near, far):
    """Decision 3's arithmetic for one pair with no margins: what draft 1 would have kept."""
    f, n = np.array(far, dtype=complex), np.array(near, dtype=complex)
    starts, sizes = np.array([0]), np.array([len(f)])
    with np.errstate(all="ignore"):
        fm, nm = np.add.reduceat(f, starts) / sizes, np.add.reduceat(n, starts) / sizes
        df, dn = f - np.repeat(fm, sizes), n - np.repeat(nm, sizes)
        u = np.add.reduceat(df.conjugate() * dn, starts) / np.add.reduceat(np.abs(df) ** 2, starts)
    return complex(u[0])


def the_reviewers_case(seed=7):
    """The fresh reviewer's case, found by a seeded search: every far position the same, so C's sum gives sxx of
    exactly 0 and C refuses, while the raw at-once arithmetic gives a finite u that isn't 0."""
    rng = random.Random(seed)
    for _ in range(2000):
        n = rng.randint(2, 40)
        p = complex(rng.uniform(-1e3, 1e3), rng.uniform(-1e3, 1e3))
        far = [p] * n
        near = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
        try:
            c_fit(near, far)
        except PortError:
            u = raw_at_once(near, far)
            if np.isfinite(u) and u != 0:
                return near, far
    return None


def test_the_search_finds_the_reviewers_case():  # the control: without it the next test could pass on nothing
    assert the_reviewers_case() is not None


def test_the_reviewers_case_is_refused_with_c_s_message():
    near, far = the_reviewers_case()
    with pytest.raises(PortError, match=NO_FRAME):
        pa._fitted_at_once(*one_pair(near, far), 4)


LINE = [0j, 1 + 0j, 2 + 0j, 3 + 0j]  # deviations -1.5, -0.5, 0.5, 1.5: a spread of 5


def far_share(share):
    """Far positions around 1e3 whose spread is `share` of their sum of |p|^2; near ones well spread."""
    c = 1e3 + 0j
    d = (share * 4 * abs(c) ** 2 / 5) ** 0.5  # spread 5 d^2 over sum |p|^2, about 4 |c|^2
    return [2j, 1 + 0j, 3 + 1j, 0.5 - 1j], [c + d * x for x in LINE]


def near_share(share):
    far, near = far_share(share)
    return near, [x * (1 + 1j) for x in LINE]


def far_size(scale):  # near is offset so v is 3 + 4j, inside the band: only the far spread is near a margin
    return [x * (1 - 2j) + (3 + 4j) for x in LINE], [x * scale for x in LINE]


def near_size(scale):  # the offset scales with near, so v is (3 + 4j) scale and near's share stays about 0.05
    return [(x + (3 + 4j)) * scale for x in LINE], [x * (1 - 2j) for x in LINE]


def orthogonal(corr):
    """Far deviations -1, 0, 1 and near ones nearly orthogonal to them: |num| / sqrt(sxx snn) is about `corr`."""
    eps = corr * (2 * (2 / 3)) ** 0.5 / 2
    return [0j, 1 + 0j, 0j], [0j, 1 + 0j, 2 + 0j], eps


def nearly_orthogonal(corr):
    near, far, eps = orthogonal(corr)
    return [a + eps * b for a, b in zip(near, far)], far


def measured(near, far):
    """Decision 4's quantities for one pair, as B computes them."""
    f, n = np.array(far, dtype=complex), np.array(near, dtype=complex)
    df, dn = f - f.mean(), n - n.mean()
    sxx, snn = float(np.sum(np.abs(df) ** 2)), float(np.sum(np.abs(dn) ** 2))
    num = complex(np.sum(df.conjugate() * dn))
    return {"far_share": sxx / float(np.sum(np.abs(f) ** 2)), "near_share": snn / float(np.sum(np.abs(n) ** 2)),
            "sxx": sxx, "snn": snn, "corr": abs(num) / (sxx * snn) ** 0.5}


# (name, build the pair from a value, the quantity decision 4 tests, a value just inside, one just outside)
MARGINS = [
    ("far spread share", far_share, "far_share", 3 * pa.FIT_SHARE, pa.FIT_SHARE / 3),
    ("near spread share", near_share, "near_share", 3 * pa.FIT_SHARE, pa.FIT_SHARE / 3),
    ("far spread too small", far_size, "sxx", 1e-149, 1e-151),
    ("far spread too large", far_size, "sxx", 1e149, 1e151),
    ("near spread too small", near_size, "snn", 1e-149, 1e-151),
    ("near spread too large", near_size, "snn", 1e149, 1e151),
    ("nearly orthogonal", nearly_orthogonal, "corr", 3 * pa.NUM_SHARE, pa.NUM_SHARE / 3),
]


@pytest.mark.parametrize("name, build, quantity, inside, outside", MARGINS, ids=[m[0] for m in MARGINS])
def test_each_margin_decides_alone_just_inside_and_falls_back_just_outside(name, build, quantity, inside, outside):
    for value, falls_back in ((inside, 0), (outside, 1)):
        near, far = build(value)
        q = measured(near, far)[quantity]  # the construction lands where it means to, on the right side
        if quantity in ("sxx", "snn"):
            assert (pa.SPREAD_LOW <= q <= pa.SPREAD_HIGH) == (falls_back == 0), (name, value, q)
        else:
            limit = pa.FIT_SHARE if quantity.endswith("share") else pa.NUM_SHARE
            assert (q > limit) == (falls_back == 0), (name, value, q)
        got, fell_back = pa._fitted_at_once(*one_pair(near, far), 4)
        (u, v), = got
        cu, cv = c_fit(near, far)
        assert fell_back == falls_back, (name, value)
        assert close(u, cu) and close(v, cv), (name, value)
        if falls_back:
            assert (u, v) == (cu, cv)  # a chunk fallen back is C's work exactly


def chain(pairs_of_positions):
    """maps, pairs and stations for several pairs, each between its own two agents."""
    maps, pairs, stations = [], [], []
    for near, far in pairs_of_positions:
        pairs.append((len(maps), len(maps) + 1))
        maps += [dict(enumerate(near)), dict(enumerate(far))]
        stations.append(tuple(range(len(far))))
    return maps, pairs, stations


def honest(seed, count):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        n = rng.randint(2, 12)
        far = [complex(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(n)]
        u, v = complex(rng.uniform(0.5, 2), rng.uniform(-1, 1)), complex(rng.uniform(-9, 9), rng.uniform(-9, 9))
        out.append(([u * x + v + complex(rng.gauss(0, 1e-3), rng.gauss(0, 1e-3)) for x in far], far))
    return out


@pytest.mark.parametrize("build, outside", [(far_share, 1e-12 / 3), (near_share, 1e-12 / 3),
                                            (nearly_orthogonal, 1e-10 / 3)], ids=["far share", "near share", "num"])
def test_decision_4_s_own_numbers_send_a_pair_to_c(build, outside):
    """The margin tests above build their pairs from pa.FIT_SHARE and pa.NUM_SHARE, so they move with them; these use
    decision 4's numbers, 1e-12 and 1e-10, so a margin lowered toward the rounding bound is caught (mutant m21)."""
    near, far = build(outside)
    _, fell_back = pa._fitted_at_once(*one_pair(near, far), 4)
    assert fell_back == 1


def test_a_chunk_fallen_back_among_others_leaves_every_fit_in_its_place():
    """Chunks of 3, the middle one sent to C by a margin (a nearly orthogonal pair C fits): every pair's fit is still
    its own, in order (mutant m04, a fallback that fitted one pair too many, shifted all the rest)."""
    pairs = honest(9830, 9)
    pairs[4] = nearly_orthogonal(pa.NUM_SHARE / 3)
    got, fell_back = pa._fitted_at_once(*chain(pairs), 3)
    assert fell_back == 1 and len(got) == 9
    assert all(close(u, cu) and close(v, cv) for (u, v), (cu, cv) in zip(got, (c_fit(n, f) for n, f in pairs)))
    assert got[3:6] == [c_fit(n, f) for n, f in pairs[3:6]]  # the fallen-back chunk is C's exactly


@pytest.mark.parametrize("chunk", [1, 2, 3, 7, 25, 1000])
def test_the_fits_are_the_same_bits_whatever_the_chunk(chunk):
    pairs = honest(9830, 25)
    whole, _ = pa._fitted_at_once(*chain(pairs), 1000)
    got, fell_back = pa._fitted_at_once(*chain(pairs), chunk)
    assert got == whole and fell_back == 0
    assert all(close(u, cu) and close(v, cv) for (u, v), (cu, cv) in zip(got, (c_fit(n, f) for n, f in pairs)))


def test_the_first_refusal_in_order_is_c_s_even_when_a_margin_caught_it_and_a_later_chunk_refuses_too(monkeypatch):
    """The fresh reviewer's required change 2: in chunks of 3, pair 1 is the reviewer's case (only a margin catches
    it) and pair 7 has u of exactly 0. C refuses both with the same message, so a spy on C says which one B refused."""
    pairs = honest(9831, 9)
    pairs[1] = the_reviewers_case()
    pairs[7] = ([0j, 1 + 0j, 0j], [0j, 1 + 0j, 2 + 0j])
    seen = []
    closed = st.pair_similarity_closed

    def spy(near, far):
        seen.append((near, far))
        return closed(near, far)

    monkeypatch.setattr(st, "pair_similarity_closed", spy)
    maps, order, stations = chain(pairs)
    with pytest.raises(PortError, match=NO_FRAME):
        pa._fitted_at_once(maps, order, stations, 3)
    assert seen[-1] == (maps[2], maps[3])  # pair 1's near and far
    assert len(seen) == 2  # the first chunk, pairs 0 and 1, fitted by C one at a time; nothing after
