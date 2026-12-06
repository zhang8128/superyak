"""The maps laid out once, and arm N weighing from the layout (spec docs/superpowers/specs/2026-12-06-maps-layout.md).
The layout holds each agent's stations, sorted and numbered, with their positions, as compressed rows (decision 1).
N gives V's (w, b) and V's hand-backs bit for bit (decisions 2 and 4), and graph_capped with N builds P's Graph
(decision 3). The layout and the draw are checked by name before any arm reads them (decision 4). These tests use
world seeds 9840 to 9842 only: never the grid's 6000 to 6019 or a registered run's."""
from __future__ import annotations

import numpy as np
import pytest

from swarm.maps import fits
from swarm.maps import layout as lo
from swarm.maps import partners as pa
from swarm.maps import world
from swarm.ports import PortError

K, M = 20, 4
SHIFTS = [0, 1e6 * (1 + 1j), 1e9 * (1 - 1j)]


def shifted(maps, by):
    return [{s: p + by for s, p in m.items()} for m in maps]


def by_v(maps, a, drawn):
    """V's answer for agent a and its draw, as pa._weighed hands it the candidates sharing 2 or more stations."""
    weighed = [(b, s) for b in drawn if len(s := pa._shared(maps, a, b)) >= 2]
    return pa._weighed_at_once(maps, a, weighed)


def bits(answer):
    """An answer with every w as its exact bits, so 0.1 + 0.2 and 0.3 differ, and the types checked."""
    if answer is None:
        return None
    assert all(type(w) is float and type(b) is int for w, b in answer)
    return [(w.hex(), b) for w, b in answer]


@pytest.fixture(scope="module", params=[(9840, 150), (9841, 450)], ids=["150", "450"])
def a_world(request):
    seed, agents = request.param
    return seed, world.nested(seed, agents, 1e-3).maps


def test_the_layout_holds_each_agent_s_stations_sorted_with_their_positions(a_world):
    _, maps = a_world
    lay = lo.build(maps)
    assert lay.stations == tuple(sorted(set().union(*maps)))
    assert (lay.ptr.dtype, lay.code.dtype, lay.pos.dtype) == (np.int64, np.int64, np.complex128)
    assert len(lay.ptr) == len(maps) + 1 and lay.ptr[0] == 0 and lay.ptr[-1] == len(lay.code) == len(lay.pos)
    for a, held in enumerate(maps):
        row = slice(lay.ptr[a], lay.ptr[a + 1])
        assert tuple(lay.stations[c] for c in lay.code[row]) == tuple(sorted(held))
        assert lay.pos[row].tolist() == [held[s] for s in sorted(held)]


@pytest.mark.parametrize("by", SHIFTS, ids=["at-origin", "1e6", "1e9"])
def test_n_weighs_every_agent_as_v_does_bit_for_bit(a_world, by):
    seed, maps = a_world
    maps = shifted(maps, by)
    lay = lo.build(maps)
    seen = 0
    for a, drawn in pa.candidates(maps, M, seed):
        assert bits(lo.weigh(lay, a, drawn)) == bits(by_v(maps, a, drawn)), a
        seen += 1
    assert seen == len(maps)  # every agent was drawn for, so every agent was compared


@pytest.mark.parametrize("by", SHIFTS, ids=["at-origin", "1e6", "1e9"])
def test_graph_capped_with_n_builds_p_s_graph(a_world, by):
    seed, maps = a_world
    maps = shifted(maps, by)
    anchor = fits.anchor(maps)
    assert pa.graph_capped(maps, anchor, K, M, seed, weighing="N") == pa.graph_capped(maps, anchor, K, M, seed)


# Hand-built maps: agent 0 holds stations 0 to 3; agent 1 shares none of them, 2 shares one, 3 shares two, 4 all four.
def small(names=lambda s: s, scale=1.0):
    pos = [1 + 2j, -3 + 0.5j, 0.25 - 1j, 4 + 4j, -2 - 2j, 7 + 1j]
    held = {0: [0, 1, 2, 3], 1: [4, 5], 2: [0, 4, 5], 3: [1, 3, 5], 4: [0, 1, 2, 3, 5]}
    return [{names(s): complex(pos[s] * scale * (1 + 0.1 * a) + 0.01 * a * s) for s in held[a]} for a in range(5)]


@pytest.mark.parametrize("drawn", [[], [1], [2], [1, 2], [3], [4, 3], [1, 2, 3, 4]], ids=str)
def test_n_weighs_candidates_sharing_0_1_2_and_more_as_v_does(drawn):
    maps = small()
    assert bits(lo.weigh(lo.build(maps), 0, drawn)) == bits(by_v(maps, 0, drawn))


def test_n_with_no_candidates_weighs_nothing():
    assert lo.weigh(lo.build(small()), 0, []) == [] == by_v(small(), 0, [])


def test_station_names_that_are_not_integers_lay_out_and_weigh_as_v_does():
    maps = small(names=lambda s: f"station-{9 - s}")
    lay = lo.build(maps)
    assert lay.stations == tuple(sorted(set().union(*maps)))
    for a in range(len(maps)):
        drawn = [b for b in range(len(maps)) if b != a]
        assert bits(lo.weigh(lay, a, drawn)) == bits(by_v(maps, a, drawn))


@pytest.mark.parametrize("scale", [0.0, 1e-160, 1e160],
                         ids=["equal-positions", "spread-under-band", "spread-over-band"])
def test_n_hands_the_agent_back_where_v_does(scale):
    maps = small(scale=scale)
    if scale == 0.0:
        maps = [{s: 5 + 5j for s in m} for m in maps]  # every position equal: a spread of 0, or a rounding's worth
    drawn = [1, 2, 3, 4]
    assert by_v(maps, 0, drawn) is None  # control: these maps are ones V hands back
    assert lo.weigh(lo.build(maps), 0, drawn) is None


def test_each_agent_s_answer_doesn_t_depend_on_the_agents_weighed_before_it():
    maps = small()
    lay = lo.build(maps)
    first = [bits(lo.weigh(lay, a, [b for b in range(5) if b != a])) for a in range(5)]
    again = [bits(lo.weigh(lay, a, [b for b in range(5) if b != a])) for a in reversed(range(5))][::-1]
    assert first == again
    assert (lay.slot == -1).all()


def test_the_scratch_row_is_clean_after_a_refused_draw():
    lay = lo.build(small())
    with pytest.raises(PortError):
        lo.weigh(lay, 0, [1, 99])
    assert (lay.slot == -1).all()


@pytest.mark.parametrize("a, drawn, name", [(-1, [], "agent"), (5, [], "agent"), (0, [-1], "drawn"), (0, [5], "drawn"),
                                            (0, [1.0], "drawn"), (True, [1], "agent")])
def test_n_refuses_an_agent_or_a_draw_out_of_range_by_name(a, drawn, name):
    with pytest.raises(PortError, match=name):
        lo.weigh(lo.build(small()), a, drawn)


def broken(lay, **arrays):
    return lo.Layout(arrays.get("stations", lay.stations), arrays.get("ptr", lay.ptr), arrays.get("code", lay.code),
                     arrays.get("pos", lay.pos))


def swapped(x, i, j):
    y = x.copy()
    y[i], y[j] = x[j], x[i]
    return y


def not_contiguous(x):
    spread = np.empty(2 * len(x), dtype=x.dtype)
    spread[::2] = x
    return spread[::2]


@pytest.mark.parametrize("change, name", [
    (lambda L: {"ptr": L.ptr.astype(np.float64)}, "ptr"),
    (lambda L: {"ptr": L.ptr.astype(np.int32)}, "ptr"),
    (lambda L: {"ptr": not_contiguous(L.ptr)}, "ptr"),
    (lambda L: {"ptr": L.ptr + 1}, "ptr"),
    (lambda L: {"ptr": np.concatenate(([1], L.ptr[1:]))}, "ptr"),  # starts at 1, ends right, never decreases
    (lambda L: {"ptr": swapped(L.ptr, 1, 2)}, "ptr"),  # decreasing between agents 1 and 2
    (lambda L: {"ptr": np.concatenate((L.ptr[:-1], [L.ptr[-1] - 1]))}, "ptr"),
    (lambda L: {"ptr": L.ptr[:-1]}, "ptr"),
    (lambda L: {"code": L.code.astype(np.int32)}, "code"),
    (lambda L: {"code": np.where(L.code == 0, len(L.stations), L.code)}, "code"),
    (lambda L: {"code": np.where(L.code == 0, -1, L.code)}, "code"),
    (lambda L: {"code": np.where(L.code == L.code.max(), len(L.stations), L.code)}, "code"),  # rows still rise
    (lambda L: {"code": swapped(L.code, 0, 1)}, "code"),  # agent 0's stations out of order
    (lambda L: {"code": not_contiguous(L.code)}, "code"),
    (lambda L: {"pos": L.pos.astype(np.complex64)}, "pos"),
    (lambda L: {"pos": L.pos.real.copy()}, "pos"),
    (lambda L: {"pos": L.pos[:-1]}, "pos"),
    (lambda L: {"pos": not_contiguous(L.pos)}, "pos"),
    (lambda L: {"ptr": L.ptr.tolist()}, "ptr"),
])
def test_a_broken_layout_is_refused_by_name(change, name):
    lay = lo.build(small())
    bad = broken(lay, **change(lay))
    with pytest.raises(PortError, match=name):
        lo.checked(bad)


def test_a_built_layout_passes_its_own_check(a_world):
    _, maps = a_world
    lay = lo.build(maps)
    assert lo.checked(lay) is lay


@pytest.mark.parametrize("change, name", [
    (lambda L: {"ptr": L.ptr.reshape(-1, 1)}, "ptr"),  # two-dimensional
    (lambda L: {"ptr": np.zeros(0, dtype=np.int64)}, "ptr"),  # empty: no agents, and no start at 0
    (lambda L: {"code": np.concatenate(([L.code[0], L.code[0]], L.code[2:]))}, "code"),  # a station twice in a row
])
def test_a_layout_broken_in_shape_is_refused_by_name(change, name):
    lay = lo.build(small())
    with pytest.raises(PortError, match=name):
        lo.checked(broken(lay, **change(lay)))


def test_n_refuses_a_draw_that_is_not_a_flat_list_of_agents():
    with pytest.raises(PortError, match="drawn"):
        lo.weigh(lo.build(small()), 0, [[1, 2]])


def tripped(maps, a, drawn):
    """Which bounds of V's band each side of each weighed pair fails, by V's own formula for one pair: the control
    that a case reaches only the bound it is here for."""
    out = set()
    for b in drawn:
        stations = pa._shared(maps, a, b)
        if len(stations) < 2:
            continue
        for held in (maps[a], maps[b]):
            p = np.array([complex(held[s]) for s in stations])
            starts, sizes = np.array([0]), np.array([len(p)])
            with np.errstate(all="ignore"):
                spread = np.add.reduceat(np.abs(p - np.repeat(np.add.reduceat(p, starts) / sizes, sizes)) ** 2,
                                         starts)[0]
                total = np.add.reduceat(np.abs(p) ** 2, starts)[0]
            out |= {name for name, ok in [("LOW", spread >= pa.SPREAD_LOW), ("HIGH", spread <= pa.SPREAD_HIGH),
                                          ("SHARE", spread > pa.SPREAD_SHARE * total)] if not ok}
    return out


# Every position the same number, on three shared stations: their mean doesn't come out exact (a group of 2 or 4
# does), so the spread is a rounding's worth, over the band's floor but under SPREAD_SHARE of the sum of |p|^2.
ROUNDING = [{s: 0.1 + 0.7j for s in range(3)} for _ in range(2)]


@pytest.mark.parametrize("maps, drawn, bound", [(ROUNDING, [1], "SHARE"), (small(scale=1e151), [1, 2, 3, 4], "HIGH")],
                         ids=["rounding", "1e151"])
def test_n_hands_back_where_only_one_bound_of_the_band_refuses(maps, drawn, bound):
    assert tripped(maps, 0, drawn) == {bound}  # control: only that bound refuses
    assert by_v(maps, 0, drawn) is None
    assert lo.weigh(lo.build(maps), 0, drawn) is None


def test_graph_capped_lays_the_maps_out_once_a_call(monkeypatch):
    maps = world.nested(9842, 150, 1e-3).maps
    real, calls = lo.build, []
    monkeypatch.setattr(lo, "build", lambda m: calls.append(1) or real(m))
    pa.graph_capped(maps, fits.anchor(maps), K, M, 9842, weighing="N")
    assert calls == [1]


def test_weighed_with_n_and_no_layout_lays_one_out_and_answers_as_v():
    seed, maps = 9842, world.nested(9842, 150, 1e-3).maps
    for a, drawn in list(pa.candidates(maps, M, seed))[:20]:
        assert bits(pa._weighed(maps, a, drawn, "N")) == bits(by_v(maps, a, drawn))


def test_an_agent_with_no_stations_lays_out_as_an_empty_row_and_weighs_nothing():
    maps = small() + [{}]
    lay = lo.checked(lo.build(maps))
    assert lay.ptr[-1] == lay.ptr[-2]
    assert lo.weigh(lay, 5, [0, 1, 2, 3, 4]) == [] == by_v(maps, 5, [0, 1, 2, 3, 4])
    assert bits(lo.weigh(lay, 0, [5, 3, 4])) == bits(by_v(maps, 0, [5, 3, 4]))


def test_a_layout_with_no_stations_passes_its_check():
    lay = lo.checked(lo.build([{}, {}]))
    assert len(lay.code) == 0 and lay.stations == ()


def test_n_refuses_an_agent_that_is_not_a_whole_number():
    with pytest.raises(PortError, match="agent"):
        lo.weigh(lo.build(small()), 1.5, [])


def test_n_takes_a_draw_of_unsigned_or_numpy_integers():
    maps = small()
    lay = lo.build(maps)
    for drawn in (np.array([3, 4], dtype=np.uint64), np.array([3, 4], dtype=np.int32), (np.int64(4), 3)):
        assert bits(lo.weigh(lay, np.int64(0), drawn)) == bits(by_v(maps, 0, [int(b) for b in drawn]))
