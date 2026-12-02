"""The cells module: each arrived walk's route, its round trips removed by whiskered 2-cells in ncat's kernel (spec,
step 6 and the cells row). Loop erasure is the other implementation; the kernel must certify the same route.

The kernel refuses a 2-generator with an identity boundary, so the spec's "round trip => identity at s" is built
anchored: e; C => e on the step into the cycle's station, or C; g => g on the step out when the cycle is at the start.
"""
from __future__ import annotations

import pytest

from swarm import agents, cells, count, ports, world


def walk(agent, stations, arrived=True, costs=None):
    return {"agent": agent, "stations": stations, "costs": costs or [1] * (len(stations) - 1),
            "arrived": stations[-1] if arrived else None}


def routes(*station_lists):
    return cells.route_cells([walk(i, s) for i, s in enumerate(station_lists)])


@pytest.mark.parametrize("stations, route", [
    (["S", "A", "G"], ["S", "A", "G"]),                                # no round trip
    (["S", "A", "R", "A", "G"], ["S", "A", "G"]),                      # one, in the middle
    (["S", "R", "S", "A", "G"], ["S", "A", "G"]),                      # one at the start: anchored on the step out
    (["S", "R", "S", "G"], ["S", "G"]),                                # one at the start, then a single step
    (["S", "A", "R", "A", "B", "Q", "B", "G"], ["S", "A", "B", "G"]),  # two in a row
    (["S", "A", "B", "A", "C", "A", "G"], ["S", "A", "G"]),            # two at the same station
    (["S", "A", "B", "C", "B", "A", "G"], ["S", "A", "G"]),            # one inside another
    (["S", "A", "B", "S", "C", "G"], ["S", "C", "G"]),                 # a cycle back through the start
    (["S", "G"], ["S", "G"]),                                          # one step
    (["G"], ["G"]),                                                    # arrived where it began: no steps
])
def test_the_kernel_certifies_the_loop_erased_route(stations, route):
    [row] = routes(stations)
    assert row["certified"] is True, row
    assert row["route"] == route == count.loop_erase(stations)


def test_equal_routes_get_equal_keys_and_different_routes_different_keys():
    rows = routes(["S", "A", "G"], ["S", "A", "R", "A", "G"], ["S", "B", "G"], ["S", "R", "S", "A", "G"])
    keys = [row["key"] for row in rows]
    assert keys[0] == keys[1] == keys[3] != keys[2]


def test_keys_do_not_depend_on_the_order_of_the_walks():
    forward = routes(["S", "A", "G"], ["S", "B", "G"])
    backward = routes(["S", "B", "G"], ["S", "A", "G"])
    assert {tuple(r["route"]): r["key"] for r in forward} == {tuple(r["route"]): r["key"] for r in backward}


def test_costs_are_kept_beside_the_route_the_walks_and_the_erased_routes():
    [row] = cells.route_cells([walk(0, ["S", "A", "R", "A", "G"], costs=[2, 5, 5, 3])])
    assert row["walk_cost"] == 15 and row["route_cost"] == 5 and row["costs"] == [2, 3]


def test_walks_that_did_not_arrive_give_no_route():
    rows = cells.route_cells([walk(0, ["S", "A", "D"], arrived=False), walk(1, ["S", "A", "G"])])
    assert [row["agent"] for row in rows] == [1]


def test_a_row_holds_the_agent_route_key_both_costs_and_whether_the_kernel_certified_it():
    [row] = routes(["S", "A", "G"])
    assert set(row) == {"agent", "route", "key", "costs", "walk_cost", "route_cost", "certified"}
    assert len(row["costs"]) == len(row["route"]) - 1 and sum(row["costs"]) == row["route_cost"]
    assert isinstance(row["key"], str) and len(row["key"]) == 32


def test_no_walks_give_no_routes():
    assert cells.route_cells([]) == []


# --- conformance: the kernel and loop erasure agree on every arrived walk of every world -----------------------------

@pytest.mark.parametrize("seed", range(4))
def test_on_planted_graph_worlds_every_arrived_walk_is_certified_and_equals_loop_erasure(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.6)
    plan = {"agents": 60, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    walks, _exposure, _labels = agents.run_swarm(table, plan, seed=seed)
    rows = cells.route_cells(walks)
    arrived = [w for w in walks if w["arrived"] is not None]
    assert len(rows) == len(arrived) > 0
    assert any(len(w["stations"]) != len(count.loop_erase(w["stations"])) for w in arrived)  # the control: loops occur
    for row, w in zip(rows, arrived):
        assert row["certified"] is True and row["route"] == count.loop_erase(w["stations"])
    by_route = {}
    for row in rows:
        by_route.setdefault(tuple(row["route"]), set()).add(row["key"])
    assert all(len(keys) == 1 for keys in by_route.values())
    assert len({next(iter(keys)) for keys in by_route.values()}) == len(by_route)


def test_on_test_4s_worlds_every_arrived_walk_is_certified():
    pytest.importorskip("numpy")
    plan = {"agents": 10, "kinds": {"own": 1, "whole": 1}, "shown": 2, "segment": 2}
    tables = [t for t in world.test4_worlds() if t["name"].startswith(("test4-cycle", "test4-repeat"))][:40]
    certified = 0
    for table in tables:
        walks, _exposure, _labels = agents.run_swarm(table, plan, seed=2)
        for row in cells.route_cells(walks):
            assert row["certified"] is True
            certified += 1
    assert certified > 0


# --- the stage and the ports ----------------------------------------------------------------------------------------

def test_the_stage_reads_walks_and_writes_routes():
    out = cells.stage({"walks": [walk(0, ["S", "A", "R", "A", "G"])]}, {})
    assert set(out) == set(cells.PORTS["out"]) == {"routes"}
    assert out["routes"][0]["route"] == ["S", "A", "G"]


def test_the_stage_takes_no_params():
    with pytest.raises(ports.PortError, match="x"):
        cells.stage({"walks": []}, {"x": 1})


@pytest.mark.parametrize("bad", [
    "walks", [{"agent": 0, "stations": [], "costs": [], "arrived": None}],
    [{"agent": 0, "stations": ["S", chr(0xD800)], "costs": [1], "arrived": None}],
])
def test_malformed_walks_are_refused_by_the_port(bad):
    with pytest.raises(ports.PortError, match="walk"):
        cells.route_cells(bad)


def test_a_cycle_with_no_step_on_either_side_is_named_uncertified_not_a_crash():
    [row] = routes(["S", "A", "S"])  # arrived back at the start: only a 2-cell into an identity would remove it
    assert row["certified"] is False and row["route"] == ["S"]
    assert "identity" in row["refusal"]


@pytest.mark.parametrize("drop", [0, -1])
def test_a_construction_that_does_not_run_from_walk_to_route_is_caught_by_the_final_check(monkeypatch, drop):
    real = cells._erasures

    def wrong(stations):
        route, erasures = real(stations)
        del erasures[drop]  # the composite then starts at the wrong path (first dropped) or ends at one (last dropped)
        return route, erasures

    monkeypatch.setattr(cells, "_erasures", wrong)
    [row] = routes(["S", "A", "R", "A", "B", "Q", "B", "G"])
    assert row["certified"] is False and "does not run from the walk" in row["refusal"]


def test_the_kernel_is_not_loaded_when_no_walk_arrived(monkeypatch):
    def unloadable():
        raise AssertionError("the kernel was loaded")

    monkeypatch.setattr(cells, "_ncat", unloadable)
    assert cells.route_cells([]) == []
    assert cells.route_cells([walk(0, ["S", "A"], arrived=False)]) == []


def test_a_missing_ncat_is_refused_with_a_message(monkeypatch, tmp_path):
    monkeypatch.setattr(cells, "_loaded", None)
    monkeypatch.setattr(cells, "NCAT", tmp_path / "ncat.py")
    with pytest.raises(ports.PortError, match="ncat is not at"):
        cells.route_cells([walk(0, ["S", "G"])])


def test_a_kernel_refusal_on_one_walk_makes_that_row_uncertified_with_the_kernels_reason(monkeypatch):
    def refuse(self, stations):
        raise cells._ncat().NCatError(-5)

    monkeypatch.setattr(cells._Category, "certify", refuse)
    [row] = routes(["S", "A", "R", "A", "G"])
    assert row["certified"] is False and row["route"] == ["S", "A", "G"]
    assert "loop-free" in row["refusal"]


def test_a_kernel_refusal_while_declaring_the_stations_is_refused_with_a_message(monkeypatch):
    monkeypatch.setattr(cells, "BUDGET_BYTES", 64)
    with pytest.raises(ports.PortError, match="the kernel refused"):
        routes(["S", "A", "G"])
