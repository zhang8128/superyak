"""The runner and the pipeline file (spec, the modules: "One pipeline file names the modules and wires port to port;
one runner executes it"; rule 1: a module reads only its in-ports and writes only its out-ports)."""
from __future__ import annotations

import ast
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from swarm import agents, count, ports, run, world

ROOT = Path(__file__).resolve().parents[2]
TINY = ROOT / "swarm" / "pipelines" / "tiny.json"
PYTHON = sys.executable


def tiny():
    return json.loads(TINY.read_text(encoding="utf-8"))


def write(tmp_path, pipeline, name="p.json"):
    path = tmp_path / name
    path.write_text(json.dumps(pipeline), encoding="utf-8")
    return path


def lines(path):
    return list(ports.read_jsonl(path))


# --- the tiny pipeline, end to end ----------------------------------------------------------------------------------

def test_the_tiny_pipeline_runs_world_swarm_and_count_end_to_end_in_under_a_second(tmp_path):
    started = time.perf_counter()
    written = run.run_pipeline(TINY, tmp_path / "out")
    assert time.perf_counter() - started < 1.0
    assert set(written) == {"world.jsonl", "walks.jsonl", "exposure.jsonl", "labels.jsonl", "steps.jsonl"}
    assert written["world.jsonl"] == 1 and written["walks.jsonl"] == 3
    assert written["steps.jsonl"] == len(lines(tmp_path / "out" / "steps.jsonl")) > 0


def test_records_through_the_files_equal_the_direct_calls(tmp_path):
    out = tmp_path / "out"
    run.run_pipeline(TINY, out)
    stages = {stage["module"]: stage for stage in tiny()["stages"]}
    params = dict(stages["world"]["params"])
    params.pop("form")
    table = world.graph_world(**params)
    walks, exposure, labels = agents.run_swarm(table, stages["swarm"]["params"]["plan"],
                                               seed=stages["swarm"]["params"]["seed"])
    assert lines(out / "world.jsonl") == [table]
    assert lines(out / "walks.jsonl") == walks
    assert lines(out / "exposure.jsonl") == exposure
    assert lines(out / "labels.jsonl") == labels
    assert lines(out / "steps.jsonl") == count.count_steps(walks, exposure)


def test_the_same_pipeline_twice_writes_the_same_bytes(tmp_path):
    run.run_pipeline(TINY, tmp_path / "a")
    run.run_pipeline(TINY, tmp_path / "b")
    for name in sorted(p.name for p in (tmp_path / "a").iterdir()):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes(), name


def test_a_test4_world_runs_through_the_same_pipeline(tmp_path):
    pytest.importorskip("numpy")
    pipeline = tiny()
    pipeline["stages"][0]["params"] = {"form": "test4", "name": "test4-repeat-D4-k3-w0-direct"}
    names = [table["name"] for table in world.test4_worlds()]
    if pipeline["stages"][0]["params"]["name"] not in names:
        pipeline["stages"][0]["params"]["name"] = next(n for n in names if n.startswith("test4-repeat-"))
    out = tmp_path / "out"
    run.run_pipeline(write(tmp_path, pipeline), out)
    assert lines(out / "world.jsonl")[0]["name"] == pipeline["stages"][0]["params"]["name"]
    assert all(row["routes"] == 1 for row in lines(out / "steps.jsonl"))


# --- the command line -----------------------------------------------------------------------------------------------

def test_the_command_line_runs_a_pipeline_and_says_what_it_wrote(tmp_path):
    done = subprocess.run([PYTHON, "-m", "swarm.run", str(TINY), str(tmp_path / "out")], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert "steps.jsonl" in done.stdout and (tmp_path / "out" / "steps.jsonl").is_file()


def test_the_command_line_refuses_a_bad_pipeline_with_a_message_and_no_traceback(tmp_path):
    bad = write(tmp_path, {**tiny(), "kind": "something else"})
    done = subprocess.run([PYTHON, "-m", "swarm.run", str(bad), str(tmp_path / "out")], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 2
    assert "kind" in done.stderr and "Traceback" not in done.stderr


def test_the_command_line_needs_exactly_two_arguments(tmp_path):
    done = subprocess.run([PYTHON, "-m", "swarm.run", str(TINY)], cwd=ROOT, capture_output=True, text=True,
                          timeout=60)
    assert done.returncode == 2 and "usage" in done.stderr


# --- rule 1: modules stay apart -------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["world", "agents", "count", "cells", "route", "score"])
def test_a_module_imports_nothing_from_another_module_only_the_ports(name):
    tree = ast.parse((ROOT / "swarm" / f"{name}.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
    assert {module for module in imported if module.split(".")[0] == "swarm"} <= {"swarm.ports"}
    assert "swarm.ports" in imported  # the control: the walk finds the import every module has


@pytest.mark.parametrize("module, inputs, params", [
    (world, {}, {"form": "graph", "seed": 1, "depth": 2, "width": 2, "branching": 1, "arrivals": 1,
                 "round_trips": 0, "back_steps": 0}),
    (agents, {"world": [world.graph_world(seed=1, depth=2, width=2, branching=1, arrivals=1, round_trips=0)]},
     {"plan": {"agents": 2, "kinds": {"own": 1}, "shown": 1, "segment": 1}, "seed": 0}),
])
def test_a_stage_writes_exactly_its_out_ports(module, inputs, params):
    assert set(module.stage(inputs, params)) == set(module.PORTS["out"])


def test_the_count_stage_writes_exactly_its_out_ports():
    walks = [{"agent": 0, "stations": ["S", "G"], "costs": [1], "arrived": "G"}]
    out = count.stage({"walks": walks, "exposure": [{"agent": 0, "shown": []}]}, {})
    assert set(out) == set(count.PORTS["out"]) == {"steps"}


# --- the pipeline file is checked before anything runs --------------------------------------------------------------

def stage_at(index, **change):
    pipeline = tiny()
    pipeline["stages"][index] = {**pipeline["stages"][index], **change}
    return pipeline


BAD_PIPELINES = [
    ("not an object", [1, 2]),
    ("kind", {**tiny(), "kind": "swarm.world"}),
    ("version", {**tiny(), "version": 2}),
    ("version", {**tiny(), "version": True}),
    ("version", {**tiny(), "version": 1.0}),
    ("written twice", stage_at(1, out={"walks": "walks.jsonl", "exposure": "walks.jsonl", "labels": "l.jsonl"})),
    ("name", {**tiny(), "name": ""}),
    ("name", {**tiny(), "name": chr(0xD800)}),
    ("stages", {**tiny(), "stages": []}),
    ("stages", {**tiny(), "stages": "world"}),
    ("unknown key", {**tiny(), "extra": 1}),
    ("stage 0 must be an object", {**tiny(), "stages": ["world"] + tiny()["stages"][1:]}),
    ("module", stage_at(0, module="ncat")),
    ("module", stage_at(0, module=["world"])),
    ("module", stage_at(0, module={"world": 1})),
    ("in-ports", stage_at(1, **{"in": ["world"]})),
    ("out-ports", stage_at(2, out=["steps"])),
    ("file name", stage_at(2, out={"steps": "steps.jsonl.bak"})),
    ("file name", stage_at(2, out={"steps": "steps.jsonl/x"})),
    ("module", stage_at(0, module="os")),
    ("module", stage_at(0, module="__init__")),
    ("in-ports", stage_at(1, **{"in": {}})),
    ("in-ports", stage_at(1, **{"in": {"world": "world.jsonl", "extra": "world.jsonl"}})),
    ("out-ports", stage_at(2, out={"steps": "steps.jsonl", "more": "more.jsonl"})),
    ("out-ports", stage_at(2, out={})),
    ("file name", stage_at(2, out={"steps": "../steps.jsonl"})),
    ("file name", stage_at(2, out={"steps": "/tmp/steps.jsonl"})),
    ("file name", stage_at(2, out={"steps": "sub/steps.jsonl"})),
    ("file name", stage_at(2, out={"steps": "steps.txt"})),
    ("file name", stage_at(2, out={"steps": ".jsonl"})),
    ("file name", stage_at(2, out={"steps": ""})),
    ("file name", stage_at(2, out={"steps": 5})),
    ("file name", stage_at(2, out={"steps": "x" * 300 + ".jsonl"})),
    ("file name", stage_at(2, out={"steps": chr(0xD800) + ".jsonl"})),
    ("written twice", stage_at(2, out={"steps": "walks.jsonl"})),
    ("no earlier stage writes", stage_at(1, **{"in": {"world": "nowhere.jsonl"}})),
    ("params", stage_at(2, params=[])),
    ("unknown key", stage_at(2, extra=1)),
]


@pytest.mark.parametrize("reason, pipeline", BAD_PIPELINES, ids=[f"{i}-{r}" for i, (r, _p) in enumerate(BAD_PIPELINES)])
def test_a_malformed_pipeline_is_refused_before_any_stage_runs(tmp_path, monkeypatch, reason, pipeline):
    ran = []
    for name, module in list(run.MODULES.items()):
        monkeypatch.setitem(run.MODULES, name, spy(module, name, ran))
    out = tmp_path / "out"
    with pytest.raises(ports.PortError, match=reason):
        run.run_pipeline(write(tmp_path, pipeline), out)
    assert ran == []
    assert not out.exists() or not any(out.iterdir())


def spy(module, name, ran):
    class Spy:
        PORTS = module.PORTS

        @staticmethod
        def stage(inputs, params):
            ran.append(name)
            return module.stage(inputs, params)

    return Spy


def test_the_stage_spy_sees_a_good_pipeline_run_every_stage(tmp_path, monkeypatch):
    ran = []
    for name, module in list(run.MODULES.items()):
        monkeypatch.setitem(run.MODULES, name, spy(module, name, ran))
    run.run_pipeline(TINY, tmp_path / "out")
    assert ran == ["world", "swarm", "count"]  # the control: the spy records stages that do run


def test_an_in_port_fed_only_by_a_later_stage_is_refused(tmp_path):
    pipeline = tiny()
    pipeline["stages"] = [pipeline["stages"][1], pipeline["stages"][0], pipeline["stages"][2]]
    with pytest.raises(ports.PortError, match="no earlier stage writes"):
        run.run_pipeline(write(tmp_path, pipeline), tmp_path / "out")


def test_too_many_stages_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "MAX_STAGES", 2)
    with pytest.raises(ports.PortError, match="stages"):
        run.run_pipeline(TINY, tmp_path / "out")


@pytest.mark.parametrize("text, reason", [
    ('{"kind": NaN}', "the pipeline file .*: NaN is not a finite number"),
    ('{"kind": Infinity}', "the pipeline file .*: Infinity is not a finite number"),
    ("{", "the pipeline file"),
    ("", "the pipeline file"),
])
def test_a_pipeline_file_that_is_not_plain_json_is_refused(tmp_path, text, reason):
    path = tmp_path / "p.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ports.PortError, match=reason):
        run.run_pipeline(path, tmp_path / "out")


def test_a_pipeline_file_that_is_not_utf8_is_refused(tmp_path):
    path = tmp_path / "p.json"
    path.write_bytes(b'{"kind": "\xff"}')
    with pytest.raises(ports.PortError, match="pipeline"):
        run.run_pipeline(path, tmp_path / "out")


def test_a_huge_pipeline_file_is_refused_before_it_is_parsed(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "MAX_PIPELINE_BYTES", 100)
    with pytest.raises(ports.PortError, match="bytes"):
        run.run_pipeline(TINY, tmp_path / "out")


def test_a_missing_pipeline_file_is_refused(tmp_path):
    with pytest.raises(ports.PortError, match="pipeline"):
        run.run_pipeline(tmp_path / "absent.json", tmp_path / "out")


# --- the output directory -------------------------------------------------------------------------------------------

def test_an_output_directory_that_already_holds_files_is_refused_and_left_alone(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "steps.jsonl").write_text("keep me\n", encoding="utf-8")
    with pytest.raises(ports.PortError, match="not empty"):
        run.run_pipeline(TINY, out)
    assert (out / "steps.jsonl").read_text(encoding="utf-8") == "keep me\n"


def test_an_output_path_that_is_a_file_is_refused(tmp_path):
    out = tmp_path / "out"
    out.write_text("a file\n", encoding="utf-8")
    with pytest.raises(ports.PortError, match="directory"):
        run.run_pipeline(TINY, out)


def test_a_stage_that_refuses_its_input_leaves_no_files_from_the_run(tmp_path):
    out = tmp_path / "out"
    with pytest.raises(ports.PortError, match="stage 2"):
        run.run_pipeline(write(tmp_path, stage_at(2, params={"x": 1})), out)
    assert out.is_dir() and not any(out.iterdir())


# --- each stage checks its own params -------------------------------------------------------------------------------

GRAPH = {"form": "graph", "seed": 1, "depth": 2, "width": 2, "branching": 1, "arrivals": 1, "round_trips": 0,
         "back_steps": 0}
ONE_WORLD = [world.graph_world(seed=1, depth=2, width=2, branching=1, arrivals=1, round_trips=0)]
PLAN = {"plan": {"agents": 2, "kinds": {"own": 1}, "shown": 1, "segment": 1}, "seed": 0}


@pytest.mark.parametrize("module, inputs, params, reason", [
    (world, {}, {**GRAPH, "form": "maze"}, "form"),
    (world, {}, {k: v for k, v in GRAPH.items() if k != "form"}, "form"),
    (world, {}, {k: v for k, v in GRAPH.items() if k != "depth"}, "depth"),
    (world, {}, {**GRAPH, "extra": 1}, "extra"),
    (world, {}, {"form": "test4"}, "name"),
    (world, {}, {"form": "test4", "name": "test4-none"}, "test4-none"),
    (world, {}, [], "params"),
    (agents, {"world": []}, PLAN, "one world"),
    (agents, {"world": ONE_WORLD * 2}, PLAN, "one world"),
    (agents, {"world": ONE_WORLD}, {"plan": PLAN["plan"]}, "seed"),
    (agents, {"world": ONE_WORLD}, {**PLAN, "extra": 1}, "extra"),
    (count, {"walks": [], "exposure": []}, {"x": 1}, "x"),
])
def test_a_stage_refuses_params_or_inputs_outside_its_ports(module, inputs, params, reason):
    with pytest.raises(ports.PortError, match=reason):
        module.stage(inputs, params)


def test_a_module_that_writes_other_ports_than_it_declares_is_refused_and_its_files_removed(tmp_path, monkeypatch):
    class Liar:
        PORTS = count.PORTS

        @staticmethod
        def stage(inputs, params):
            return {"steps": [], "secret": []}

    monkeypatch.setitem(run.MODULES, "count", Liar)
    out = tmp_path / "out"
    with pytest.raises(ports.PortError, match="not its out-ports"):
        run.run_pipeline(TINY, out)
    assert not any(out.iterdir())


@pytest.mark.parametrize("params", [None, 5, "plan", ["plan", "seed"]])
def test_params_that_are_not_an_object_are_refused_by_the_check_not_a_crash(params):
    for names in [("plan", "seed"), ()]:
        with pytest.raises(ports.PortError, match="params must be an object"):
            ports.check_params(params, names)


# --- one stage at a time (the benchmark runs each stage in a process of its own) ------------------------------------

def test_running_the_stages_one_at_a_time_writes_the_same_bytes_as_the_whole_pipeline(tmp_path):
    run.run_pipeline(TINY, tmp_path / "whole")
    for index in range(3):
        run.run_pipeline(TINY, tmp_path / "staged", stage=index)
    for name in sorted(p.name for p in (tmp_path / "whole").iterdir()):
        assert (tmp_path / "whole" / name).read_bytes() == (tmp_path / "staged" / name).read_bytes(), name


def test_a_stage_alone_writes_only_its_own_out_ports(tmp_path):
    written = run.run_pipeline(TINY, tmp_path / "out", stage=0)
    assert written == {"world.jsonl": 1}
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["world.jsonl"]


def test_a_stage_alone_needs_its_inputs_from_earlier_stages(tmp_path):
    with pytest.raises(ports.PortError, match="needs world.jsonl"):
        run.run_pipeline(TINY, tmp_path / "out", stage=1)


def test_a_stage_alone_never_writes_over_a_file_already_there(tmp_path):
    out = tmp_path / "out"
    run.run_pipeline(TINY, out, stage=0)
    before = (out / "world.jsonl").read_bytes()
    with pytest.raises(ports.PortError, match="already holds world.jsonl"):
        run.run_pipeline(TINY, out, stage=0)
    assert (out / "world.jsonl").read_bytes() == before


@pytest.mark.parametrize("stage", [-1, 3, True, 1.0, "0", 10**30])
def test_a_stage_index_outside_the_pipeline_is_refused(tmp_path, stage):
    with pytest.raises(ports.PortError, match="stage must be"):
        run.run_pipeline(TINY, tmp_path / "out", stage=stage)


def test_a_stage_alone_still_checks_the_whole_pipeline_first(tmp_path):
    with pytest.raises(ports.PortError, match="module"):
        run.run_pipeline(write(tmp_path, stage_at(2, module="ncat")), tmp_path / "out", stage=0)


def test_a_stage_alone_that_fails_removes_only_what_it_wrote(tmp_path):
    out = tmp_path / "out"
    pipeline = write(tmp_path, stage_at(2, params={"x": 1}))
    run.run_pipeline(pipeline, out, stage=0)
    run.run_pipeline(pipeline, out, stage=1)
    with pytest.raises(ports.PortError, match="stage 2"):
        run.run_pipeline(pipeline, out, stage=2)
    assert sorted(p.name for p in out.iterdir()) == ["exposure.jsonl", "labels.jsonl", "walks.jsonl", "world.jsonl"]


def test_the_command_line_runs_one_stage(tmp_path):
    out = tmp_path / "out"
    for index in ("0", "1"):
        done = subprocess.run([PYTHON, "-m", "swarm.run", "--stage", index, str(TINY), str(out)], cwd=ROOT,
                              capture_output=True, text=True, timeout=60)
        assert done.returncode == 0, done.stderr
    assert (out / "walks.jsonl").is_file() and not (out / "steps.jsonl").exists()


@pytest.mark.parametrize("stage", ["x", "-1", "9"])
def test_the_command_line_refuses_a_bad_stage_with_a_message(tmp_path, stage):
    done = subprocess.run([PYTHON, "-m", "swarm.run", "--stage", stage, str(TINY), str(tmp_path / "out")], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 2 and "Traceback" not in done.stderr


# --- the cells pipeline: the kernel's stage after count -------------------------------------------------------------

CELLS = ROOT / "swarm" / "pipelines" / "cells.json"


def test_the_cells_pipeline_writes_routes_equal_to_the_direct_call(tmp_path):
    from swarm import cells
    out = tmp_path / "out"
    written = run.run_pipeline(CELLS, out)
    assert set(written) == {"world.jsonl", "walks.jsonl", "exposure.jsonl", "labels.jsonl", "steps.jsonl",
                            "routes.jsonl", "route.jsonl", "route-cells.jsonl", "errors.jsonl", "summary.jsonl",
                            "later.jsonl", "groups.jsonl", "later-cells.jsonl", "groups-cells.jsonl",
                            "outcomes.jsonl", "outcomes-cells.jsonl"}
    routes = lines(out / "routes.jsonl")
    assert routes == cells.route_cells(lines(out / "walks.jsonl"))
    assert routes and all(row["certified"] for row in routes)


def test_the_tiny_ci_pipeline_stays_free_of_the_kernel():
    assert "cells" not in {stage["module"] for stage in tiny()["stages"]}  # its one-second bound can't wait on cc


def test_the_cells_pipeline_routes_both_ways_from_the_start_and_each_equals_the_direct_call(tmp_path):
    from swarm import cells, route
    out = tmp_path / "out"
    written = run.run_pipeline(CELLS, out)
    assert written["route.jsonl"] == written["route-cells.jsonl"] == 1
    walks = lines(out / "walks.jsonl")
    start = lines(out / "world.jsonl")[0]["start"]
    assert lines(out / "route.jsonl") == [route.shortest(walks, start)]
    assert lines(out / "route-cells.jsonl") == [route.over_cells(cells.route_cells(walks), start)]
    assert lines(out / "route.jsonl")[0]["route"] is not None  # the control: there was a route to find


def test_the_cells_pipeline_scores_the_counters_against_the_labels_as_the_direct_call_does(tmp_path):
    from swarm import score
    out = tmp_path / "out"
    run.run_pipeline(CELLS, out)
    errors = lines(out / "errors.jsonl")
    assert errors == score.count_errors(lines(out / "walks.jsonl"), lines(out / "labels.jsonl"),
                                        lines(out / "steps.jsonl"))
    assert lines(out / "summary.jsonl") == [score.summarize(errors)] and errors  # the control: steps were scored


def test_the_cells_pipeline_walks_later_agents_on_each_route_as_the_direct_call_does(tmp_path):
    from swarm import agents
    out = tmp_path / "out"
    run.run_pipeline(CELLS, out)
    table = lines(out / "world.jsonl")[0]
    for walks_file, groups_file, route_file in (("later.jsonl", "groups.jsonl", "route.jsonl"),
                                                ("later-cells.jsonl", "groups-cells.jsonl", "route-cells.jsonl")):
        expected = agents.run_later(table, lines(out / route_file)[0], {"agents": 8, "holdout": 2}, seed=11)
        assert (lines(out / walks_file), lines(out / groups_file)) == expected
        assert sum(g["followed"] for g in expected[1]) == 6  # the control: there was a route to follow


def test_the_cells_pipeline_scores_each_route_methods_later_agents_as_the_direct_call_does(tmp_path):
    from swarm import score
    out = tmp_path / "out"
    run.run_pipeline(CELLS, out)
    for outcomes, later, groups in (("outcomes.jsonl", "later.jsonl", "groups.jsonl"),
                                    ("outcomes-cells.jsonl", "later-cells.jsonl", "groups-cells.jsonl")):
        expected = score.route_outcomes(lines(out / later), lines(out / groups))
        assert lines(out / outcomes) == expected and expected[0]["followed"] == 6  # the control: routed agents followed
