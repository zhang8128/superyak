"""The swarm's later agents (spec, the score row: "later agents with and without a route"; a share off-road as
holdout). Routed agents follow a route record step by step through the world; a fixed number, drawn, walk their own
frame instead. With no route ("unsure") every agent walks its own frame. Prediction (a) is scored from these walks.
"""
from __future__ import annotations

import pytest

from swarm import agents, ports, route, world


def tiny_world(budget=10):
    def step(*outcomes):
        return {"options": [[f"to {there}", f"go-{there}"] for there, _cost in outcomes],
                "step": {f"go-{there}": [there, "ok", cost] for there, cost in outcomes}}
    return {"kind": "swarm.world", "version": 1, "name": "tiny", "start": "S", "budget": budget,
            "arrivals": ["G"], "states": {
                "S": step(("A", 1), ("B", 4)), "A": step(("G", 2), ("S", 1)), "B": step(("G", 1)),
                "G": {"options": [], "step": {}}}}


def record(stations, start="S", cost=None):
    return {"start": start, "method": "shortest", "route": stations, "cost": cost}


PLAN = {"agents": 10, "holdout": 3}


def later(table=None, rec=None, plan=PLAN, seed=4):
    return agents.run_later(table or tiny_world(), rec if rec is not None else record(["S", "A", "G"], cost=3), plan,
                            seed=seed)


def test_routed_agents_walk_the_route_and_holdout_agents_their_own_frame():
    walks, groups = later()
    assert [g["group"] for g in groups].count("holdout") == 3
    for walk, group in zip(walks, groups):
        if group["group"] == "routed":
            assert group["followed"] is True
            assert walk["stations"] == ["S", "A", "G"] and walk["costs"] == [1, 2] and walk["arrived"] == "G"
        else:
            assert group["followed"] is False


def test_a_holdout_agent_walks_exactly_its_own_frame_whatever_the_route():
    walks, groups = later(table=world.graph_world(seed=2, depth=4, width=4, branching=3, arrivals=2, round_trips=0.3),
                          rec=record(None), plan={"agents": 30, "holdout": 30})
    table = world.graph_world(seed=2, depth=4, width=4, branching=3, arrivals=2, round_trips=0.3)
    found = route.shortest(agents.run_swarm(table, {"agents": 30, "kinds": {"own": 1}, "shown": 0, "segment": 1},
                                            seed=1)[0], table["start"])
    assert found["route"] is not None  # the control: a road the holdout could have taken
    routed_walks, routed_groups = agents.run_later(table, found, {"agents": 30, "holdout": 10}, seed=4)
    held = [i for i, g in enumerate(routed_groups) if g["group"] == "holdout"]
    assert len(held) == 10 and all(routed_walks[i] == walks[i] for i in held)
    assert any(walks[i]["stations"] != found["route"] for i in held)  # their own frames are not the road


def test_holdout_agents_are_drawn_and_the_draw_does_not_depend_on_the_route():
    with_route = [g["group"] for g in later()[1]]
    without = [g["group"] for g in later(rec=record(None))[1]]
    assert with_route == without
    assert with_route != [g["group"] for g in later(seed=5)[1]]


def test_with_no_route_every_agent_walks_its_own_frame_and_none_followed():
    walks, groups = later(rec=record(None))
    assert all(g["followed"] is False for g in groups)
    assert [g["group"] for g in groups].count("routed") == 7
    own = later(plan={"agents": 10, "holdout": 10})[0]
    assert walks == own  # the same frames: being routed with nothing to follow changes nothing


def test_later_frames_are_not_the_swarms_frames_even_with_the_same_seed():
    table = world.graph_world(seed=1, depth=4, width=4, branching=3, arrivals=2, round_trips=0.3)
    swarm_walks = agents.run_swarm(table, {"agents": 30, "kinds": {"own": 1}, "shown": 0, "segment": 1}, seed=4)[0]
    later_walks = agents.run_later(table, record(None), {"agents": 30, "holdout": 30}, seed=4)[0]
    assert [w["stations"] for w in later_walks] != [w["stations"] for w in swarm_walks]


def test_a_route_that_ends_short_of_an_arrival_is_followed_then_the_agent_walks_its_own_frame():
    walks, groups = later(rec=record(["S", "A"]), plan={"agents": 4, "holdout": 0})
    assert all(w["stations"][:2] == ["S", "A"] for w in walks) and all(g["followed"] for g in groups)


def test_a_route_longer_than_the_budget_stops_at_the_budget():
    walks, _groups = later(table=tiny_world(budget=1), plan={"agents": 2, "holdout": 0})
    assert all(w["stations"] == ["S", "A"] and w["arrived"] is None for w in walks)


@pytest.mark.parametrize("rec, message", [
    (record(["A", "G"], start="A"), "the route starts at A, not at the world's start S"),
    (record(["S", "G"]), "the route's step S -> G is not a step of the world"),
    (record(["S", "Q"]), "the route's step S -> Q is not a step of the world"),
])
def test_a_route_the_world_cannot_walk_is_refused(rec, message):
    with pytest.raises(ports.PortError, match=message):
        later(rec=rec)


@pytest.mark.parametrize("rec, message", [
    ("route", "route record must be an object"),
    ({"start": "S", "method": "shortest", "route": [], "cost": None}, "route must be None or a non-empty list"),
    ({"start": "S", "method": "shortest", "route": ["S", 3], "cost": None}, "route must be None or a non-empty list"),
    ({"start": "S", "method": "shortest", "route": ["T", "A"], "cost": 1}, "route must begin at its start"),
    ({"start": 7, "method": "shortest", "route": None, "cost": None}, "start must be text"),
    ({"start": "S", "route": None, "cost": None}, "route record: missing method"),
    ({"start": "S", "method": "shortest", "route": None, "cost": None, "x": 1}, "route record: unknown x"),
])
def test_a_malformed_route_record_is_refused(rec, message):
    with pytest.raises(ports.PortError, match=message):
        later(rec=rec)


@pytest.mark.parametrize("plan, message", [
    ("plan", "plan must be an object"),
    ({"agents": 0, "holdout": 0}, "agents"),
    ({"agents": 3, "holdout": 4}, "holdout"),
    ({"agents": 3, "holdout": -1}, "holdout"),
    ({"agents": 3, "holdout": 1.0}, "holdout"),
    ({"agents": 3}, "later plan: missing holdout"),
    ({"agents": 3, "holdout": 1, "kinds": {}}, "later plan: unknown kinds"),
])
def test_a_malformed_later_plan_is_refused(plan, message):
    with pytest.raises(ports.PortError, match=message):
        later(plan=plan)


# --- conformance: a route the route module made from a swarm is walked at exactly its cost -----------------------------

@pytest.mark.parametrize("seed", range(4))
def test_on_planted_worlds_a_followed_route_arrives_at_exactly_the_routes_cost(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.4)
    plan = {"agents": 40, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    walks = agents.run_swarm(table, plan, seed=seed)[0]
    found = route.shortest(walks, table["start"])
    assert found["route"] is not None  # the control: a route to follow
    later_walks, groups = agents.run_later(table, found, {"agents": 20, "holdout": 5}, seed=seed + 100)
    routed = [w for w, g in zip(later_walks, groups) if g["followed"]]
    assert len(routed) == 15
    for w in routed:
        assert w["stations"] == found["route"] and sum(w["costs"]) == found["cost"] and w["arrived"] is not None


# --- the stage -------------------------------------------------------------------------------------------------------

def test_the_later_stage_reads_a_world_and_a_route_and_writes_later_walks_and_groups():
    out = agents.LATER.stage({"world": [tiny_world()], "route": [record(["S", "A", "G"], cost=3)]},
                             {"plan": PLAN, "seed": 4})
    assert set(out) == set(agents.LATER.PORTS["out"]) == {"later", "groups"}
    assert agents.LATER.PORTS["in"] == ("world", "route")
    assert (out["later"], out["groups"]) == later()
    ports.check_walks(out["later"])


@pytest.mark.parametrize("inputs, message", [
    ({"world": [tiny_world(), tiny_world()], "route": [record(None)]}, "one world"),
    ({"world": [tiny_world()], "route": []}, "one route record"),
])
def test_the_later_stage_takes_one_world_and_one_route_record(inputs, message):
    with pytest.raises(ports.PortError, match=message):
        agents.LATER.stage(inputs, {"plan": PLAN, "seed": 4})


def test_a_malformed_world_is_refused():
    with pytest.raises(ports.PortError, match="states"):
        later(table={**tiny_world(), "states": {}})


def test_the_later_stage_refuses_two_route_records_and_unknown_params():
    with pytest.raises(ports.PortError, match="one route record, got 2"):
        agents.LATER.stage({"world": [tiny_world()], "route": [record(None), record(None)]}, {"plan": PLAN, "seed": 4})
    with pytest.raises(ports.PortError, match="params: unknown x"):
        agents.LATER.stage({"world": [tiny_world()], "route": [record(None)]}, {"plan": PLAN, "seed": 4, "x": 1})
