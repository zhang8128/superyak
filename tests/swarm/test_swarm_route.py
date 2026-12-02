"""The route module's plain method: shortest paths by cost over the steps of walks that arrived (spec, step 3 and the
route row). A route, or "unsure" (route None) when the records hold no path from the start to an arrival.
"""
from __future__ import annotations

import signal

import pytest

from swarm import agents, count, ports, route, world


def walk(agent, stations, costs=None, arrived=True):
    return {"agent": agent, "stations": stations, "costs": costs or [1] * (len(stations) - 1),
            "arrived": stations[-1] if arrived else None}


def walks(*specs):
    return [walk(i, *spec) if isinstance(spec, tuple) else walk(i, spec) for i, spec in enumerate(specs)]


def test_the_cheaper_of_two_arrived_routes_is_chosen():
    found = route.shortest(walks((["S", "B", "G"], [5, 5]), (["S", "A", "G"], [1, 1])), "S")
    assert found == {"start": "S", "method": "shortest", "route": ["S", "A", "G"], "cost": 2}


def test_steps_of_different_walks_join_into_a_route_no_walk_took():
    found = route.shortest(walks((["S", "A", "M", "G"], [1, 1, 9]), (["S", "B", "M", "H"], [5, 5, 1])), "S")
    assert found["route"] == ["S", "A", "M", "H"] and found["cost"] == 3


def test_walks_that_did_not_arrive_give_no_steps():
    records = [walk(0, ["S", "Q", "M"], [1, 1], arrived=False), walk(1, ["S", "A", "M", "G"], [5, 5, 1])]
    assert route.shortest(records, "S")["route"] == ["S", "A", "M", "G"]


def test_a_round_trip_never_appears_in_a_route():
    assert route.shortest(walks(["S", "A", "R", "A", "G"]), "S")["route"] == ["S", "A", "G"]


def test_zero_cost_cycles_end():
    def hung(signum, frame):
        raise AssertionError("still searching after 5 s: a zero-cost cycle is being walked again and again")

    previous = signal.signal(signal.SIGALRM, hung)
    signal.setitimer(signal.ITIMER_REAL, 5)
    try:
        found = route.shortest(walks((["S", "A", "S", "G"], [0, 0, 3])), "S")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    assert found["route"] == ["S", "G"] and found["cost"] == 3


def test_equal_costs_prefer_fewer_steps_then_the_least_station_sequence_whatever_the_walk_order():
    fewer = walks((["S", "A", "B", "G"], [1, 0, 1]), (["S", "C", "G"], [1, 1]))
    assert route.shortest(fewer, "S")["route"] == ["S", "C", "G"]
    forward = walks(["S", "B", "G"], ["S", "A", "G"])
    backward = walks(["S", "A", "G"], ["S", "B", "G"])
    assert route.shortest(forward, "S")["route"] == route.shortest(backward, "S")["route"] == ["S", "A", "G"]


def test_a_step_recorded_at_two_costs_counts_at_the_lower_whatever_the_walk_order():
    one = walks((["S", "G"], [9]), (["S", "G"], [4]))
    other = walks((["S", "G"], [4]), (["S", "G"], [9]))
    assert route.shortest(one, "S")["cost"] == route.shortest(other, "S")["cost"] == 4


def test_a_start_that_is_an_arrival_is_its_own_route():
    assert route.shortest(walks(["S", "G"]), "G") == {"start": "G", "method": "shortest", "route": ["G"], "cost": 0}


@pytest.mark.parametrize("records, start", [
    (walks(["S", "A", "G"]), "Z"),                # the start is on no arrived walk
    ([walk(0, ["S", "A"], arrived=False)], "S"),  # nothing arrived
    ([walk(0, ["S", "A"], arrived=False), walk(1, ["B", "G"])], "A"),  # A is only on a walk that did not arrive
    ([], "S"),                                    # no walks
])
def test_a_start_on_no_arrived_walk_is_unsure(records, start):
    assert route.shortest(records, start) == {"start": start, "method": "shortest", "route": None, "cost": None}


def test_every_arrived_walks_end_is_an_arrival_and_the_nearest_wins():
    assert route.shortest(walks(["S", "A", "G"], ["T", "S"]), "T")["route"] == ["T", "S"]  # S: walk 1's arrival
    assert route.shortest(walks(["S", "A", "G"], ["T", "S"]), "A")["route"] == ["A", "G"]


# --- conformance on planted worlds -----------------------------------------------------------------------------------

@pytest.mark.parametrize("seed", range(4))
def test_on_planted_graph_worlds_the_route_is_a_simple_path_of_recorded_steps_no_dearer_than_any_arrived_walk(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.4)
    plan = {"agents": 40, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    records, _exposure, _labels = agents.run_swarm(table, plan, seed=seed)
    arrived = [w for w in records if w["arrived"] is not None]
    assert arrived  # the control: there is something to route over
    found = route.shortest(records, table["start"])
    steps = {}
    for w in arrived:
        for pair, cost in zip(zip(w["stations"], w["stations"][1:]), w["costs"]):
            steps[pair] = min(cost, steps.get(pair, cost))
    path = found["route"]
    assert path[0] == table["start"] and path[-1] in {w["arrived"] for w in arrived}
    assert len(set(path)) == len(path)
    assert found["cost"] == sum(steps[pair] for pair in zip(path, path[1:]))
    for w in arrived:
        erased = count.loop_erase(w["stations"])
        if erased[0] == table["start"]:
            assert found["cost"] <= sum(steps[pair] for pair in zip(erased, erased[1:]))
    for station in {s for w in arrived for s in w["stations"]}:  # each reaches its own walk's arrival, at least
        assert route.shortest(records, station)["route"] is not None


# --- the stage and the ports ----------------------------------------------------------------------------------------

def test_the_stage_reads_walks_and_writes_one_route_record():
    out = route.stage({"walks": walks(["S", "A", "G"])}, {"start": "S"})
    assert set(out) == set(route.PORTS["out"]) == {"route"}
    assert out["route"] == [{"start": "S", "method": "shortest", "route": ["S", "A", "G"], "cost": 2}]
    assert route.PORTS["in"] == ("walks",)


@pytest.mark.parametrize("params, message", [({}, "missing start"), ({"start": "S", "x": 1}, "unknown x")])
def test_the_stage_takes_exactly_a_start(params, message):
    with pytest.raises(ports.PortError, match=message):
        route.stage({"walks": []}, params)


@pytest.mark.parametrize("start", [None, 3, "", "x" * 300, chr(0xD800), ["S"]])
def test_a_start_that_is_not_text_is_refused(start):
    with pytest.raises(ports.PortError, match="start must be text"):
        route.shortest(walks(["S", "G"]), start)


@pytest.mark.parametrize("bad", ["walks", [{"agent": 0, "stations": [], "costs": [], "arrived": None}]])
def test_malformed_walks_are_refused_by_the_port(bad):
    with pytest.raises(ports.PortError, match="walk"):
        route.shortest(bad, "S")


# --- over cells: the same out-port and search, over the kernel's certified routes ------------------------------------------

from swarm import cells  # noqa: E402  (the tests below need the kernel; the plain tests above don't)


def certified(*specs):
    return cells.route_cells(walks(*specs))


def as_walks(routes):
    """The certified routes as arrived walks, so the plain method searches the same graph over_cells does."""
    kept = [r for r in routes if r["certified"]]
    return [{"agent": i, "stations": r["route"], "costs": r["costs"], "arrived": r["route"][-1]}
            for i, r in enumerate(kept)]


def test_over_cells_searches_only_the_certified_routes_steps():
    routes = certified((["S", "A", "M", "G"], [1, 1, 9]), (["S", "B", "M", "H"], [5, 5, 1]))
    found = route.over_cells(routes, "S")
    assert found == {"start": "S", "method": "cells", "route": ["S", "A", "M", "H"], "cost": 3}


def test_a_round_trips_steps_are_not_in_the_cells_graph_so_over_cells_can_be_dearer_than_plain():
    records = walks((["S", "A", "R", "A", "G"], [1, 1, 1, 9]), (["S", "R", "H"], [5, 1]))
    assert route.shortest(records, "S")["route"] == ["S", "A", "R", "H"]  # A -> R lives only in walk 0's round trip
    found = route.over_cells(cells.route_cells(records), "S")
    assert found["route"] == ["S", "R", "H"] and found["cost"] == 6


def test_an_uncertified_route_gives_no_steps():
    routes = certified(["S", "A", "G"])
    routes[0]["certified"] = False
    assert route.over_cells(routes, "S")["route"] is None


@pytest.mark.parametrize("seed", range(4))
def test_on_planted_worlds_routes_rows_and_walks_give_the_same_graph_and_cells_is_never_cheaper_than_plain(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.4)
    plan = {"agents": 40, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    records, _exposure, _labels = agents.run_swarm(table, plan, seed=seed)
    routes = cells.route_cells(records)
    same_graph = as_walks(routes)
    stations = {s for w in records for s in w["stations"]}
    assert len(stations) > 5  # the control: many starts to check
    for start in sorted(stations):
        star = route.over_cells(routes, start)  # read as rows
        plain_there = route.shortest(same_graph, start)
        assert (star["route"], star["cost"]) == (plain_there["route"], plain_there["cost"])
        plain = route.shortest(records, start)
        if star["route"] is not None:
            assert plain["cost"] <= star["cost"]


def test_the_cells_stage_reads_routes_and_writes_one_route_record():
    out = route.CELLS.stage({"routes": certified(["S", "A", "G"])}, {"start": "S"})
    assert out == {"route": [{"start": "S", "method": "cells", "route": ["S", "A", "G"], "cost": 2}]}
    assert route.CELLS.PORTS == {"in": ("routes",), "out": ("route",)} and route.PORTS["out"] == ("route",)


@pytest.mark.parametrize("bad, message", [
    ("routes", "routes must be a list"),
    ([3], "route row 0 must be an object"),
    ([{"route": [], "costs": [], "certified": True}], "route row 0: route must be"),
    ([{"route": ["S", chr(0xD800)], "costs": [1], "certified": True}], "route row 0: route must be"),
    ([{"route": ["S", "G"], "costs": [], "certified": True}], "one cost per step"),
    ([{"route": ["S", "G"], "costs": [float("nan")], "certified": True}], "cost must be finite"),
    ([{"route": ["S", "G"], "costs": [1], "certified": 1}], "certified must be true or false"),
])
def test_malformed_routes_are_refused_by_the_port(bad, message):
    with pytest.raises(ports.PortError, match=message):
        route.over_cells(bad, "S")


@pytest.mark.parametrize("params, message", [({}, "missing start"), ({"start": "S", "x": 1}, "unknown x")])
def test_the_cells_stage_takes_exactly_a_start(params, message):
    with pytest.raises(ports.PortError, match=message):
        route.CELLS.stage({"routes": []}, params)


@pytest.mark.parametrize("start", [None, 3, "", "x" * 300, chr(0xD800), ["S"]])
def test_over_cells_refuses_a_start_that_is_not_text(start):
    with pytest.raises(ports.PortError, match="start must be text"):
        route.over_cells(certified(["S", "G"]), start)
