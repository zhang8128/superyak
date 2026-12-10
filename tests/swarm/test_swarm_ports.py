"""The shared contract between swarm modules: the world table and JSON lines (spec: the modules, rules 1 and 4)."""
from __future__ import annotations

import copy
import json
import math

import pytest

from swarm import ports


def small_world():
    """Two routes from S to the arrival A, with different costs, and a dead end D."""
    return {
        "kind": "swarm.world",
        "version": 1,
        "name": "small",
        "start": "S",
        "budget": 10,
        "arrivals": ["A"],
        "states": {
            "S": {"options": [["left", "c-left"], ["right", "c-right"]],
                  "step": {"c-left": ["M", "pass", 1.0], "c-right": ["D", "pass", 2]}},
            "M": {"options": [["on", "c-on"]], "step": {"c-on": ["A", "pass", 0.5]}},
            "D": {"options": [], "step": {}},
            "A": {"options": [], "step": {}},
        },
    }


def test_a_well_formed_world_passes_unchanged():
    world = small_world()
    assert ports.check_world(world) == small_world()


@pytest.mark.parametrize("bad", [None, [], "world", 3, True])
def test_a_world_that_is_not_an_object_is_refused(bad):
    with pytest.raises(ports.PortError, match="world"):
        ports.check_world(bad)


@pytest.mark.parametrize("field, value", [
    ("kind", "swarm.walks"), ("version", 2), ("version", True), ("start", "nowhere"), ("start", 7),
    ("arrivals", []), ("arrivals", ["nowhere"]), ("arrivals", "A"), ("states", {}), ("states", []),
])
def test_a_world_with_a_bad_top_field_is_refused_and_named(field, value):
    world = small_world()
    world[field] = value
    with pytest.raises(ports.PortError, match=field):
        ports.check_world(world)


@pytest.mark.parametrize("budget", [0, -1, True, False, 1.5, "10", None, 10**9, -(10**9)])
def test_a_budget_outside_whole_numbers_from_1_to_a_million_is_refused(budget):
    world = small_world()
    world["budget"] = budget
    with pytest.raises(ports.PortError, match="budget"):
        ports.check_world(world)


@pytest.mark.parametrize("cost", [math.nan, math.inf, -math.inf, -0.5, -1, 10**10, -(10**10), True, "1", None])
def test_a_step_cost_that_is_not_a_finite_number_from_0_to_a_billion_is_refused(cost):
    world = small_world()
    world["states"]["S"]["step"]["c-left"][2] = cost
    with pytest.raises(ports.PortError, match="cost"):
        ports.check_world(world)


@pytest.mark.parametrize("name", ["", "x" * 257, chr(0xD800), 5])
def test_a_station_name_that_is_empty_huge_a_lone_surrogate_or_not_text_is_refused(name):
    world = small_world()
    world["states"][name] = {"options": [], "step": {}}
    with pytest.raises(ports.PortError, match="station"):
        ports.check_world(world)


def test_a_step_to_a_station_the_world_does_not_hold_is_refused():
    world = small_world()
    world["states"]["S"]["step"]["c-left"][0] = "Z"
    with pytest.raises(ports.PortError, match="Z"):
        ports.check_world(world)


def test_an_option_without_a_step_or_a_step_without_an_option_is_refused():
    no_step = small_world()
    del no_step["states"]["S"]["step"]["c-left"]
    with pytest.raises(ports.PortError, match="c-left"):
        ports.check_world(no_step)
    no_option = small_world()
    no_option["states"]["S"]["options"] = [["right", "c-right"]]
    with pytest.raises(ports.PortError, match="c-left"):
        ports.check_world(no_option)


def test_two_options_with_the_same_content_are_refused():
    world = small_world()
    world["states"]["S"]["options"].append(["again", "c-left"])
    with pytest.raises(ports.PortError, match="c-left"):
        ports.check_world(world)


def test_check_world_never_changes_what_it_was_given():
    world = small_world()
    before = copy.deepcopy(world)
    ports.check_world(world)
    assert world == before


def test_json_lines_round_trip(tmp_path):
    path = tmp_path / "walks.jsonl"
    records = [{"agent": 0, "stations": ["S", "M", "A"]}, {"agent": 1, "stations": []}]
    ports.write_jsonl(path, records)
    assert list(ports.read_jsonl(path)) == records


@pytest.mark.parametrize("line", ['{"cost": NaN}', '{"cost": Infinity}', '{"cost": -Infinity}', "[1, 2]", "3",
                                  "not json", '"text"'])
def test_reading_json_lines_refuses_non_finite_numbers_and_non_objects(tmp_path, line):
    path = tmp_path / "bad.jsonl"
    path.write_text(line + "\n", encoding="utf-8")
    with pytest.raises(ports.PortError, match="line 1"):
        list(ports.read_jsonl(path))


def test_writing_json_lines_refuses_a_non_finite_number(tmp_path):
    with pytest.raises(ports.PortError):
        ports.write_jsonl(tmp_path / "out.jsonl", [{"cost": math.nan}])


def test_a_blank_line_in_json_lines_is_skipped(tmp_path):
    path = tmp_path / "gaps.jsonl"
    path.write_text(json.dumps({"a": 1}) + "\n\n" + json.dumps({"a": 2}) + "\n", encoding="utf-8")
    assert list(ports.read_jsonl(path)) == [{"a": 1}, {"a": 2}]


@pytest.mark.parametrize("entry", [None, [], "S", {"options": "c-left", "step": {}}, {"options": [], "step": []}])
def test_a_station_entry_that_is_not_options_and_step_is_refused(entry):
    world = small_world()
    world["states"]["D"] = entry
    with pytest.raises(ports.PortError, match="'D'"):
        ports.check_world(world)


@pytest.mark.parametrize("option", [["only-a-name"], ["left", "c-left", "extra"], [1, "c-left"], ["left", ""], "c-left"])
def test_an_option_that_is_not_a_name_and_a_content_is_refused(option):
    world = small_world()
    world["states"]["S"]["options"][0] = option
    with pytest.raises(ports.PortError, match="option"):
        ports.check_world(world)


@pytest.mark.parametrize("outcome", [["M", "pass"], ["M", "pass", 1.0, "extra"], "M", None])
def test_a_step_outcome_that_is_not_next_verdict_and_cost_is_refused(outcome):
    world = small_world()
    world["states"]["S"]["step"]["c-left"] = outcome
    with pytest.raises(ports.PortError, match="c-left"):
        ports.check_world(world)


@pytest.mark.parametrize("verdict", ["", 5, None, "v" * 257])
def test_a_verdict_that_is_not_short_text_is_refused(verdict):
    world = small_world()
    world["states"]["S"]["step"]["c-left"][1] = verdict
    with pytest.raises(ports.PortError, match="verdict"):
        ports.check_world(world)


def test_a_world_over_the_station_cap_is_refused(monkeypatch):
    monkeypatch.setattr(ports, "MAX_STATIONS", 3)
    with pytest.raises(ports.PortError, match="at most 3 stations"):
        ports.check_world(small_world())


def test_a_station_over_the_option_cap_is_refused(monkeypatch):
    monkeypatch.setattr(ports, "MAX_OPTIONS", 1)
    with pytest.raises(ports.PortError, match="at most 1 options"):
        ports.check_world(small_world())


# The swarm's shared rules have one home here (2026-12-10). The world and the swarm each held their own copy of the
# draw and of the seed cap, and the runner its own NaN refusal with another wording.

@pytest.mark.parametrize("key, value", [((1, "a", 2), 13335118564629491481), ((0,), 6912158355717386040),
                                        ((2**63 - 1, "shown", 3, "x", 0), 1499954723684844872)])
def test_the_one_draw_is_pinned_since_every_committed_world_and_swarm_came_from_it(key, value):
    """Values from the two copies before they were joined (equal in both): a change to the draw changes every
    world and swarm, so it fails here first."""
    assert ports.draw(*key) == value


def test_the_world_and_the_swarm_draw_with_the_one_draw_and_cap_seeds_with_the_one_cap():
    from swarm import agents, world
    assert agents._draw is ports.draw and world._draw is ports.draw
    assert agents.MAX_SEED is ports.MAX_SEED and world.MAX_SEED is ports.MAX_SEED and ports.MAX_SEED == 2**63 - 1


def test_the_shared_rules_are_defined_only_in_ports():
    """In swarm/'s own modules (swarm/maps keeps its own world, whose numpy seeds stop at 2**32 - 1)."""
    import ast
    from pathlib import Path
    package = Path(ports.__file__).resolve().parent
    homes: dict[str, list[str]] = {"draw": [], "_draw": [], "_refuse_constant": [], "MAX_SEED": []}
    for path in sorted(package.glob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            names = [node.name] if isinstance(node, ast.FunctionDef) else \
                [t.id for t in node.targets if isinstance(t, ast.Name)] if isinstance(node, ast.Assign) else []
            for name in names:
                if name in homes:
                    homes[name].append(path.name)
    assert homes == {"draw": ["ports.py"], "_draw": [], "_refuse_constant": ["ports.py"], "MAX_SEED": ["ports.py"]}
