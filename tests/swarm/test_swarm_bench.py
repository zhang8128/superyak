"""The benchmark (spec, rule 3: every module has a benchmark, time and peak memory as N grows). Each stage runs in a
process of its own under the watchdog, so its exact peak is its own; a bare interpreter's run is the baseline."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from swarm import bench, ports, watchdog

ROOT = Path(__file__).resolve().parents[2]
MB = 1024 * 1024


@pytest.fixture(scope="module")
def rows():
    return bench.run_bench([3, 6])


STAGES = ("world", "swarm", "count", "cells", "route", "route-cells", "score", "later", "score-routes")


def test_each_stage_is_measured_at_each_n_beside_a_baseline(rows):
    measured = [(row["module"], row["agents"]) for row in rows]
    assert measured == [("baseline", 0)] + [(module, n) for n in (3, 6) for module in STAGES]


def test_every_module_the_runner_can_run_has_a_row_at_each_n(rows):
    """Rule 3 says every module: a module added to the runner's table and not to the bench fails here."""
    from swarm import run
    for n in (3, 6):
        assert {row["module"] for row in rows if row["agents"] == n} == set(run.MODULES)


def test_every_row_holds_a_time_and_an_exact_peak(rows):
    for row in rows:
        assert set(row) == {"module", "agents", "cpu_seconds", "peak_bytes", "records"}
        assert 0 < row["cpu_seconds"] < 30
        assert 5 * MB < row["peak_bytes"] < 1024 * MB


def test_a_stage_never_peaks_below_the_bare_interpreter(rows):
    baseline = rows[0]["peak_bytes"]
    assert all(row["peak_bytes"] >= baseline * 0.9 for row in rows[1:])


def test_the_records_column_counts_what_each_stage_wrote(rows):
    by = {(row["module"], row["agents"]): row["records"] for row in rows}
    assert by[("world", 3)] == 1 and by[("swarm", 3)] == 9 and by[("swarm", 6)] == 18
    assert by[("count", 6)] > 0 and by[("baseline", 0)] == 0
    assert 0 < by[("cells", 6)] <= 6  # one route per arrived walk
    assert by[("route", 6)] == 1 and by[("route-cells", 6)] == 1  # one route record each, a route or "unsure"
    assert by[("score", 6)] > 0
    assert by[("later", 3)] == 6 and by[("later", 6)] == 12  # a walk and a group a later agent
    assert by[("score-routes", 6)] == 2  # routed, then holdout


def test_more_than_100_agents_is_refused_on_the_mac_and_points_to_the_pi(monkeypatch):
    monkeypatch.setattr(watchdog, "ON_MAC", True)
    with pytest.raises(ports.PortError, match="Pi"):
        bench.run_bench([10, 101])
    monkeypatch.setattr(watchdog, "ON_MAC", False)
    assert bench.check_agents([10, 1000]) == [10, 1000]  # the Pi takes it


@pytest.mark.parametrize("agents, reason", [
    ([], "non-empty list"), ("3", "non-empty list"), (None, "non-empty list"), ({3: 1}, "non-empty list"),
    ([0], "from 1 to"), ([True], "from 1 to"), ([2.5], "from 1 to"), (["3"], "from 1 to"), ([10**6], "from 1 to"),
    ([3, 3], "each N once"),
])
def test_an_agent_list_outside_its_range_is_refused_by_its_own_check(monkeypatch, agents, reason):
    monkeypatch.setattr(watchdog, "ON_MAC", False)  # the Mac's cap of 100 would refuse some of these first
    with pytest.raises(ports.PortError, match=reason):
        bench.check_agents(agents)


def test_a_stage_that_fails_stops_the_bench_with_the_stage_named(monkeypatch):
    monkeypatch.setattr(bench, "PLAN", {**bench.PLAN, "shown": -1})
    with pytest.raises(ports.PortError, match="stage 1"):
        bench.run_bench([3])


def test_the_command_line_writes_json_lines_and_prints_a_table(tmp_path):
    out = tmp_path / "bench.jsonl"
    done = subprocess.run([sys.executable, "-m", "swarm.bench", "--agents", "3", "--out", str(out)], cwd=ROOT,
                          capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    assert len(list(ports.read_jsonl(out))) == 1 + len(STAGES)
    assert "swarm" in done.stdout and "MB" in done.stdout


@pytest.mark.parametrize("args", [("--agents", "0"), ("--agents", "x"), ("--agents", "3,3")])
def test_the_command_line_refuses_bad_agents_with_a_message(args):
    done = subprocess.run([sys.executable, "-m", "swarm.bench", *args], cwd=ROOT, capture_output=True, text=True,
                          timeout=60)
    assert done.returncode == 2 and "Traceback" not in done.stderr


def test_exactly_100_agents_is_allowed_on_the_mac(monkeypatch):
    monkeypatch.setattr(watchdog, "ON_MAC", True)
    assert bench.check_agents([100]) == [100]


def test_the_kernel_is_built_before_anything_is_measured_so_no_row_holds_a_compile(monkeypatch):
    calls = []
    real = bench._measure

    def recording(argv, what, log):
        calls.append((what, argv))
        return real(argv, what, log)

    monkeypatch.setattr(bench, "_measure", recording)
    rows = bench.run_bench([3])
    first_what, first_argv = calls[0]
    assert "cells._ncat()" in first_argv[-1] and "kernel" in first_what
    assert [row["module"] for row in rows][0] == "baseline"  # the build is not a row
    assert len(calls) == len(rows) + 1
