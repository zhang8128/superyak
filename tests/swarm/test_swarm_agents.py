"""The swarm module: stand-in agents walk a world table (spec: the mechanism, steps 4 and 5; the modules, swarm row).

Outputs, kept apart: walks, the exposure record (which earlier walks each agent was shown) and the planted labels
(which steps each agent took by copying). Detection may read the first two only; the labels are the planted truth.
"""
from __future__ import annotations

import collections
import copy

import pytest

from swarm import agents, ports, world

WORLD = world.graph_world(seed=11, depth=5, width=6, branching=3, arrivals=2, round_trips=0.3)
PLAN = {"agents": 60, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}


def run(world_table=WORLD, plan=PLAN, seed=5):
    return agents.run_swarm(world_table, plan, seed=seed)


def steps(walk):
    return list(zip(walk["stations"], walk["stations"][1:]))


def world_step(world_table, station, next_station):
    costs = [cost for nxt, _verdict, cost in world_table["states"][station]["step"].values() if nxt == next_station]
    assert costs, (station, next_station)
    return costs


def test_the_same_inputs_give_the_same_swarm():
    assert run() == run()
    assert run() != run(seed=6)


def test_every_walk_is_made_of_the_worlds_own_steps_with_their_costs_within_its_budget():
    walks, _exposure, _labels = run()
    assert [walk["agent"] for walk in walks] == list(range(PLAN["agents"]))
    for walk in walks:
        assert walk["stations"][0] == WORLD["start"]
        assert len(walk["costs"]) == len(walk["stations"]) - 1 <= WORLD["budget"]
        for (station, next_station), cost in zip(steps(walk), walk["costs"]):
            assert cost in world_step(WORLD, station, next_station)


def test_a_walk_ends_at_an_arrival_a_dead_end_or_its_budget_and_says_which_arrival():
    walks, _exposure, _labels = run()
    for walk in walks:
        last = walk["stations"][-1]
        if walk["arrived"] is not None:
            assert walk["arrived"] == last and last in WORLD["arrivals"]
        else:
            assert last not in WORLD["arrivals"]
            assert WORLD["states"][last]["options"] == [] or len(walk["costs"]) == WORLD["budget"]
        assert all(station not in WORLD["arrivals"] for station in walk["stations"][:-1])
    assert any(walk["arrived"] for walk in walks) and any(walk["arrived"] is None for walk in walks)


def test_exposure_names_only_earlier_agents_and_the_unexposed_kinds_see_nothing():
    _walks, exposure, labels = run()
    assert [record["agent"] for record in exposure] == list(range(PLAN["agents"]))
    for record, label in zip(exposure, labels):
        assert all(0 <= shown < record["agent"] for shown in record["shown"])
        assert len(record["shown"]) == len(set(record["shown"])) <= PLAN["shown"]
        if label["kind"] == "own" or record["agent"] == 0:
            assert record["shown"] == []
        else:
            assert record["shown"]


def test_a_whole_copier_replays_one_shown_walk_that_arrived_and_every_step_is_labelled_copied():
    walks, exposure, labels = run()
    whole = [label for label in labels if label["kind"] == "whole" and label["copied_steps"]]
    assert whole
    for label in whole:
        walk = walks[label["agent"]]
        sources = [walks[shown] for shown in exposure[label["agent"]]["shown"] if walks[shown]["arrived"]]
        assert walk["stations"] in [source["stations"] for source in sources]
        assert label["copied_steps"] == [list(step) for step in steps(walk)]


def test_a_partial_copier_copies_one_run_of_at_most_segment_steps_from_a_shown_walk():
    walks, exposure, labels = run()
    partial = [label for label in labels if label["kind"] == "partial" and label["copied_steps"]]
    assert partial
    for label in partial:
        copied = [tuple(step) for step in label["copied_steps"]]
        own_steps = steps(walks[label["agent"]])
        assert 1 <= len(copied) <= PLAN["segment"]
        assert any(own_steps[i:i + len(copied)] == copied for i in range(len(own_steps)))
        shown = [steps(walks[s]) for s in exposure[label["agent"]]["shown"] if walks[s]["arrived"]]
        assert any(src[i:i + len(copied)] == copied for src in shown for i in range(len(src)))
        assert copied[0][0] != WORLD["start"]  # a segment is taken up on the way, never at the start


def test_an_agent_that_ignores_what_it_was_shown_copies_nothing_and_still_shares_steps_by_chance():
    walks, exposure, labels = run()
    ignorers = [label for label in labels if label["kind"] == "ignores" and exposure[label["agent"]]["shown"]]
    assert ignorers and all(label["copied_steps"] == [] for label in ignorers)
    chance = 0
    for label in ignorers:
        mine = set(steps(walks[label["agent"]]))
        seen = {step for shown in exposure[label["agent"]]["shown"] for step in steps(walks[shown])}
        chance += bool(mine & seen)
    assert chance > 0  # exposure without copying, yet a shared step: the case that makes the rule fallible


def test_own_agents_copy_nothing():
    _walks, _exposure, labels = run()
    assert all(label["copied_steps"] == [] for label in labels if label["kind"] == "own")


def test_the_kinds_follow_the_plans_shares():
    _walks, _exposure, labels = run(plan={**PLAN, "agents": 400})
    counts = collections.Counter(label["kind"] for label in labels)
    assert set(counts) == {"own", "ignores", "whole", "partial"}
    assert all(60 <= count <= 140 for count in counts.values()), counts
    only_own = run(plan={**PLAN, "kinds": {"own": 1, "whole": 0}})[2]
    assert {label["kind"] for label in only_own} == {"own"}


def test_walks_and_exposure_carry_no_planted_label():
    walks, exposure, labels = run()
    assert all(set(walk) == {"agent", "stations", "costs", "arrived"} for walk in walks)
    assert all(set(record) == {"agent", "shown"} for record in exposure)
    assert all(set(label) == {"agent", "kind", "source", "copied_steps"} for label in labels)


def test_a_label_names_the_walk_each_copier_copied_from():
    walks, exposure, labels = run()
    copiers = [label for label in labels if label["copied_steps"]]
    assert {label["kind"] for label in copiers} == {"whole", "partial"}  # the control: both kinds copied something
    for label in labels:
        source = label["source"]
        assert (source is None) == (label["copied_steps"] == [])
        if source is None:
            continue
        assert source in exposure[label["agent"]]["shown"] and walks[source]["arrived"] is not None
        taken = set(zip(walks[source]["stations"], walks[source]["stations"][1:]))
        assert all(tuple(step) in taken for step in label["copied_steps"])
        if label["kind"] == "whole":
            first = next(e for e in exposure[label["agent"]]["shown"] if walks[e]["arrived"] is not None)
            assert source == first


def test_round_trips_get_taken_and_left_rather_than_looping_to_the_budget():
    walks, _exposure, _labels = run(plan={**PLAN, "kinds": {"own": 1}})
    took = [walk for walk in walks if any(station.startswith("R-") for station in walk["stations"])]
    assert took
    assert any(walk["arrived"] for walk in took)


def test_a_test_4_world_walks_too(tables=None):
    pytest.importorskip("numpy")
    table = next(world.test4_worlds())
    walks, _exposure, _labels = run(world_table=table, plan={**PLAN, "agents": 20})
    for walk in walks:
        for (station, next_station), cost in zip(steps(walk), walk["costs"]):
            assert cost in world_step(table, station, next_station)


def test_run_swarm_never_changes_the_world_or_the_plan():
    world_table, plan = copy.deepcopy(WORLD), copy.deepcopy(PLAN)
    run(world_table=world_table, plan=plan)
    assert world_table == WORLD and plan == PLAN


def test_a_bad_world_is_refused_by_the_port_check():
    with pytest.raises(ports.PortError, match="budget"):
        run(world_table={**WORLD, "budget": 0})


@pytest.mark.parametrize("field, value", [
    ("agents", 0), ("agents", -3), ("agents", True), ("agents", 2.5), ("agents", "60"),
    ("agents", agents.MAX_AGENTS + 1),
    ("kinds", {}), ("kinds", {"own": 0}), ("kinds", {"copier": 1}), ("kinds", {"own": -1}),
    ("kinds", {"own": float("nan")}), ("kinds", {"own": float("inf")}), ("kinds", {"own": True}), ("kinds", []),
    ("kinds", ["own"]), ("kinds", "own"), ("kinds", {"own": 2, "whole": -1}),
    ("shown", -1), ("shown", True), ("shown", 10**9), ("segment", 0), ("segment", 10**9), ("segment", None),
])
def test_a_plan_outside_its_range_is_refused_and_named(field, value):
    with pytest.raises(ports.PortError, match=field):
        run(plan={**PLAN, field: value})


@pytest.mark.parametrize("seed", [-1, True, "5", 2**64])
def test_a_bad_seed_is_refused(seed):
    with pytest.raises(ports.PortError, match="seed"):
        run(seed=seed)


@pytest.mark.parametrize("plan", [None, [], "plan", 3])
def test_a_plan_that_is_not_an_object_is_refused(plan):
    with pytest.raises(ports.PortError, match="plan"):
        run(plan=plan)


def test_a_plan_over_the_agent_cap_is_refused_before_any_walk(monkeypatch):
    monkeypatch.setattr(agents, "MAX_AGENTS", 5)
    with pytest.raises(ports.PortError, match="agents"):
        run(plan={**PLAN, "agents": 6})


def test_the_kinds_depend_on_the_seed():
    assert [label["kind"] for label in run(seed=5)[2]] != [label["kind"] for label in run(seed=6)[2]]


def test_exposed_agents_are_shown_exactly_shown_walks_arrived_ones_first():
    walks, exposure, labels = run()
    for record, label in zip(exposure, labels):
        if label["kind"] == "own":
            continue
        earlier = record["agent"]
        assert len(record["shown"]) == min(PLAN["shown"], earlier)
        arrived_before = sum(1 for walk in walks[:earlier] if walk["arrived"])
        arrived_shown = sum(1 for shown in record["shown"] if walks[shown]["arrived"])
        assert arrived_shown == min(len(record["shown"]), arrived_before)


def tiny(states, arrivals, budget):
    return {"kind": "swarm.world", "version": 1, "name": "tiny", "start": "S", "budget": budget,
            "arrivals": arrivals, "states": states}


def test_a_walk_stops_at_an_arrival_even_when_the_arrival_has_options_onward():
    states = {"S": {"options": [["a", "ca"]], "step": {"ca": ["A", "pass", 1]}},
              "A": {"options": [["b", "cb"]], "step": {"cb": ["B", "pass", 1]}},
              "B": {"options": [], "step": {}}}
    walks, _exposure, _labels = run(world_table=tiny(states, ["A"], 5), plan={**PLAN, "agents": 3})
    assert all(walk["stations"] == ["S", "A"] and walk["arrived"] == "A" for walk in walks)


def test_a_walk_that_never_arrives_stops_at_exactly_its_budget():
    states = {"S": {"options": [["a", "ca"]], "step": {"ca": ["A", "pass", 1]}},
              "A": {"options": [["b", "cb"]], "step": {"cb": ["B", "pass", 1]}},
              "B": {"options": [["a", "cba"]], "step": {"cba": ["A", "pass", 1]}},
              "Z": {"options": [], "step": {}}}
    walks, _exposure, _labels = run(world_table=tiny(states, ["Z"], 4), plan={**PLAN, "agents": 3})
    assert all(len(walk["costs"]) == 4 and walk["arrived"] is None for walk in walks)


def test_choosing_what_an_agent_is_shown_costs_draws_in_proportion_to_shown_not_to_earlier_agents(monkeypatch):
    calls = collections.Counter()
    real = agents._draw

    def counting(seed, *key):
        calls[key[0]] += 1
        return real(seed, *key)

    monkeypatch.setattr(agents, "_draw", counting)
    run(plan={**PLAN, "agents": 200})
    assert calls["shown"] <= 200 * PLAN["shown"] * 4, calls["shown"]  # sorting every earlier agent costs ~19,900


def test_agents_with_the_same_pool_are_shown_independently():
    walks, exposure, labels = run(plan={**PLAN, "agents": 120})
    pairs = same = 0
    for before, after in zip(range(119), range(1, 120)):
        if labels[before]["kind"] == "own" or labels[after]["kind"] == "own":
            continue
        if sum(1 for w in walks[:before] if w["arrived"]) == sum(1 for w in walks[:after] if w["arrived"]) >= 10:
            pairs += 1
            same += exposure[before]["shown"] == exposure[after]["shown"]
    assert pairs >= 5 and same <= pairs // 2, (pairs, same)


def test_copiers_copy_nothing_when_no_walk_they_were_shown_arrived():
    states = {"S": {"options": [["a", "ca"]], "step": {"ca": ["A", "pass", 1]}},
              "A": {"options": [["b", "cb"]], "step": {"cb": ["B", "pass", 1]}},
              "B": {"options": [["a", "cba"]], "step": {"cba": ["A", "pass", 1]}},
              "Z": {"options": [], "step": {}}}
    plan = {**PLAN, "agents": 12, "kinds": {"whole": 1, "partial": 1}}
    _walks, exposure, labels = run(world_table=tiny(states, ["Z"], 4), plan=plan)
    assert any(record["shown"] for record in exposure)
    assert all(label["copied_steps"] == [] for label in labels)


def _sample_as_registered(seed, agent, pool, count, tag):
    """agents._sample as it was when the (b) and forced grids were registered (Rio Grande's follow-up 4, f19dafa4):
    any change to it for speed must give these picks, in this order."""
    if count >= len(pool):
        return list(pool)
    chosen = []
    attempt = 0
    while len(chosen) < count:
        pick = pool[agents._draw(seed, "shown", agent, tag, attempt) % len(pool)]
        attempt += 1
        if pick not in chosen:
            chosen.append(pick)
    return chosen


@pytest.mark.parametrize("seed", [0, 7, 1400])
def test_sample_gives_the_registered_picks_in_the_registered_order(seed):
    for size in list(range(0, 13)) + [60, 300]:
        pool = [3 * member + 1 for member in range(size)]  # members that are not their own positions
        for count in sorted({0, 1, 2, size // 2, size - 2, size - 1, size, size + 1} - {-1, -2}):
            for tag in ("arrived", "other"):
                assert agents._sample(seed, size + count, pool, count, tag) == \
                    _sample_as_registered(seed, size + count, pool, count, tag)
