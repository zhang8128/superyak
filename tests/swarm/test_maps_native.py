"""Arm R: the layout weighed in Rust, one call an agent (spec docs/superpowers/specs/2026-12-06-maps-layout.md).
R's sums are its own, so its w is held to 1e-6 relative of V's with the same b in the same order, and where one of
them hands back and the other weighs, the one that weighs is within 1e-6 of A's (decision 4); away from the band's
edges they hand back the same agents; graph_capped with R builds P's Graph (decision 3). The library is refused by
name when missing (decision 9), and the Rust function checks every bound itself (decision 4). Seeds 9840 to 9842."""
from __future__ import annotations

import ctypes

import numpy as np
import pytest

from swarm.maps import fits
from swarm.maps import layout as lo
from swarm.maps import native
from swarm.maps import partners as pa
from swarm.maps import world
from swarm.ports import PortError

from maps_layout_cases import K, M, ROUNDING, SHIFTS, by_v, shifted, small

TOLERANCE = 1e-6  # 30 times V's own worst against P, 3.11e-08 (Rio Grande, 261e9f83)


def close(r, v):
    """R and V agree as decision 4 asks: the same b in the same order, each w within TOLERANCE relative."""
    assert [b for _, b in r] == [b for _, b in v]
    assert all(type(w) is float and type(b) is int for w, b in r)
    worst = max((abs(x - y) / y for (x, _), (y, _) in zip(r, v)), default=0.0)
    assert worst <= TOLERANCE, worst


@pytest.fixture(scope="module", params=[(9840, 150), (9841, 450)], ids=["150", "450"])
def a_world(request):
    seed, agents = request.param
    return seed, world.nested(seed, agents, 1e-3).maps


@pytest.mark.parametrize("by", SHIFTS, ids=["at-origin", "1e6", "1e9"])
def test_r_weighs_every_agent_within_the_tolerance_of_v(a_world, by):
    seed, maps = a_world
    maps = shifted(maps, by)
    lay = lo.build(maps)
    seen = 0
    for a, drawn in pa.candidates(maps, M, seed):
        r, v = native.weigh(lay, a, drawn), by_v(maps, a, drawn)
        if r is not None and v is not None:
            close(r, v)
        elif r is not None or v is not None:  # one hands back: the one that weighs answers as A does
            close(r if r is not None else v, pa._weighed(maps, a, drawn, "A"))
        seen += 1
    assert seen == len(maps)


@pytest.mark.parametrize("by", SHIFTS, ids=["at-origin", "1e6", "1e9"])
def test_graph_capped_with_r_builds_p_s_graph(a_world, by):
    seed, maps = a_world
    maps = shifted(maps, by)
    anchor = fits.anchor(maps)
    assert pa.graph_capped(maps, anchor, K, M, seed, weighing="R") == pa.graph_capped(maps, anchor, K, M, seed)


@pytest.mark.parametrize("drawn", [[], [1], [2], [1, 2], [3], [4, 3], [1, 2, 3, 4], [4, 4]], ids=str)
def test_r_weighs_candidates_sharing_0_1_2_and_more_as_v_does(drawn):
    maps = small()
    close(native.weigh(lo.build(maps), 0, drawn), by_v(maps, 0, drawn))


def test_station_names_that_are_not_integers_weigh_as_v_does():
    maps = small(names=lambda s: f"station-{9 - s}")
    lay = lo.build(maps)
    for a in range(len(maps)):
        drawn = [b for b in range(len(maps)) if b != a]
        close(native.weigh(lay, a, drawn), by_v(maps, a, drawn))


def one_side_flat():
    """small()'s maps with candidate 4's positions all one point: its side's spread is 0, agent 0's is not."""
    maps = small()
    maps[4] = {s: 3 - 1j for s in maps[4]}
    return maps


@pytest.mark.parametrize("maps, drawn", [(small(scale=1e-160), [1, 2, 3, 4]), (small(scale=1e160), [1, 2, 3, 4]),
                                         (small(scale=1e151), [1, 2, 3, 4]), (ROUNDING, [1]), (one_side_flat(), [4])],
                         ids=["under-band", "over-band", "1e151", "rounding", "one-side"])
def test_r_hands_back_where_v_does_away_from_the_band_s_edges(maps, drawn):
    assert by_v(maps, 0, drawn) is None  # control: V hands these back, each far past a bound
    assert native.weigh(lo.build(maps), 0, drawn) is None


def test_r_leaves_the_scratch_row_clean_after_weighing_handing_back_and_refusing():
    lay = lo.build(small())
    native.weigh(lay, 0, [1, 2, 3, 4])
    native.weigh(lo.build(small(scale=1e-160)), 0, [1, 2, 3, 4])
    with pytest.raises(PortError):
        native.weigh(lay, 0, [1, 99])
    assert (lay.slot == -1).all()


@pytest.mark.parametrize("a, drawn, name", [(-1, [], "agent"), (5, [], "agent"), (0, [-1], "drawn"), (0, [5], "drawn"),
                                            (0, [1.0], "drawn"), (True, [1], "agent"), (1.5, [], "agent"),
                                            (0, [[1, 2]], "drawn")])
def test_r_refuses_an_agent_or_a_draw_out_of_range_by_name(a, drawn, name):
    with pytest.raises(PortError, match=name):
        native.weigh(lo.build(small()), a, drawn)


def test_graph_capped_with_r_checks_the_layout_once_a_call(monkeypatch):
    maps = world.nested(9842, 150, 1e-3).maps
    real, calls = lo.checked, []
    monkeypatch.setattr(lo, "checked", lambda lay: calls.append(1) or real(lay))
    pa.graph_capped(maps, fits.anchor(maps), K, M, 9842, weighing="R")
    assert calls == [1]


def test_a_missing_library_is_refused_by_name_with_how_to_build_it(tmp_path):
    with pytest.raises(PortError, match="make build-weigh"):
        native.library(tmp_path / "no-such-library")


def test_the_repository_names_the_library_s_path():
    assert native.LIBRARY.parent.parts[-3:] == ("weigh", "target", "release")
    assert native.library() is native.library()  # loaded once


def test_a_library_speaking_another_abi_is_refused(monkeypatch):
    monkeypatch.setattr(native, "ABI", native.ABI + 1)
    with pytest.raises(PortError, match="ABI"):
        native._load(native.LIBRARY)


def read_only(x):
    x.flags.writeable = False
    return x


@pytest.mark.parametrize("slot", [
    lambda n: [-1] * n, lambda n: np.full(n, -1.0), lambda n: np.full((n, 1), -1, dtype=np.int64),
    lambda n: np.full(2 * n, -1, dtype=np.int64)[::2], lambda n: read_only(np.full(n, -1, dtype=np.int64)),
    lambda n: np.full(n - 1, -1, dtype=np.int64)], ids=["list", "float", "2-D", "strided", "read-only", "short"])
def test_a_scratch_row_that_isn_t_one_writable_int64_entry_a_station_is_refused_by_name(slot):
    lay = lo.build(small())
    lay.slot = slot(len(lay.stations))
    with pytest.raises(PortError, match="slot"):
        native.weigh(lay, 0, [1, 2])


def decreasing(lay):
    """The layout with agent 1's row ending before it starts."""
    ptr = lay.ptr.copy()
    ptr[1], ptr[2] = lay.ptr[2], lay.ptr[1]
    return lo.Layout(lay.stations, ptr, lay.code, lay.pos)


def test_weigh_refuses_a_broken_layout_by_its_own_name_before_the_library():
    with pytest.raises(PortError, match="ptr must"):
        native.weigh(decreasing(lo.build(small())), 0, [1, 2, 3, 4])


def test_a_refusal_from_the_library_is_raised_never_answered():
    with pytest.raises(PortError, match="refused agent 0's call with code -4"):
        native._weigh(decreasing(lo.build(small())), 0, [1, 2, 3, 4])


def test_weighed_with_r_and_no_layout_lays_one_out_and_answers_as_r():
    maps = small()
    for a in range(len(maps)):
        drawn = [b for b in range(len(maps)) if b != a]
        assert pa._weighed(maps, a, drawn, "R") == native.weigh(lo.build(maps), a, drawn)


# The Rust function checks every bound again (decision 4): called directly with a bad argument, it returns a
# negative code and reads and writes nothing out of range; the scratch row is clean after. Its outputs are Python's:
# w and b, their count and a hand-back flag (decision 2).
def raw(lay, a, drawn, out_len=None, **bad):
    lib = native.library()
    d = np.asarray(drawn, dtype=np.int64)
    n = len(d) if out_len is None else out_len
    w, b = np.zeros(max(n, 1)), np.zeros(max(n, 1), dtype=np.int64)
    count, handed_back = ctypes.c_int64(-7), ctypes.c_int32(-7)
    args = dict(ptr=lay.ptr, agents=len(lay.ptr) - 1, code=lay.code, pos=lay.pos, entries=len(lay.code),
                stations=len(lay.stations), slot=lay.slot, a=a, drawn=d, n_drawn=len(d), out_len=n)
    args.update(bad)
    p = lambda x, t: x.ctypes.data_as(ctypes.POINTER(t))
    code = lib.weigh_agent(p(args["ptr"], ctypes.c_int64), args["agents"], p(args["code"], ctypes.c_int64),
                           p(args["pos"], ctypes.c_double), args["entries"], args["stations"],
                           p(args["slot"], ctypes.c_int64), args["a"], p(args["drawn"], ctypes.c_int64),
                           args["n_drawn"], pa.SPREAD_LOW, pa.SPREAD_HIGH, pa.SPREAD_SHARE, p(w, ctypes.c_double),
                           p(b, ctypes.c_int64), args["out_len"], ctypes.byref(count), ctypes.byref(handed_back))
    return code, count.value, handed_back.value


def test_the_rust_function_weighs_a_good_call():
    lay = lo.build(small())
    assert raw(lay, 0, [1, 2, 3, 4]) == (0, 2, 0)
    assert (lay.slot == -1).all()


def test_the_rust_function_hands_back_with_its_flag_and_no_answers():
    lay = lo.build(small(scale=1e-160))
    assert raw(lay, 0, [1, 2, 3, 4]) == (0, 0, 1)
    assert (lay.slot == -1).all()


@pytest.mark.parametrize("a, drawn, bad", [
    (-1, [3], {}), (5, [3], {}), (0, [5], {}), (0, [-1], {}),
    (0, [3, 4], {"out_len": 1}), (0, [3], {"agents": -1}), (0, [3], {"entries": -1}), (0, [3], {"n_drawn": -1}),
    (0, [3], {"stations": 0}), (0, [3], {"entries": 3}),
], ids=["agent-low", "agent-high", "drawn-high", "drawn-low", "output-short", "agents-negative", "entries-negative",
        "drawn-negative", "stations-too-few", "entries-too-few"])
def test_the_rust_function_refuses_a_bad_call_with_a_negative_code(a, drawn, bad):
    lay = lo.build(small())
    code, _, _ = raw(lay, a, drawn, **bad)
    assert code < 0
    assert (lay.slot == -1).all()


@pytest.mark.parametrize("change", [
    lambda L: {"ptr": np.concatenate(([0, L.ptr[2]], [L.ptr[1]], L.ptr[3:]))},  # a row ending before it starts
    lambda L: {"code": np.where(L.code == L.code.max(), len(L.stations), L.code)},  # a station past the end
    lambda L: {"code": np.concatenate(([L.code[1], L.code[0]], L.code[2:]))},  # a row out of order
], ids=["ptr-decreasing", "code-high", "code-unordered"])
def test_the_rust_function_refuses_a_broken_layout_it_reads(change):
    lay = lo.build(small())
    bad = lo.Layout(lay.stations, **{"ptr": lay.ptr, "code": lay.code, "pos": lay.pos, **change(lay)})
    code, _, _ = raw(bad, 0, [1, 2, 3, 4])
    assert code < 0
    assert (bad.slot == -1).all()
