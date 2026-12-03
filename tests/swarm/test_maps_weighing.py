"""The capped graph's weighing arms (spec docs/superpowers/specs/2026-12-03-maps-graph-weighing.md, build step 1):
graph_capped's `weighing` is "P" (each pair weighed by stages._weigh, as it stands), "A" (the same arithmetic without
the re-checks graph_capped's own checks make redundant) or "V" (one agent's candidates weighed in numpy at once). Every
arm must give P's Graph (decision 5), A with every w bit for bit (decision 2), and every refusal P makes, with P's
message, for the first pair in P's order (decision 3). These tests use world seeds 9820 to 9822 only: never the
grid's 6000 to 6019 or a registered run's."""
from __future__ import annotations

import math
from fractions import Fraction

import numpy as np
import pytest

from swarm.maps import fits
from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.maps import world
from swarm.ports import PortError

ARMS = ("P", "A", "V")
K, M = 20, 4


def shifted(maps, by):
    """Each agent's map with every position moved by `by` in its own frame: the spreads are the same numbers, but
    any formula that cancels (sum |p|^2 - |sum p|^2 / n) loses them far from the origin (decision 6)."""
    return [{s: p + by for s, p in m.items()} for m in maps]


@pytest.fixture(scope="module", params=[(9820, 150), (9821, 450)], ids=["150", "450"])
def a_world(request):
    seed, agents = request.param
    return seed, world.nested(seed, agents, 1e-3).maps


@pytest.mark.parametrize("by", [0, 1e6 * (1 + 1j), 1e9 * (1 - 1j)], ids=["at-origin", "1e6", "1e9"])
@pytest.mark.parametrize("arm", ["A", "V"])
def test_every_arm_builds_the_plain_build_s_graph(a_world, arm, by):
    seed, maps = a_world
    maps = shifted(maps, by)
    anchor = fits.anchor(maps)
    plain = pa.graph_capped(maps, anchor, K, M, seed, weighing="P")
    assert pa.graph_capped(maps, anchor, K, M, seed, weighing=arm) == plain


def test_the_default_weighing_is_the_plain_build(a_world):
    seed, maps = a_world
    anchor = fits.anchor(maps)
    assert pa.graph_capped(maps, anchor, K, M, seed) == pa.graph_capped(maps, anchor, K, M, seed, weighing="P")


def test_the_default_stays_p_s_arm_so_a_replaced_weigh_still_takes(monkeypatch):
    """Decision 9: the registered runs call graph_capped with its default, and the ceiling's stubs replace st._weigh,
    which only P's arm calls (docs/superpowers/results/2026-12-03-maps-weigh-ceiling/ceiling_build.py). With A as the
    default its W stub kept P's pairs at 450 agents: the stub never ran. So A keeps its place as V's fallback, and
    the default stays P."""
    seed, maps = 9820, world.nested(9820, 150, 1e-3).maps
    anchor = fits.anchor(maps)
    plain = pa.graph_capped(maps, anchor, K, M, seed, weighing="P")
    monkeypatch.setattr(st, "_weigh", lambda name, sides, stations: 1.0)  # the ceiling's W stub
    stubbed = pa.graph_capped(maps, anchor, K, M, seed)
    assert len(stubbed.pairs) > len(plain.pairs)  # every candidate ties, so the cap keeps more (the ceiling's README)
    assert pa.graph_capped(maps, anchor, K, M, seed, weighing="A") == plain  # the control: A never calls it


def every_agent_s_weighing(maps, seed, arm):
    return [(a, pa._weighed(maps, a, drawn, arm)) for a, drawn in pa.candidates(maps, M, seed)]


@pytest.mark.parametrize("by", [0, 1e9 * (1 - 1j)], ids=["at-origin", "1e9"])
def test_arm_a_weighs_every_candidate_bit_for_bit_as_p_does(a_world, by):
    seed, maps = a_world
    maps = shifted(maps, by)
    plain, a = every_agent_s_weighing(maps, seed, "P"), every_agent_s_weighing(maps, seed, "A")
    assert sum(len(w) for _, w in plain) > 0
    assert [(agent, [(repr(w), b) for w, b in weighed]) for agent, weighed in a] == \
        [(agent, [(repr(w), b) for w, b in weighed]) for agent, weighed in plain]


def test_arm_v_weighs_the_same_candidates_in_the_same_order_within_the_last_bits(a_world):
    seed, maps = a_world
    plain, v = every_agent_s_weighing(maps, seed, "P"), every_agent_s_weighing(maps, seed, "V")
    assert [(agent, [b for _, b in weighed]) for agent, weighed in v] == \
        [(agent, [b for _, b in weighed]) for agent, weighed in plain]
    for (_, wv), (_, wp) in zip(v, plain):
        for (x, _), (y, _) in zip(wv, wp):
            assert math.isclose(x, y, rel_tol=1e-12, abs_tol=0)


def exact_w(maps, a, b):
    """w from exact rational arithmetic on the maps' own floats: the answer either order of the sums approximates."""
    def spread(held, stations):
        xs = [(Fraction(complex(held[s]).real), Fraction(complex(held[s]).imag)) for s in stations]
        mx, my = sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)
        return sum((x - mx) ** 2 + (y - my) ** 2 for x, y in xs)
    stations = pa._shared(maps, a, b)
    return float(1 / (1 / spread(maps[a], stations) + 1 / spread(maps[b], stations)))


def shortcut(maps, a, drawn):
    """The cancelling formula decision 3 forbids, sum |p|^2 - |sum p|^2 / n, weighed as P weighs: for the control."""
    out = []
    for b in drawn:
        stations = pa._shared(maps, a, b)
        if len(stations) >= 2:
            s = [np.sum(np.abs(p) ** 2) - abs(p.sum()) ** 2 / len(p)
                 for p in (np.array([complex(maps[x][t]) for t in stations]) for x in (a, b))]
            out.append((float(1 / (1 / s[0] + 1 / s[1])) if s[0] > 0 and s[1] > 0 else math.inf, b))
    return out


def worst_error(maps, seed, weigh):
    return max(abs(w - exact_w(maps, a, b)) / exact_w(maps, a, b)
               for a, drawn in pa.candidates(maps, M, seed) for w, b in weigh(maps, a, drawn))


@pytest.mark.parametrize("by", [1e6 * (1 + 1j), 1e9 * (1 - 1j)], ids=["1e6", "1e9"])
def test_far_from_the_origin_arm_v_is_as_accurate_as_p_and_the_shortcut_is_not(by):
    # Far out, the positions themselves hold only ~1e-7 absolute at 1e9, so no order of the sums meets 1e-12 there: P
    # is 4.4e-9 relative from exact arithmetic on the 450-agent world (measured before this test). So V is held to
    # P's own accuracy, and the bar is checked to catch the formula decision 3 forbids.
    seed = 9822
    maps = shifted(world.nested(seed, 150, 1e-3).maps, by)
    bar = 2 * worst_error(maps, seed, lambda m, a, d: pa._weighed(m, a, d, "P")) + 1e-15
    assert worst_error(maps, seed, lambda m, a, d: pa._weighed(m, a, d, "V")) <= bar
    assert worst_error(maps, seed, shortcut) > bar


def test_a_pair_sharing_exactly_two_stations_is_weighed_alike_by_every_arm():
    # The fewest V weighs: np.add.reduceat gives a group of 0 stations the next group's first value, not 0, so a
    # change to the 2-station filter before it must show here (the reviewer's suggestion 1).
    maps = [{1: 0j, 2: 1 + 0j, 3: 2j}, {1: 0.5j, 2: 2 + 1j}, {2: 1j, 3: 3 + 0j}, {1: 1 + 1j, 3: 0j, 4: 5j}]
    plain = every_agent_s_weighing(maps, 0, "P")
    assert any(weighed for _, weighed in plain)
    assert every_agent_s_weighing(maps, 0, "A") == plain
    for (agent, wv), (_, wp) in zip(every_agent_s_weighing(maps, 0, "V"), plain):
        assert [b for _, b in wv] == [b for _, b in wp], agent
        assert all(math.isclose(x, y, rel_tol=1e-12, abs_tol=0) for (x, _), (y, _) in zip(wv, wp))
    graphs = [pa.graph_capped(maps, 0, K, M, 0, weighing=arm) for arm in ARMS]
    assert graphs[1] == graphs[0] and graphs[2] == graphs[0]


def refusals(maps):
    said = []
    for arm in ARMS:
        with pytest.raises(PortError) as caught:
            pa.graph_capped(maps, 0, K, M, 0, weighing=arm)
        said.append(str(caught.value))
    return said


@pytest.mark.parametrize("maps, says", [
    ([{1: 0j, 2: 0j, 3: 5 + 0j}, {1: 0j, 2: 1j}], "no spread in agent 0's frame"),
    ([{1: 0j, 2: 1e200 + 0j}, {1: 0j, 2: 1j}], "spread in agent 0's frame is inf, not finite"),
    ([{1: 0j, 2: 1e-160 + 0j}, {1: 0j, 2: 1e-160 + 0j}], "so small that w leaves floating point range"),
], ids=["no-spread", "spread-not-finite", "w-out-of-range"])
def test_every_arm_refuses_what_p_refuses_with_p_s_message(maps, says):
    said = refusals(maps)
    assert said[0].startswith("the pair (0, 1): ") and says in said[0]
    assert said[1] == said[0] and said[2] == said[0]


def test_a_pair_refused_on_both_sides_is_refused_for_the_drawing_agent_s_side_first():
    # In graph_capped the sides are (the drawing agent, its candidate): agent 0 draws agent 1 first, so P names agent
    # 0's frame though agent 1's has no spread either (the reviewer's suggestion 2).
    said = refusals([{1: 0j, 2: 0j}, {1: 3j, 2: 3j}])
    assert "no spread in agent 0's frame" in said[0]
    assert said[1] == said[0] and said[2] == said[0]


def test_the_first_refused_pair_in_p_s_order_is_the_one_named():
    # Agent 0 draws agents 1 and 2. P weighs (0, 1) first and refuses it for agent 1's frame; an arm that took every
    # spread in agent 0's frame first would refuse (0, 2) for agent 0's, whose spread is inf.
    maps = [{1: 0j, 2: 1 + 0j, 3: 0j, 4: 1e200 + 0j}, {1: 0j, 2: 0j}, {3: 0j, 4: 1j}]
    said = refusals(maps)
    assert said[0].startswith("the pair (0, 1): ") and "no spread in agent 1's frame" in said[0]
    assert said[1] == said[0] and said[2] == said[0]


@pytest.mark.parametrize("weighing", ["", "p", "a", "X", "PA", " P", "P ", "\ud800", None, 1, 0, True, b"P", ["P"],
                                      ("P",), {"P"}, 1.0, np.array("P")])  # an array that compares equal to "P"
def test_a_weighing_that_is_not_one_of_the_arms_is_refused(weighing):
    with pytest.raises(PortError, match="weighing must be one of P, A, V"):
        pa.graph_capped([{1: 0j, 2: 1 + 0j}, {1: 0j, 2: 1j}], 0, K, M, 0, weighing=weighing)


def refuse_station_checks(monkeypatch):
    """st._weigh's station checks (its membership test and _finite_number) raise from here on, so a path that makes
    them shows. graph_capped runs _checked_maps first, which uses _finite_number too: these tests call _weighed."""
    def checked(*args):
        raise AssertionError("a station check ran")
    monkeypatch.setattr(st, "_finite_number", checked)


def test_arm_a_makes_none_of_p_s_station_checks_and_p_makes_them(monkeypatch):
    seed, maps = 9820, world.nested(9820, 150, 1e-3).maps
    a, drawn = next((a, d) for a, d in pa.candidates(maps, M, seed) if pa._weighed(maps, a, d, "P"))
    expected = pa._weighed(maps, a, drawn, "P")
    refuse_station_checks(monkeypatch)
    assert pa._weighed(maps, a, drawn, "A") == expected
    with pytest.raises(AssertionError, match="a station check ran"):
        pa._weighed(maps, a, drawn, "P")


def test_arm_v_weighs_a_clean_agent_at_once_without_the_one_by_one_path(monkeypatch):
    seed, maps = 9820, world.nested(9820, 150, 1e-3).maps
    plain = every_agent_s_weighing(maps, seed, "P")
    def one_by_one(*args):
        raise AssertionError("V weighed one by one")
    monkeypatch.setattr(st, "_weigh", one_by_one)
    monkeypatch.setattr(st, "_weigh_checked", one_by_one)
    v = every_agent_s_weighing(maps, seed, "V")
    assert [[b for _, b in w] for _, w in v] == [[b for _, b in w] for _, w in plain]


def test_every_arm_gives_nothing_for_an_agent_with_no_candidate_sharing_two_stations():
    maps = [{1: 0j, 2: 1j}, {1: 0j, 3: 1 + 0j}]
    assert [pa._weighed(maps, 0, (1,), arm) for arm in ARMS] == [[], [], []]


@pytest.mark.parametrize("maps, says", [
    ([{1: 0j, 2: 1e200 + 0j}, {1: 0j, 2: 1j}], "spread in agent 0's frame is inf, not finite"),
    ([{1: 0j, 2: 1j}, {1: 0j, 2: 1e200 + 0j}], "spread in agent 1's frame is inf, not finite"),
    ([{1: 0j, 2: 0j}, {1: 0j, 2: 1j}], "no spread in agent 0's frame"),
    ([{1: 0j, 2: 1j}, {1: 0j, 2: 0j}], "no spread in agent 1's frame"),
    ([{1: 0j, 2: 1e-160 + 0j}, {1: 0j, 2: 1e-160 + 0j}], "so small that w leaves floating point range"),
], ids=["inf-side-a", "inf-side-b", "no-spread-side-a", "no-spread-side-b", "w-out-of-range"])
@pytest.mark.parametrize("arm", ARMS)
def test_each_arm_refuses_agent_0_s_one_candidate_from_agent_0_s_side(maps, says, arm, monkeypatch):
    # Called for agent 0 alone, so the refusal can't come from agent 1's draw, which weighs the sides the other way.
    with pytest.raises(PortError, match="^the pair \\(0, 1\\): ") as caught:
        pa._weighed(maps, 0, (1,), arm)
    assert says in str(caught.value)
    if arm != "P":  # and A, and V's fallback, refuse by the arithmetic alone
        refuse_station_checks(monkeypatch)
        with pytest.raises(PortError, match="^the pair \\(0, 1\\): "):
            pa._weighed(maps, 0, (1,), arm)


def test_weigh_keeps_each_side_s_checks_before_its_spread_side_a_first():
    # pair_weights' path: side a has no spread and side b lacks a station. _weigh checks side a's stations, takes its
    # spread and refuses it, before it looks at side b's stations.
    with pytest.raises(PortError, match="no spread in agent 0's frame"):
        st._weigh("the pair (0, 1)", ((0, {1: 0j, 2: 0j}), (1, {1: 0j})), (1, 2))


# Rio Grande's read of 15fd4e42 (0f3cca89): a side whose shared stations sit on one point. P's mean (numpy's, added
# in blocks of 8) is exact for 8 or 16 copies of 0.1+0.1j, so its spread is 0 and P refuses the pair; V's
# np.add.reduceat adds left to right, its mean rounds off the point, and V weighed the pair at 3e-33.
@pytest.mark.parametrize("n", [8, 16])
@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize("arm", ARMS)
def test_each_arm_refuses_a_side_on_one_point_as_p_does(n, side, arm):
    one = {s: 0.1 + 0.1j for s in range(1, n + 1)}
    other = {s: complex(s, s * s % 7) for s in range(1, n + 1)}
    maps = [one, other] if side == 0 else [other, one]
    with pytest.raises(PortError, match=f"^the pair \\(0, 1\\): its shared stations have no spread in agent {side}'s"):
        pa._weighed(maps, 0, (1,), arm)
    with pytest.raises(PortError, match=f"no spread in agent {side}'s frame"):
        pa.graph_capped(maps, 0, K, M, 1, weighing=arm)


def outcome(maps, arm):
    try:
        return pa._weighed(maps, 0, (1,), arm)
    except PortError as error:
        return str(error)


def test_v_refuses_what_p_refuses_and_weighs_the_rest_as_p_over_degenerate_sides_and_far_magnitudes():
    """Seed 9823: 2 to 30 shared stations; one side on one point, a few last bits off it, a hair off it or spread out,
    the other side spread out; positions from 1e-160 to 1e155, where spreads leave floating point range."""
    rng = np.random.default_rng(9823)
    kinds = {"refused: no spread": 0, "refused: not finite": 0, "refused: w out of range": 0, "weighed": 0}
    for n in range(2, 31):
        for _ in range(40):
            scale = 10.0 ** int(rng.choice([-160, -155, -154, -150, 0, 9, 150, 153, 154, 155]))
            x = complex(*rng.random(2)) * scale
            kind = rng.integers(4)
            if kind == 0:  # on one point
                ps = [x] * n
            elif kind == 1:  # a few last bits off it
                ps = [x * (1 + int(rng.integers(4)) * 2.0 ** -52) for _ in range(n)]
            elif kind == 2:  # a hair off it: a spread near 1e-24 of the sum of |p|^2
                ps = [x + scale * 1e-12 * complex(*rng.random(2)) for _ in range(n)]
            else:  # spread out
                ps = [x + scale * complex(*rng.random(2)) for _ in range(n)]
            them = [complex(*rng.random(2)) * scale for _ in range(n)]
            maps = [dict(enumerate(ps)), dict(enumerate(them))]
            if rng.integers(2):
                maps.reverse()
            p, v = outcome(maps, "P"), outcome(maps, "V")
            if isinstance(p, str):
                assert v == p
                kinds["refused: no spread" if "no spread" in p else "refused: not finite" if "not finite" in p
                      else "refused: w out of range"] += 1
            else:
                assert len(v) == 1 and v[0][1] == p[0][1] and v[0][0] == pytest.approx(p[0][0], rel=1e-4, abs=0)
                kinds["weighed"] += 1
    assert min(kinds.values()) >= 20, kinds  # each way out taken, so the test can see V take another
