"""The planted graph world (spec: the modules, world row; "Found by the author": test 4's worlds are chains)."""
from __future__ import annotations

import math

import pytest

from swarm import ports, world

PARAMS = dict(depth=4, width=6, branching=3, arrivals=2, round_trips=0.0)


def routes_to(table, target, cap=100_000):
    """Simple routes from the start to `target`, counted by a depth-first walk that never revisits a station."""
    count, stack = 0, [(table["start"], frozenset([table["start"]]))]
    while stack and count < cap:
        station, seen = stack.pop()
        if station == target:
            count += 1
            continue
        for next_station, _verdict, _cost in table["states"][station]["step"].values():
            if next_station not in seen:
                stack.append((next_station, seen | {next_station}))
    return count


def test_the_same_seed_gives_the_same_world_and_another_seed_another():
    assert world.graph_world(seed=7, **PARAMS) == world.graph_world(seed=7, **PARAMS)
    assert world.graph_world(seed=7, **PARAMS) != world.graph_world(seed=8, **PARAMS)


@pytest.mark.parametrize("seed", range(50))
def test_every_world_passes_the_port_check(seed):
    ports.check_world(world.graph_world(seed=seed, **PARAMS))


@pytest.mark.parametrize("seed", range(50))
def test_every_arrival_has_at_least_two_routes_into_it(seed):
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
def test_with_one_branch_each_every_station_past_layer_1_still_has_two_ways_in(seed):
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


def test_a_round_trip_share_of_one_half_gives_about_half_the_inner_stations_one():
    table = world.graph_world(seed=5, depth=10, width=20, branching=3, arrivals=2, round_trips=0.5)
    inner = [name for name in table["states"] if not name.startswith(("R-", "L10-"))]
    with_side = [name for name in inner if f"R-{name}" in table["states"]]
    assert 0.35 <= len(with_side) / len(inner) <= 0.65, (len(with_side), len(inner))
