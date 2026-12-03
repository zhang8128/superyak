"""Partners without counting every pair (spec docs/superpowers/specs/2026-12-03-maps-pairs-per-agent.md, build steps 1
and 2): `holders`, each station's agents in one pass, and `candidates`, m of each held station's other holders drawn
for each agent, one agent at a time. These tests never use world seeds 6000 to 6019 (the grid's) or 9470 to 9474
(the spec's development run)."""
from __future__ import annotations

from collections import Counter

import pytest

from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.maps import world
from swarm.ports import PortError

HAND = [{1: 0j, 2: 1j}, {2: 0j, 3: 1 + 0j}, {1: 0j, 3: 2 + 0j}, {}]


def test_holders_lists_each_station_s_agents_in_order():
    assert pa.holders(HAND) == {1: (0, 2), 2: (0, 1), 3: (1, 2)}


@pytest.mark.parametrize("maps", [[], (), None, "abc", [{1: 0j}, [1, 2]], [None], {0: {1: 0j}},
                                  iter([{1: 0j}]), (m for m in [{1: 0j}])])  # all() would use these up
def test_holders_and_candidates_refuse_what_is_not_a_list_of_maps(maps):
    with pytest.raises(PortError, match="maps must be a non-empty list of maps"):
        pa.holders(maps)
    with pytest.raises(PortError, match="maps must be a non-empty list of maps"):
        pa.candidates(maps, 2, 0)


@pytest.mark.parametrize("m", [0, -1, 1.0, True, "2", None, 2**63])
def test_candidates_refuse_an_m_that_is_not_a_whole_number_from_1(m):
    with pytest.raises(PortError, match="m must be a whole number from 1"):
        pa.candidates(HAND, m, 0)


@pytest.mark.parametrize("seed", [-1, 1.5, False, "0", None, world.MAX_SEED + 1])
def test_candidates_refuse_a_seed_outside_the_world_s_seeds(seed):
    with pytest.raises(PortError, match="seed must be a whole number from 0"):
        pa.candidates(HAND, 2, seed)


def _drawn(maps, m, seed):
    return dict(pa.candidates(maps, m, seed))


def _world(agents=150):
    return world.nested(9480, agents, 1e-3).maps


def test_candidates_come_one_agent_at_a_time_in_order():
    maps = _world()
    got = pa.candidates(maps, 2, 0)
    assert not isinstance(got, (list, tuple, dict))  # one agent at a time (spec, decision 5)
    assert [a for a, _ in got] == list(range(len(maps)))


def test_candidates_are_repeatable_for_a_seed_and_differ_between_seeds():
    maps = _world()
    assert _drawn(maps, 2, 7) == _drawn(maps, 2, 7)
    assert _drawn(maps, 2, 7) != _drawn(maps, 2, 8)  # the control: the seed is used


def test_candidates_are_sorted_distinct_other_agents_sharing_a_station():
    maps = _world()
    for a, drawn in _drawn(maps, 3, 1).items():
        assert list(drawn) == sorted(set(drawn))
        assert a not in drawn
        assert all(set(maps[a]) & set(maps[b]) for b in drawn)


def test_candidates_are_at_most_m_for_each_station_held():
    maps = _world()
    for m in (1, 2, 5):
        sizes = [(len(drawn), len(maps[a])) for a, drawn in _drawn(maps, m, 3).items()]
        assert all(n <= m * held for n, held in sizes)
        assert m == 1 or any(n > held for n, held in sizes)  # the control: more than one is drawn at a station


def test_with_m_past_every_station_s_holders_the_candidates_are_every_agent_sharing_a_station():
    """The limit case: every holder drawn, so the candidates are exactly the pairs shared_counts counts."""
    maps = _world()
    every = {a: set() for a in range(len(maps))}
    for a, b in st.shared_counts(maps):
        every[a].add(b)
        every[b].add(a)
    assert {a: set(drawn) for a, drawn in _drawn(maps, len(maps), 5).items()} == every


def test_each_other_holder_of_a_station_is_drawn_equally_often():
    """One station held by agents 0 to 9: agent 4 draws 3 of the other 9, so each is drawn in a third of the seeds.
    In 2,700 seeds that is 900 each, with a standard deviation of about 24; a draw that skipped the last holder, or
    drew the agent itself, would be far outside 900 +- 120."""
    maps = [{0: 0j} for _ in range(10)]
    counts = Counter(b for seed in range(2700) for b in _drawn(maps, 3, seed)[4])
    assert set(counts) == set(range(10)) - {4}
    assert all(780 <= n <= 1020 for n in counts.values()), counts



def test_each_agent_draws_from_its_own_stream():
    """Ten agents hold one station. Agent 0's others are agents 1 to 9 and agent 9's are 0 to 8, so one stream shared
    by every agent would make agent 9's draw agent 0's less one in every seed. Drawn apart, that happens in 1 seed of
    C(9, 3) = 84."""
    maps = [{0: 0j} for _ in range(10)]
    draws = [_drawn(maps, 3, seed) for seed in range(200)]
    assert sum(tuple(b - 1 for b in d[0]) == d[9] for d in draws) < 20

def test_a_partner_sharing_more_stations_is_drawn_more_often():
    """Agent 0 holds stations 0 to 9; agent 1 shares five of them, agent 2 one; four fillers hold each station. With
    m = 1, agent 1 is drawn with chance 1 - (4/5)^5, about 0.67, and agent 2 with 1/5."""
    maps = [{s: 0j for s in range(10)}, {s: 0j for s in range(5)}, {5: 0j}]
    maps += [{s: 0j} for s in range(10) for _ in range(4)]
    seen = Counter(b for seed in range(400) for b in _drawn(maps, 1, seed)[0])
    assert seen[1] > seen[2] > 0
    assert 230 <= seen[1] <= 300 and 50 <= seen[2] <= 110, seen


def test_an_agent_holding_no_station_or_sharing_none_has_no_candidates():
    assert _drawn(HAND, 4, 0)[3] == ()
    assert _drawn([{1: 0j}, {2: 0j}], 4, 0) == {0: (), 1: ()}
