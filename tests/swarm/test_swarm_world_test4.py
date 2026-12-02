"""Test 4's worlds as the swarm's control (spec, Tests): one route to arrival, so every method must agree."""
from __future__ import annotations

import collections

import pytest

from swarm import ports, world

pytest.importorskip("numpy")  # test 4's world builder draws with numpy


@pytest.fixture(scope="module")
def tables():
    return list(world.test4_worlds())


def test_all_800_test_4_worlds_come_through_as_world_tables(tables):
    assert len(tables) == 800
    for table in tables:
        ports.check_world(table)


def test_each_starts_at_level_0_arrives_at_g_and_costs_one_a_step(tables):
    for table in tables:
        assert table["start"] == "L0"
        assert table["arrivals"] == ["G"]
        costs = {cost for entry in table["states"].values() for _n, _v, cost in entry["step"].values()}
        assert costs == {1}


def test_the_route_counts_are_the_ones_measured_600_with_one_and_200_cycle_worlds_with_four(tables, routes_to):
    counts = collections.Counter((table["name"].split("-")[1], routes_to(table, "G")) for table in tables)
    assert counts == {("cycle", 4): 200, ("contradiction", 1): 200, ("premise", 1): 200, ("repeat", 1): 200}


def test_the_budget_and_the_verdicts_are_each_worlds_own(tables):
    import importlib.util

    spec = importlib.util.spec_from_file_location("_test4_for_test", world.TEST4_WORLDS)
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    originals = source.all_worlds_as_dicts()
    assert [table["budget"] for table in tables] == [original["budget"] for original in originals]
    for table, original in zip(tables, originals):
        for station, entry in original["states"].items():
            verdicts = {content: outcome[1] for content, outcome in entry["step"].items()}
            assert {content: outcome[1] for content, outcome in table["states"][station]["step"].items()} == verdicts
    assert {"pass", "fail"} <= {o[1] for t in tables for e in t["states"].values() for o in e["step"].values()}


def test_a_missing_test_4_file_is_refused_by_name(monkeypatch, tmp_path):
    monkeypatch.setattr(world, "TEST4_WORLDS", tmp_path / "gone.py")
    with pytest.raises(ports.PortError, match="gone.py"):
        list(world.test4_worlds())
