"""The planted graph world (spec: the modules, world row; "Found by the author": test 4's worlds are chains)."""
from __future__ import annotations

import math

import pytest

from swarm import ports, world

PARAMS = dict(depth=4, width=6, branching=3, arrivals=2, round_trips=0.0)


def test_the_same_seed_gives_the_same_world_and_another_seed_another():
    assert world.graph_world(seed=7, **PARAMS) == world.graph_world(seed=7, **PARAMS)
    assert world.graph_world(seed=7, **PARAMS) != world.graph_world(seed=8, **PARAMS)


@pytest.mark.parametrize("seed", range(50))
def test_every_world_passes_the_port_check(seed):
    ports.check_world(world.graph_world(seed=seed, **PARAMS))


@pytest.mark.parametrize("seed", range(50))
def test_every_arrival_has_at_least_two_routes_into_it(seed, routes_to):
    table = world.graph_world(seed=seed, **PARAMS)
    assert len(table["arrivals"]) == 2
    for arrival in table["arrivals"]:
        assert routes_to(table, arrival) >= 2, arrival


def test_step_costs_vary():
    table = world.graph_world(seed=3, **PARAMS)
    costs = {cost for entry in table["states"].values() for _next, _verdict, cost in entry["step"].values()}
    assert len(costs) >= 3


def test_arrivals_end_their_walk_and_other_last_stations_are_dead_ends():
    table = world.graph_world(seed=3, **PARAMS)
    last = [name for name in table["states"] if name.startswith(f"L{PARAMS['depth']}-")]
    assert len(last) == PARAMS["width"]
    assert set(table["arrivals"]) <= set(last)
    for name in last:
        assert table["states"][name]["options"] == []


def test_round_trips_appear_only_when_asked_for():
    none = world.graph_world(seed=3, **PARAMS)
    every = world.graph_world(seed=3, **{**PARAMS, "round_trips": 1.0})

    def round_trips(table):
        found = 0
        for station, entry in table["states"].items():
            for side, _verdict, _cost in entry["step"].values():
                back = [nxt for nxt, _v, _c in table["states"][side]["step"].values()]
                found += back == [station]
        return found

    assert round_trips(none) == 0
    inner = [name for name in every["states"] if not name.startswith(("R-", f"L{PARAMS['depth']}-"))]
    assert round_trips(every) == len(inner)


@pytest.mark.parametrize("name, value", [
    ("depth", 0), ("depth", -1), ("depth", True), ("depth", 2.0), ("depth", "4"), ("depth", 10**6),
    ("width", 0), ("width", 1), ("width", 10**6), ("branching", 0), ("branching", 7), ("branching", None),
    ("arrivals", 0), ("arrivals", 7), ("arrivals", -2),
    ("round_trips", -0.1), ("round_trips", 1.5), ("round_trips", math.nan), ("round_trips", "half"),
    ("round_trips", True), ("round_trips", False),
    ("back_steps", -0.1), ("back_steps", 1.5), ("back_steps", math.nan), ("back_steps", "half"), ("back_steps", True),
    ("seed", True), ("seed", "7"), ("seed", -1), ("seed", 2**64),
])
def test_a_parameter_outside_its_range_is_refused_and_named(name, value):
    params = dict(seed=1, **PARAMS)
    params[name] = value
    with pytest.raises(ports.PortError, match=f"{name} must be"):
        world.graph_world(**params)


def test_a_world_over_the_station_cap_is_refused_before_it_is_built(monkeypatch):
    monkeypatch.setattr(world, "MAX_LAYER_STATIONS", 20)
    with pytest.raises(ports.PortError, match="stations"):
        world.graph_world(seed=1, **PARAMS)


@pytest.mark.parametrize("seed", range(30))
def test_with_one_branch_each_every_station_past_layer_1_still_has_two_ways_in(seed, routes_to):
    params = {**PARAMS, "branching": 1}
    table = world.graph_world(seed=seed, **params)
    ways_in = {name: 0 for name in table["states"]}
    for entry in table["states"].values():
        for next_station, _verdict, _cost in entry["step"].values():
            ways_in[next_station] += 1
    past_first = [name for name in table["states"] if name.startswith("L") and not name.startswith("L1-")]
    assert past_first and all(ways_in[name] >= 2 for name in past_first)
    for arrival in table["arrivals"]:
        assert routes_to(table, arrival) >= 2, arrival


def test_a_one_layer_world_is_refused_because_each_arrival_would_have_one_route():
    with pytest.raises(ports.PortError, match="depth"):
        world.graph_world(seed=1, **{**PARAMS, "depth": 1})


@pytest.mark.parametrize("depth", [2, 4, 9])
def test_the_budget_covers_a_route_that_takes_a_round_trip_at_every_station(depth):
    table = world.graph_world(seed=2, **{**PARAMS, "depth": depth, "round_trips": 1.0})
    assert table["budget"] >= depth + 2 * depth  # depth steps, plus out and back at S and each inner layer


def steps_of(table):
    return {(station, nxt) for station, entry in table["states"].items() for nxt, _v, _c in entry["step"].values()}


def test_another_seed_gives_another_shape_not_only_other_digests():
    assert steps_of(world.graph_world(seed=7, **PARAMS)) != steps_of(world.graph_world(seed=8, **PARAMS))


@pytest.mark.parametrize("branching", [1, 3, 6])
def test_each_inner_station_steps_to_at_least_branching_stations(branching):
    table = world.graph_world(seed=4, **{**PARAMS, "branching": branching})
    inner = [name for name in table["states"] if name.startswith("L") and not name.startswith(f"L{PARAMS['depth']}-")]
    assert all(len(table["states"][name]["options"]) >= branching for name in inner)
    assert any(len(table["states"][name]["options"]) == branching for name in inner)


def test_branching_is_a_floor_because_the_ways_in_rule_adds_steps_above_it():
    """Rio Grande's follow-up 1 (f19dafa4). Two ways into each of a layer's `width` stations force at least 2 x width
    steps into it, so at branching 1 the mean step count to the next layer is at least 2 (measured 2.07 at depth 6,
    width 8, seeds 0-19)."""
    table = world.graph_world(seed=4, depth=6, width=8, branching=1, arrivals=2, round_trips=0.0)
    to_next = []
    for name, entry in table["states"].items():
        if name.startswith("L") and not name.startswith("L6-"):
            following = f"L{int(name[1:name.index('-')]) + 1}-"
            to_next.append(sum(1 for nxt, _v, _c in entry["step"].values() if nxt.startswith(following)))
    assert len(to_next) == 5 * 8 and min(to_next) >= 1
    assert max(to_next) > 1 and sum(to_next) >= 2 * 8 * 5


def test_a_round_trip_share_of_one_half_gives_about_half_the_inner_stations_one():
    table = world.graph_world(seed=5, depth=10, width=20, branching=3, arrivals=2, round_trips=0.5)
    inner = [name for name in table["states"] if not name.startswith(("R-", "L10-"))]
    with_side = [name for name in inner if f"R-{name}" in table["states"]]
    assert 0.35 <= len(with_side) / len(inner) <= 0.65, (len(with_side), len(inner))


# --- back steps: cycles that join routes ------------------------------------------------------------------------

def layer(station):
    return 0 if station == "S" else int(station.split("-")[0][1:])


def back_steps(table):
    return {(here, there) for here, entry in table["states"].items() if not here.startswith("R-")
            for there, _verdict, _cost in entry["step"].values()
            if not there.startswith("R-") and layer(there) < layer(here)}


def test_no_back_steps_by_default_and_the_world_is_unchanged():
    default = world.graph_world(seed=3, **PARAMS)
    assert world.graph_world(seed=3, **PARAMS, back_steps=0.0) == default
    assert back_steps(default) == set() and "-k" not in default["name"]


def test_with_every_back_step_each_inner_layer_station_steps_back_one_layer_once():
    table = world.graph_world(seed=3, **PARAMS, back_steps=1.0)
    inner = [s for s in table["states"] if not s.startswith("R-") and 1 <= layer(s) < PARAMS["depth"]]
    found = back_steps(table)
    assert sorted(here for here, _there in found) == sorted(inner)
    assert all(layer(there) == layer(here) - 1 for here, there in found)
    assert ("L1-0", "S") in found and table["name"].endswith("-k1.0")


def test_about_the_share_asked_for_steps_back():
    table = world.graph_world(seed=5, depth=20, width=20, branching=3, arrivals=2, round_trips=0.0, back_steps=0.5)
    inner = 19 * 20
    assert 0.4 * inner < len(back_steps(table)) < 0.6 * inner


def test_the_world_stage_takes_back_steps():
    out = world.stage({}, {"form": "graph", "seed": 3, **PARAMS, "back_steps": 1.0})
    assert out["world"] == [world.graph_world(seed=3, **PARAMS, back_steps=1.0)]


def test_with_back_steps_the_plain_and_cells_routes_can_differ_and_without_them_they_never_do():
    from swarm import agents, cells, route
    plan = {"agents": 100, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}

    def differ(share):
        count = 0
        for seed in range(20):
            table = world.graph_world(seed=seed, depth=6, width=6, branching=2, arrivals=2, round_trips=0.3,
                                      back_steps=share)
            walks = agents.run_swarm(table, {**plan}, seed=seed)[0]
            plain = route.shortest(walks, "S")
            over = route.over_cells(cells.route_cells(walks), "S")
            count += plain["route"] is not None and plain["route"] != over["route"]
        return count

    assert differ(0.0) == 0
    assert differ(0.3) > 0


@pytest.mark.parametrize("seed", range(4))
def test_on_back_step_worlds_the_kernel_certifies_every_arrived_walk_as_loop_erasure(seed):
    from swarm import agents, cells, count
    table = world.graph_world(seed=seed, depth=6, width=6, branching=2, arrivals=2, round_trips=0.3, back_steps=0.5)
    walks = agents.run_swarm(table, {"agents": 60, "kinds": {"own": 1, "partial": 1}, "shown": 2, "segment": 2},
                             seed=seed)[0]
    rows = cells.route_cells(walks)
    assert any(set(back_steps(table)) & set(zip(w["stations"], w["stations"][1:])) for w in walks)  # back steps taken
    arrived = [w for w in walks if w["arrived"] is not None]
    assert rows and all(r["certified"] for r in rows), [r.get("refusal") for r in rows if not r["certified"]][:3]
    assert [r["route"] for r in rows] == [count.loop_erase(w["stations"]) for w in arrived]
