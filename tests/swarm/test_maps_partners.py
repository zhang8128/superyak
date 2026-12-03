"""Partners without counting every pair (spec docs/superpowers/specs/2026-12-03-maps-pairs-per-agent.md, build steps 1
to 3): `holders`, each station's agents in one pass; `candidates`, m of each held station's other holders drawn for
each agent, one agent at a time; and `graph_capped`, each agent's k candidates with the largest w, placed from the
anchor over the pairs kept. These tests never use world seeds 6000 to 6019 (the grid's) or 9470 to 9474 (the spec's
development run)."""
from __future__ import annotations

import re
from collections import Counter

import pytest

from swarm.maps import fits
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


# Step 3: graph_capped. Four agents whose every map holds its stations at the same place, so a pair's w is half its
# shared stations' spread, and a spread of two stations is |p - q|^2 / 2: w(0, 1) = 25, w(0, 2) = 0.25, w(0, 3) = 4,
# w(1, 3) = 9, and agents 1 and 2, 2 and 3, share nothing.
AT = {0: 0j, 1: 10 + 0j, 2: 20 + 0j, 3: 21 + 0j, 4: 30 + 0j, 5: 34 + 0j, 6: 40 + 0j, 7: 46 + 0j}
FOUR = [{s: AT[s] for s in held} for held in ((0, 1, 2, 3, 4, 5), (0, 1, 6, 7), (2, 3), (4, 5, 6, 7))]


def _pairs(g):
    return {(g.agents[a], g.agents[b]) for a, b, *_ in g.pairs}


def test_each_agent_keeps_its_k_heaviest_and_a_pair_stays_when_either_keeps_it():
    """k = 1: agent 0 keeps 1 (25 over 4 and 0.25), 1 keeps 0 (25 over 9), 2 keeps 0 (its only partner), and 3 keeps
    1 (9 over 4). So (0, 3) goes; with k = 2 every pair stays."""
    g = pa.graph_capped(FOUR, 0, 1, 10, 0)
    assert _pairs(g) == {(0, 1), (0, 2), (1, 3)}
    assert g.agents == (0, 1, 2, 3) and g.anchor == 0
    assert [(g.agents[a], g.agents[b]) for a, b, *_ in g.tree] == [(0, 1), (0, 2), (1, 3)]
    assert {(g.agents[a], g.agents[b]): st for a, b, st in g.shared} == {(0, 1): (0, 1), (0, 2): (2, 3), (1, 3): (6, 7)}
    assert _pairs(pa.graph_capped(FOUR, 0, 2, 10, 0)) == {(0, 1), (0, 2), (0, 3), (1, 3)}


def test_placement_runs_over_the_kept_pairs_only():
    """From agent 2 with k = 1, the kept pairs still join everyone: 2 to 0, 0 to 1, 1 to 3."""
    g = pa.graph_capped(FOUR, 2, 1, 10, 0)
    assert g.agents == (0, 1, 2, 3) and g.agents[g.anchor] == 2
    assert [(g.agents[a], g.agents[b]) for a, b, *_ in g.tree] == [(2, 0), (0, 1), (1, 3)]


def _world_and_anchor(agents=150):
    maps = _world(agents)
    return maps, fits.anchor(maps)


def test_with_every_holder_drawn_and_k_past_every_partner_it_is_st_graph():
    """The limit case: m past every station's holders and k past every agent's partners keep every pair sharing 2 or
    more, so the pairs, the placement and the tree are st.graph's exactly, and the shared stations are its pairs'."""
    maps, anchor = _world_and_anchor()
    g = pa.graph_capped(maps, anchor, len(maps), len(maps), 0, similarity=st.pair_similarity_closed)
    full = st.graph(maps, anchor, similarity=st.pair_similarity_closed)
    assert (g.maps, g.agents, g.anchor, g.pairs, g.tree) == (full.maps, full.agents, full.anchor, full.pairs, full.tree)
    two = {(a, b) for a, b, *_ in full.pairs}
    assert g.shared == tuple(x for x in full.shared if (x[0], x[1]) in two)


def test_with_every_holder_drawn_it_keeps_the_exact_cap_s_pairs():
    """m past every holder: each agent's candidates are all its partners, so the pairs are the weights runs' exact cap
    (capped() in results/2026-12-02-maps-weights-dev/weights_dev.py: each agent's k highest w, ties by index, a pair
    kept when either agent keeps the other), with w from st.pair_weights on the full graph."""
    maps, anchor = _world_and_anchor()
    full = st.graph(maps, anchor, similarity=st.pair_similarity_closed)
    w = {(a, b): x for (a, b, *_), x in zip(full.pairs, st.pair_weights(full))}
    near = {i: [] for i in range(len(full.agents))}
    for a, b in w:
        near[a].append(b); near[b].append(a)
    top = {i: set(sorted(js, key=lambda j: (-w[min(i, j), max(i, j)], j))[:20]) for i, js in near.items()}
    exact = {(full.agents[a], full.agents[b]) for a, b in w if b in top[a] or a in top[b]}
    g = pa.graph_capped(maps, anchor, 20, len(maps), 0, similarity=st.pair_similarity_closed)
    assert _pairs(g) == exact
    assert len(exact) < len(full.pairs)  # the control: the cap dropped pairs


def test_graph_capped_never_counts_every_pair(monkeypatch):
    maps, anchor = _world_and_anchor()

    def counted(_maps):
        raise AssertionError("shared_counts was called")
    monkeypatch.setattr(st, "shared_counts", counted)
    assert "shared_counts" not in vars(pa)
    g = pa.graph_capped(maps, anchor, 20, 4, 0, similarity=st.pair_similarity_closed)
    assert len(g.pairs) > len(maps)  # the control: it built something


def test_graph_capped_is_repeatable_for_a_seed_and_the_draw_matters():
    maps, anchor = _world_and_anchor()
    one = lambda seed: pa.graph_capped(maps, anchor, 5, 1, seed, similarity=st.pair_similarity_closed)
    assert one(3) == one(3)
    assert _pairs(one(3)) != _pairs(one(4))


@pytest.mark.parametrize("k", [0, -1, 1.5, True, "3", None, world.MAX_AGENTS + 1])
def test_graph_capped_refuses_a_k_that_is_not_a_whole_number_from_1(k):
    with pytest.raises(PortError, match="k must be a whole number from 1"):
        pa.graph_capped(FOUR, 0, k, 10, 0)


@pytest.mark.parametrize("anchor", [-1, 4, 1.0, True, "0", None])
def test_graph_capped_refuses_an_anchor_that_is_not_an_agent(anchor):
    with pytest.raises(PortError, match="anchor must be a whole number from 0 to 3"):
        pa.graph_capped(FOUR, anchor, 1, 10, 0)


def test_graph_capped_refuses_a_bad_position_at_a_shared_station_by_name():
    """Refused before any pair is weighed, by st.graph's rule and message (Rio Grande's review, 63a3848c), where it was
    _weigh's, naming the pair."""
    bad = [dict(m) for m in FOUR]
    bad[3][6] = complex("nan")
    with pytest.raises(PortError, match=r"^station 6 in agent 3's map is at .*, not a finite position$"):
        pa.graph_capped(bad, 0, 1, 10, 0)


def test_a_tie_in_w_goes_to_the_lower_index():
    """Two stations 2 apart give a spread of exactly 2, and 10 apart exactly 50. Agent 0 ties between 1 and 2 (w 1
    each) and keeps 1; agents 1 and 2 each keep 3 (25 over 1); agent 3 ties between 1 and 2 (25 each) and keeps 1. So
    (0, 2) goes. Ties to the higher index would keep (0, 2) and drop (0, 1)."""
    at = {0: 0j, 1: 2 + 0j, 2: 10 + 0j, 3: 12 + 0j, 4: 20 + 0j, 5: 30 + 0j, 6: 40 + 0j, 7: 50 + 0j}
    tied = [{s: at[s] for s in held} for held in ((0, 1, 2, 3), (0, 1, 4, 5), (2, 3, 6, 7), (4, 5, 6, 7))]
    assert _pairs(pa.graph_capped(tied, 0, 1, 10, 0)) == {(0, 1), (1, 3), (2, 3)}


@pytest.mark.parametrize("held_by", [(0, 1), (3,)], ids=["shared", "one agent's"])
@pytest.mark.parametrize("key", ["a", "\ud800", (1, 2), None], ids=["str", "lone surrogate", "tuple", "none"])
def test_stations_that_cannot_be_put_in_order_are_refused_alike_by_every_builder(key, held_by):
    """A pair's shared stations are kept in sorted order, and the draw walks each map's stations in sorted order, so
    stations of kinds that don't compare (here an int beside another kind) have none. st.graph refuses them up front;
    Rio Grande's review of maps-scale (63a3848c) found graph_capped took the maps when the odd station was one agent's
    alone, and refused them by another message when shared. One rule for every builder now, candidates included."""
    maps = [dict(m) for m in FOUR]
    for a in held_by:
        maps[a][key] = 50 + 0j
    builders = {"st.graph": lambda: st.graph(maps, 0), "graph_capped": lambda: pa.graph_capped(maps, 0, 2, 10, 0),
                "candidates": lambda: pa.candidates(maps, 2, 0)}
    for name, build in builders.items():
        with pytest.raises(PortError, match=r"the maps' stations can't be put in order \((\w+) and (\w+)\)") as refused:
            build()
        assert set(re.search(r"\((\w+) and (\w+)\)", str(refused.value)).groups()) == {"int", type(key).__name__}, name
    assert _pairs(pa.graph_capped(FOUR, 0, 2, 10, 0)) == {(0, 1), (0, 2), (0, 3), (1, 3)}  # control: FOUR is taken


LONE = 9  # a station only agent 3 holds, which no pair shares
NOT_POSITIONS = {"nan": complex("nan"), "inf": complex(0, float("inf")), "string": "1", "none": None,
                 "huge": 10 ** 400, "huge negative": -10 ** 400}


@pytest.mark.parametrize("p", sorted(NOT_POSITIONS))
def test_graph_capped_refuses_a_bad_position_at_a_station_it_never_weighs(p):
    """Rio Grande's review of maps-scale (63a3848c): graph_capped weighs only shared stations, so a bad position at a
    station one agent holds alone passed it, and fits.error crashed on it (LinAlgError, TypeError). It now checks every
    position first, as st.graph does."""
    maps = [dict(m) for m in FOUR]
    maps[3][LONE] = NOT_POSITIONS[p]
    with pytest.raises(PortError, match=r"station 9 in agent 3's map is at .*, not a finite position"):
        pa.graph_capped(maps, 0, 2, 10, 0)
    honest = [dict(m) for m in FOUR]
    honest[3][LONE] = 9 + 9j
    assert _pairs(pa.graph_capped(honest, 0, 2, 10, 0)) == {(0, 1), (0, 2), (0, 3), (1, 3)}  # control


def test_equal_maps_give_one_draw_and_one_graph_whatever_their_key_order():
    """Rio Grande's review of maps-scale (63a3848c): the draw walked each map in its key order, so on world 9480 at 150
    agents the same maps with their keys reversed drew other candidates (m 2) and gave another graph (k 5). The spec's
    decision 1 says a graph is repeatable for a seed; the draw now walks each map's stations in sorted order."""
    maps = _world()
    flipped = [dict(reversed(list(m.items()))) for m in maps]
    assert flipped == list(maps) and [list(m) for m in flipped] != [list(m) for m in maps]  # equal, other order
    assert _drawn(flipped, 2, 0) == _drawn(maps, 2, 0)
    g, h = pa.graph_capped(maps, 0, 5, 2, 0), pa.graph_capped(flipped, 0, 5, 2, 0)
    assert h.agents == g.agents and h.tree == g.tree and _pairs(h) == _pairs(g)
