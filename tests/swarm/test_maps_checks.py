"""The instrument's checks before the maps grid (pre-registration 2026-12-02-maps-glue, "Checks of the instrument"):
zero noise, nesting and memory, as one command. Sparse against dense and the development reproduction are already
recorded (results/2026-12-02-maps-glue-checks/sparse_dense.txt; tests/swarm/test_maps_fits.py).

Seeds here are 9100 and 9101, outside the grid's 6000 to 6019 and development's 3000 to 3304.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from swarm.maps import analysis as an
from swarm.maps import checks
from swarm.maps.world import nested
from swarm.ports import PortError

ROOT = Path(__file__).resolve().parents[2]
ENV = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}


def row(seed=9100, agents=50, errors=None, raised=None):
    errors = None if raised else (errors or {fit: 1e-14 for fit in an.FITS})
    return {"seed": seed, "agents": agents, "noise": 0.0, "evaluated": 30, "errors": errors, "raised": raised}


def test_the_registered_settings_are_the_grids():
    assert (checks.SEEDS, checks.AGENTS) == (an.SEEDS, an.AGENTS)
    assert (checks.ZERO_BOUND, checks.MEMORY_AGENTS, checks.MEMORY_NOISE) == (1e-9, 450, 1e-2)
    assert 3000 <= checks.MEMORY_SEED <= 3304  # a spent development seed: no grid seed at a registered noise


def test_zero_noise_holds_when_every_fit_is_under_the_bound():
    verdict = checks.judge_zero_noise([row(), row(agents=150)])
    assert verdict["holds"] is True and verdict["runs"] == 2 and verdict["failures"] == []


def test_zero_noise_fails_on_an_error_at_the_bound_and_names_it():
    errors = {fit: 1e-14 for fit in an.FITS} | {"A2": 1e-9}
    verdict = checks.judge_zero_noise([row(), row(seed=9101, agents=150, errors=errors)])
    assert verdict["holds"] is False
    assert verdict["failures"] == ["seed 9101, 150 agents: A2's error 1e-09 is not below 1e-09"]


def test_zero_noise_fails_on_a_fit_that_raises_and_names_it():
    verdict = checks.judge_zero_noise([row(raised={"fit": "sync", "reason": "LinAlgError: Singular matrix"})])
    assert verdict["holds"] is False
    assert verdict["failures"] == ["seed 9100, 50 agents: sync raised (LinAlgError: Singular matrix)"]


def test_zero_noise_fails_with_no_runs():
    assert checks.judge_zero_noise([])["holds"] is False


def test_zero_noise_runs_the_grid_at_noise_0_and_holds_on_a_real_world(tmp_path):
    verdict = checks.zero_noise(tmp_path / "zero", seeds=(9100,), agents=(50, 150))
    assert verdict["holds"] is True and verdict["runs"] == 2, verdict
    assert json.loads((tmp_path / "zero" / "run.json").read_text())["noises"] == [0.0]


def test_nesting_holds_for_a_seed_and_its_control_fails():
    verdict = checks.nesting(seeds=(9100,), agents=(150,), noises=(1e-3,))
    assert verdict["holds"] is True and verdict["failures"] == [], verdict
    assert verdict["control_differs"] is True  # another seed's larger world: the comparison can fail


def test_nesting_names_a_station_that_moved(monkeypatch):
    real = checks.nested

    def moved(seed, agents, noise):
        w = real(seed, agents, noise)
        if agents == 150:
            first = next(iter(w.maps[49]))
            w.maps[49][first] += 1e-12  # the last of the 50, so the comparison's range is pinned at its end
        return w

    monkeypatch.setattr(checks, "nested", moved)
    verdict = checks.nesting(seeds=(9100,), agents=(150,), noises=(1e-3,))
    assert verdict["holds"] is False
    assert verdict["failures"] == ["seed 9100, noise 0.001: agent 49's map differs in the 150-agent world"]


def test_memory_completes_under_the_limit_and_reports_the_peak():
    verdict = checks.memory(seed=9100, agents=50, noise=1e-3, limit_mb=2048)
    assert verdict["holds"] is True and verdict["killed"] is None and verdict["returncode"] == 0
    assert 1_000_000 < verdict["peak_bytes"] < 2048 * 2**20 and verdict["limit_mb"] == 2048


def test_memory_fails_when_the_watchdog_kills_the_run():
    verdict = checks.memory(seed=9100, agents=50, noise=1e-3, limit_mb=1)
    assert verdict["holds"] is False and verdict["killed"] == "memory"


def test_the_command_runs_every_check_into_a_new_folder_and_says_whether_all_hold(tmp_path):
    out = tmp_path / "checks"
    done = subprocess.run([sys.executable, "-m", "swarm.maps.checks", "--out-dir", str(out), "--seeds", "9100",
                           "--agents", "50", "--memory-seed", "9100", "--memory-agents", "50"],
                          env=ENV, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    report = json.loads((out / "checks.json").read_text())
    assert set(report) == {"zero_noise", "nesting", "memory", "recorded", "holds"}
    assert report["holds"] is True and "HOLDS" in (out / "report.txt").read_text()
    assert (out / "zero" / "rows.jsonl").exists()


def test_the_command_never_writes_into_an_existing_folder(tmp_path):
    out = tmp_path / "checks"
    out.mkdir()
    done = subprocess.run([sys.executable, "-m", "swarm.maps.checks", "--out-dir", str(out)], env=ENV,
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 1 and "already exists" in done.stderr and list(out.iterdir()) == []


def test_nesting_compares_station_positions_exactly():
    # nesting is a property of the drawing order, so equality is exact; a tolerance could hide a re-draw
    a, b = nested(9100, 50, 1e-3), nested(9100, 150, 1e-3)
    assert all(a.maps[i] == b.maps[i] for i in range(50))
    assert np.array_equal(a.stations, b.stations)


def test_zero_noise_fails_when_the_grid_stops(tmp_path):
    verdict = checks.zero_noise(tmp_path / "zero", seeds=(9100,), agents=(50,), limit_mb=1)
    assert verdict["holds"] is False and verdict["failures"][0].startswith("the grid stopped: seed 9100")


def test_nesting_names_stations_that_moved(monkeypatch):
    import dataclasses
    real = checks.nested

    def moved(seed, agents, noise):
        w = real(seed, agents, noise)
        return dataclasses.replace(w, stations=w.stations + 1e-12) if agents == 150 else w

    monkeypatch.setattr(checks, "nested", moved)
    verdict = checks.nesting(seeds=(9100,), agents=(150,), noises=(1e-3,))
    assert verdict["holds"] is False
    assert verdict["failures"] == ["seed 9100, noise 0.001: the stations differ in the 150-agent world"]


def test_nesting_fails_when_its_control_cannot_fail(monkeypatch):
    real = checks.nested
    monkeypatch.setattr(checks, "nested", lambda seed, agents, noise: real(9100, agents, noise))  # every seed alike
    verdict = checks.nesting(seeds=(9100,), agents=(150,), noises=(1e-3,))
    assert verdict["failures"] == [] and verdict["control_differs"] is False and verdict["holds"] is False


def test_nesting_refuses_to_compare_the_50_agent_world_with_itself():
    with pytest.raises(PortError, match="above 50"):
        checks.nesting(seeds=(9100,), agents=(50,), noises=(1e-3,))


def test_memory_fails_when_the_run_exits_0_with_no_row(monkeypatch):
    monkeypatch.setattr(checks.watchdog, "run_watched", lambda argv, **kwargs: checks.watchdog.Watched(
        returncode=0, peak_bytes=1, killed=None, seconds=0.1, child_peak_bytes=1, child_cpu_seconds=0.1))
    assert checks.memory(seed=9100, agents=50, noise=1e-3)["holds"] is False


def test_the_command_fails_when_only_the_memory_check_fails(tmp_path):
    out = tmp_path / "checks"
    done = subprocess.run([sys.executable, "-m", "swarm.maps.checks", "--out-dir", str(out), "--seeds", "9100",
                           "--agents", "50", "--memory-seed", "9100", "--memory-agents", "20"],
                          env=ENV, capture_output=True, text=True, timeout=300)
    report = json.loads((out / "checks.json").read_text())
    assert (report["zero_noise"]["holds"], report["nesting"]["holds"], report["memory"]["holds"]) == (True, True, False)
    assert done.returncode == 1 and report["holds"] is False and "all: FAILS" in (out / "report.txt").read_text()


def test_memory_fails_when_the_watchdog_reports_a_kill_even_with_a_row_and_exit_0(monkeypatch):
    def watched(argv, **kwargs):  # the Watched contract doesn't tie a kill to the exit code, so neither does the check
        Path(argv[argv.index("--out") + 1]).write_text("{}")
        return checks.watchdog.Watched(returncode=0, peak_bytes=1, killed="time", seconds=0.1, child_peak_bytes=1,
                                       child_cpu_seconds=0.1)

    monkeypatch.setattr(checks.watchdog, "run_watched", watched)
    assert checks.memory(seed=9100, agents=50, noise=1e-3)["holds"] is False


def test_the_memory_check_runs_with_the_grid_s_one_maths_thread(monkeypatch):
    seen = []

    def watched(argv, **kwargs):
        seen.append({name: os.environ.get(name) for name in checks.drive.THREADS})
        Path(argv[argv.index("--out") + 1]).write_text("{}")
        return checks.watchdog.Watched(returncode=0, peak_bytes=1, killed=None, seconds=0.1, child_peak_bytes=1,
                                       child_cpu_seconds=0.1)

    monkeypatch.setattr(checks.watchdog, "run_watched", watched)
    verdict = checks.memory(seed=9100, agents=50, noise=1e-3)
    assert seen == [dict.fromkeys(checks.drive.THREADS, "1")] and verdict["threads"] == seen[0]
