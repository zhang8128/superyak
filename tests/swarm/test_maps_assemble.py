"""Arm D: the kept pairs' shared stations and fits from the maps' layout, at once (spec
docs/superpowers/specs/2026-12-07-maps-assemble.md, decision 3). D is B's arithmetic over the layout's gather, so its
fits and hand-backs are `_fitted_at_once`'s bit for bit, its shared stations `_shared`'s, and graph_capped with fitting
"layout" builds the Graph fitting "at_once" builds. Bits are compared by repr, which tells -0.0 from 0.0 and keeps every
digit. These tests use world seeds 9844 and 9845, found nowhere in tests/, swarm/ or docs/superpowers/ when they were
written."""
from __future__ import annotations

import random

import pytest

from swarm.maps import fits
from swarm.maps import layout
from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.maps import world
from swarm.ports import PortError

K, M = 20, 4
NO_FRAME = "a pair's shared stations fix no frame between them"  # the closed form's refusal, word for word
ROWS = "code must increase along each agent's row"  # D's refusal, in layout.checked's words


def shifted(maps, by):
    return [{s: p + by for s, p in m.items()} for m in maps]


def kept(maps, seed):
    """graph_capped's placed kept pairs, in its order, as (a, b) in the world's numbering."""
    g = pa.graph_capped(maps, fits.anchor(maps), K, M, seed, st.pair_similarity_closed, "V", "at_once")
    return [(g.agents[i], g.agents[j]) for i, j, _, _ in g.pairs]


def b_answer(maps, order, chunk):
    stations = [pa._shared(maps, a, b) for a, b in order]
    fitted, fell_back = pa._fitted_at_once(maps, order, stations, chunk)
    return fitted, stations, fell_back


def d_answer(maps, order, chunk):
    return layout.fitted(layout.build(maps), maps, order, chunk)


def same_bits(got, want):
    return repr(got) == repr(want)


def chain(pairs_of_positions, names=None):
    """maps and pairs for several pairs, each between its own two agents, sharing all their stations (named 0 to n - 1,
    or by `names`)."""
    maps, order = [], []
    for near, far in pairs_of_positions:
        held = names[:len(far)] if names is not None else range(len(far))
        order.append((len(maps), len(maps) + 1))
        maps += [dict(zip(held, near)), dict(zip(held, far))]
    return maps, order


def honest(seed, count, low=2, high=12):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        n = rng.randint(low, high)
        far = [complex(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(n)]
        u, v = complex(rng.uniform(0.5, 2), rng.uniform(-1, 1)), complex(rng.uniform(-9, 9), rng.uniform(-9, 9))
        out.append(([u * x + v + complex(rng.gauss(0, 1e-3), rng.gauss(0, 1e-3)) for x in far], far))
    return out


def nearly_orthogonal():
    """A pair the closed form fits but B's NUM_SHARE margin hands to it: near deviations nearly orthogonal to far's
    (the pair fit tests' builder, at a third of the margin)."""
    eps = pa.NUM_SHARE / 3 * (2 * (2 / 3)) ** 0.5 / 2
    far = [0j, 1 + 0j, 2 + 0j]
    return [a + eps * b for a, b in zip([0j, 1 + 0j, 0j], far)], far


@pytest.mark.parametrize("chunk", [1, 2, 3, pa.CHUNK])
@pytest.mark.parametrize("by", [0.0, 1e6, 1e9])
def test_d_is_b_bit_for_bit_with_its_hand_backs_and_its_shared_stations(by, chunk):
    maps = world.nested(9844, 300, 1e-3).maps
    order = kept(maps, 9844)
    moved = shifted(maps, by) if by else maps
    want = b_answer(moved, order, chunk)
    got = d_answer(moved, order, chunk)
    assert same_bits(got, want)


def test_far_from_the_origin_b_hands_chunks_back_so_the_test_above_reaches_the_fallback():
    """The control for the 1e9 case above: without a chunk handed back there, that case could pass on nothing."""
    maps = world.nested(9844, 300, 1e-3).maps
    _, _, fell_back = b_answer(shifted(maps, 1e9), kept(maps, 9844), 3)
    assert fell_back > 0


def test_pairs_sharing_two_and_fifty_stations_and_a_chunk_handed_back_are_b_s_bits():
    pairs = honest(9845, 8) + honest(9844, 1, 50, 50) + honest(9845, 1, 2, 2)
    pairs[4] = nearly_orthogonal()
    maps, order = chain(pairs)
    want, got = b_answer(maps, order, 3), d_answer(maps, order, 3)
    assert want[2] == 1  # the control: one chunk handed back, the one holding the nearly orthogonal pair
    assert {len(s) for s in want[1]} >= {2, 50}
    assert same_bits(got, want)


def names_of(kind, n):
    """n station names of one kind, each a fresh object where Python allows it, in increasing order."""
    big = 10 ** 20
    if kind == "ints":
        return [big + i for i in range(n)]
    if kind == "strings":
        return ["".join(("s", str(i).zfill(4))) for i in range(n)]
    if kind == "tuples":
        return [(i // 3, i % 3) for i in range(n)]
    return [False, 1, 2.5] + [i + 0.5 for i in range(3, 7)] + [big + i for i in range(7, n)]  # bools, ints, floats


@pytest.mark.parametrize("kind", ["ints", "strings", "tuples", "bools, ints and floats"])
def test_station_names_of_every_kind_come_back_as_the_very_names(kind):
    names = names_of(kind, 12)
    assert sorted(names) == names  # the builder's order is the stations' order
    maps, order = chain(honest(9845, 6), names)
    want, got = b_answer(maps, order, 4), d_answer(maps, order, 4)
    assert same_bits(got, want)
    for mine, theirs in zip(got[1], want[1]):
        assert len(mine) == len(theirs) and all(x is y for x, y in zip(mine, theirs))


def test_a_station_named_1_by_one_agent_and_1_0_by_another_is_one_station():
    """Python counts 1 and 1.0 as one key, so they are one station; which of the two objects a pair's tuple holds is
    whichever `_shared`'s set intersection keeps, so D promises equal tuples here, not the same objects."""
    near, far = honest(9844, 1, 4, 4)[0]
    maps = [{1: near[0], 2: near[1], 3: near[2], 4: near[3]}, {1.0: far[0], 2: far[1], 3: far[2], 4: far[3]}]
    want, got = b_answer(maps, [(0, 1)], 4), d_answer(maps, [(0, 1)], 4)
    assert got[0] == want[0] and got[1] == want[1] == [(1, 2, 3, 4)] and got[2] == want[2] == 0


def test_the_search_past_the_end_of_b_s_keys_finds_nothing_that_is_not_shared():
    """A chunk of two pairs. In the second, the near agent holds station 9, the largest of all, and the far agent
    doesn't, so that entry's search lands past the end of the far side's keys (the reviewer's nit 4)."""
    rng = random.Random(9844)
    base = {s: complex(rng.uniform(-9, 9), rng.uniform(-9, 9)) for s in (0, 1, 2, 3, 9)}

    def agent(stations, u, v):
        return {s: u * base[s] + v for s in stations}

    maps = [agent((0, 1, 2, 3), 1, 0), agent((0, 1, 2), 1.1 + 0.2j, 3), agent((0, 1, 2, 9), 0.9, 1j),
            agent((0, 1, 2), 1.2, -2)]
    order = [(0, 1), (2, 3)]
    lay = layout.build(maps)
    assert lay.stations[-1] == 9 and 9 not in maps[3] and 9 not in maps[1]  # the control: past every far key
    got = layout.fitted(lay, maps, order, 2)
    assert got[1] == [(0, 1, 2), (0, 1, 2)]
    assert same_bits(got, b_answer(maps, order, 2))


def test_no_pairs_fit_to_nothing():
    maps = world.nested(9844, 150, 1e-3).maps
    assert layout.fitted(layout.build(maps), maps, [], 3) == ([], [], 0)


@pytest.mark.parametrize("n", [0, 1])
def test_a_pair_sharing_fewer_than_two_stations_is_refused_with_the_closed_form_s_message(n):
    """graph_capped never sends one; called directly, D refuses it as the closed form does. Each agent also holds a
    station the other doesn't, so the search has rows to look through."""
    near, far = [1 + 1j, 2 - 1j][:n], [3 + 0j, 1j][:n]
    maps = [dict(enumerate(near)) | {10: 5 + 5j}, dict(enumerate(far)) | {11: 7j}]
    with pytest.raises(PortError, match=NO_FRAME):
        st.pair_similarity_closed(maps[0], maps[1])
    with pytest.raises(PortError, match=NO_FRAME):
        layout.fitted(layout.build(maps), maps, [(0, 1)], 4)


def test_a_refusal_is_the_closed_form_s_for_the_first_pair_in_order(monkeypatch):
    """In chunks of 3, pair 1's far positions all sit at 0, so its spread is exactly 0, and pair 7's u is exactly 0.
    The closed form refuses both with the same message, so a spy on it says which one was refused: pair 1, after
    fitting pair 0, with nothing after. B refuses so first (the control), then D."""
    pairs = honest(9845, 9)
    pairs[1] = (pairs[1][0], [0j] * len(pairs[1][1]))
    pairs[7] = ([0j, 1 + 0j, 0j], [0j, 1 + 0j, 2 + 0j])
    maps, order = chain(pairs)
    lay = layout.build(maps)
    seen = []
    closed = st.pair_similarity_closed

    def spy(near, far):
        seen.append((near, far))
        return closed(near, far)

    monkeypatch.setattr(st, "pair_similarity_closed", spy)
    for refuse in (lambda: b_answer(maps, order, 3), lambda: layout.fitted(lay, maps, order, 3)):
        seen.clear()
        with pytest.raises(PortError, match=NO_FRAME):
            refuse()
        assert seen[-1] == (maps[2], maps[3]) and len(seen) == 2


@pytest.mark.parametrize("how", ["reversed", "a code repeated"])
@pytest.mark.parametrize("side", ["near", "far"])
def test_a_layout_whose_rows_do_not_increase_is_refused_by_name(side, how):
    """A row out of order gives a wrong answer without an error: on the far side the search misses stations, and on
    the near side the shared stations and the sums come out of order; a code repeated counts a station twice. D
    checks that both sides' keys strictly increase before it searches (the spec names the far side's; the near side's
    is the same check on an array D holds). The repeated code is for mutants m15 and m16, which "reversed" left alive
    (docs/superpowers/results/2026-12-07-maps-assemble/mutants)."""
    maps, order = chain(honest(9844, 4))
    lay = layout.build(maps)
    a, b = order[2]
    x = a if side == "near" else b
    lo, hi = int(lay.ptr[x]), int(lay.ptr[x + 1])
    if how == "reversed":
        lay.code[lo:hi] = lay.code[lo:hi][::-1].copy()
        lay.pos[lo:hi] = lay.pos[lo:hi][::-1].copy()
    else:
        lay.code[lo + 1] = lay.code[lo]
    with pytest.raises(PortError, match=ROWS):
        layout.fitted(lay, maps, order, 3)


def test_fitting_layout_never_gathers_by_b_s_dicts(monkeypatch):
    """The control that "layout" isn't "at_once" by another name: with B's gather broken, "layout" still builds."""
    maps = world.nested(9845, 150, 1e-3).maps
    anchor = fits.anchor(maps)
    want = pa.graph_capped(maps, anchor, K, M, 9845, st.pair_similarity_closed, "N", "at_once")

    def broken(*_):
        raise AssertionError("B's gather ran")

    monkeypatch.setattr(pa, "_chunk_at_once", broken)
    assert pa.graph_capped(maps, anchor, K, M, 9845, st.pair_similarity_closed, "N", "layout") == want


@pytest.mark.parametrize("weighing", ["V", "N"])
def test_fitting_layout_builds_the_layout_once_a_call(monkeypatch, weighing):
    """With weighing N, D fits from N's layout; with V, which builds none, from one built for the fit (decision 1)."""
    maps = world.nested(9845, 150, 1e-3).maps
    calls, real = [], layout.build
    monkeypatch.setattr(layout, "build", lambda m: calls.append(1) or real(m))
    pa.graph_capped(maps, fits.anchor(maps), K, M, 9845, st.pair_similarity_closed, weighing, "layout")
    assert len(calls) == 1


@pytest.mark.parametrize("weighing", ["V", "N"])
def test_graph_capped_with_fitting_layout_builds_the_graph_at_once_builds(weighing):
    maps = world.nested(9845, 300, 1e-3).maps
    anchor = fits.anchor(maps)
    want = pa.graph_capped(maps, anchor, K, M, 9845, st.pair_similarity_closed, weighing, "at_once")
    got = pa.graph_capped(maps, anchor, K, M, 9845, st.pair_similarity_closed, weighing, "layout")
    assert got == want and same_bits(got, want)
    assert len(got.pairs) > 1000  # the control: a Graph with pairs enough to differ in


def test_fitting_layout_with_any_similarity_but_the_closed_form_is_refused():
    maps = world.nested(9844, 150, 1e-3).maps
    with pytest.raises(PortError, match="similarity must be st.pair_similarity_closed"):
        pa.graph_capped(maps, fits.anchor(maps), K, M, 9844, st.pair_similarity, "V", "layout")


def test_layout_is_a_fitting_and_each_stays_the_default():
    assert "layout" in pa.FITTINGS
    maps = world.nested(9844, 150, 1e-3).maps
    anchor = fits.anchor(maps)
    assert pa.graph_capped(maps, anchor, K, M, 9844, st.pair_similarity_closed, "V") == pa.graph_capped(
        maps, anchor, K, M, 9844, st.pair_similarity_closed, "V", "each")
