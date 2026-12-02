"""The maps run driver: one row per run, failures included, each run in a process of its own under the watchdog.

Seeds here are 9100 and 9101: never the grid's reserved 6000 to 6019, nor development's 3000 to 3304. Errors are
compared only with values computed on the machine running the tests, never with numbers recorded elsewhere.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from swarm import stamp
from swarm.maps import analysis as an
from swarm.maps import drive, fits
from swarm.maps import stages as st
from swarm.maps.world import nested
from swarm.ports import MAX_TEXT, PortError

ROOT = Path(__file__).resolve().parents[2]
ENV = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}


def checked(row):
    """The analysis's own check of one row. It refuses a seed outside the grid, and these seeds are outside it on
    purpose, so only the seed is swapped for the check."""
    an._check_row(0, {**row, "seed": an.SEEDS[0]})


def test_the_test_seeds_are_neither_reserved_nor_spent():
    for seed in (9100, 9101):
        assert seed not in an.SEEDS and not 3000 <= seed <= 3304


def test_a_row_has_the_analysis_keys_and_passes_its_row_check():
    row = drive.run(9100, 50, 1e-3)
    assert tuple(row) == an.KEYS
    checked(row)
    assert row["raised"] is None and set(row["errors"]) == set(an.FITS)


def test_a_rows_errors_are_the_registered_fits_on_the_50_agent_worlds_anchor_and_placed_agents():
    # "Anchor and evaluated agents": both come from the 50-agent world and are used again at 150 and 450 agents
    seed, agents, noise = 9100, 150, 1e-2
    small = nested(seed, 50, noise)
    anchor = fits.anchor(small.maps)
    placed = list(st.graph(small.maps, anchor).agents)
    world = nested(seed, agents, noise)
    g = st.graph(world.maps, anchor)
    row = drive.run(seed, agents, noise)
    assert row["evaluated"] == len(placed)
    for name in an.FITS:
        z, w = fits.frames(g, name)
        assert row["errors"][name] == fits.error(world, g, z, w, placed)


@pytest.mark.parametrize("seed", [9100, 9101])
def test_a_seed_has_one_evaluated_count_at_every_agent_count_and_noise(seed):
    counts = {drive.run(seed, agents, noise)["evaluated"] for agents in (50, 150) for noise in an.NOISES}
    assert len(counts) == 1


def test_a_fit_that_raises_gives_a_row_naming_it_with_no_errors(monkeypatch):
    real = fits.frames

    def frames(g, name):
        if name == "A2":
            raise np.linalg.LinAlgError("Singular matrix")
        return real(g, name)

    monkeypatch.setattr(drive.fits, "frames", frames)
    row = drive.run(9100, 50, 1e-3)
    assert row["errors"] is None and row["raised"] == {"fit": "A2", "reason": "LinAlgError: Singular matrix"}
    checked(row)


def test_a_reason_too_long_for_the_analysis_is_cut_to_its_limit(monkeypatch):
    def frames(g, name):
        raise ValueError("x" * 5000)

    monkeypatch.setattr(drive.fits, "frames", frames)
    row = drive.run(9100, 50, 1e-3)
    assert row["raised"]["fit"] == "chain" and len(row["raised"]["reason"]) == MAX_TEXT
    checked(row)


def test_a_failure_outside_every_fit_is_raised_never_made_a_row(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("the world could not be drawn")

    monkeypatch.setattr(drive, "nested", broken)
    with pytest.raises(RuntimeError, match="could not be drawn"):
        drive.run(9100, 50, 1e-3)


def test_the_command_line_writes_the_same_row_as_the_function(tmp_path):
    out = tmp_path / "row.json"
    subprocess.run([sys.executable, "-m", "swarm.maps.drive", "one", "9101", "50", "0.001", "--out", str(out)],
                   check=True, env=ENV, capture_output=True)
    assert json.loads(out.read_text()) == drive.run(9101, 50, 1e-3)


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_the_grid_writes_one_row_per_run_in_order_as_each_ends(tmp_path):
    out = tmp_path / "grid"
    rows = drive.grid(out, seeds=(9100, 9101), agents=(50,), noises=(1e-3, 1e-2))
    assert lines(out / "rows.jsonl") == rows
    assert [(r["seed"], r["agents"], r["noise"]) for r in rows] == [(9100, 50, 1e-3), (9100, 50, 1e-2),
                                                                     (9101, 50, 1e-3), (9101, 50, 1e-2)]
    assert rows[0] == drive.run(9100, 50, 1e-3)


def test_the_grid_stamps_its_settings_and_the_code_it_ran(tmp_path):
    out = tmp_path / "grid"
    drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,), limit_mb=900, timeout=600.0)
    assert json.loads((out / "run.json").read_text()) == {
        "registered": "2026-12-02-maps-glue-preregistration.md", "seeds": [9100], "agents": [50], "noises": [1e-3],
        "limit_mb": 900, "timeout": 600.0, "threads": dict.fromkeys(drive.THREADS, "1"), "versions": drive.versions(),
        **stamp.code(ROOT / "swarm")}


def test_uncommitted_code_is_refused_on_the_registered_seeds_before_any_run(tmp_path, monkeypatch):
    def no_run(*args, **kwargs):
        raise AssertionError("no run may start: it would spend a registered seed")

    monkeypatch.setattr(drive.watchdog, "run_watched", no_run)
    monkeypatch.setattr(drive, "code", lambda: {"commit": "abc", "dirty": True})
    out = tmp_path / "grid"
    with pytest.raises(PortError, match="uncommitted"):
        drive.grid(out, seeds=(9100, an.SEEDS[0]), agents=(50,), noises=(1e-3,))
    assert not out.exists()


def test_uncommitted_code_is_recorded_on_other_seeds(tmp_path, monkeypatch):
    monkeypatch.setattr(drive, "code", lambda: {"commit": "abc", "dirty": True})
    out = tmp_path / "grid"
    drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert json.loads((out / "run.json").read_text())["dirty"] is True


def test_each_runs_watchdog_numbers_go_beside_the_rows(tmp_path):
    out = tmp_path / "grid"
    drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3, 1e-2))
    costs = lines(out / "costs.jsonl")
    assert [(c["seed"], c["agents"], c["noise"]) for c in costs] == [(9100, 50, 1e-3), (9100, 50, 1e-2)]
    for c in costs:
        assert set(c) == {"seed", "agents", "noise", "returncode", "killed", "seconds", "peak_bytes", "cpu_seconds"}
        assert c["returncode"] == 0 and c["killed"] is None
        assert c["peak_bytes"] > 1_000_000 and c["cpu_seconds"] > 0 and c["seconds"] > 0


def test_a_run_the_watchdog_kills_stops_the_grid_names_the_run_and_keeps_its_numbers(tmp_path):
    out = tmp_path / "grid"
    with pytest.raises(drive.Stopped, match="seed 9100, 50 agents, noise 0.001: killed by the watchdog for memory"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,), limit_mb=1)
    assert (out / "rows.jsonl").read_text() == ""
    [cost] = lines(out / "costs.jsonl")
    assert cost["killed"] == "memory" and cost["peak_bytes"] > 1_000_000


def test_a_run_that_fails_outside_every_fit_stops_the_grid_and_keeps_the_rows_and_its_log(tmp_path):
    out = tmp_path / "grid"
    with pytest.raises(drive.Stopped, match=r"seed 9100, 50 agents, noise -1\.0: exited 1"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3, -1.0))
    assert [(r["seed"], r["noise"]) for r in lines(out / "rows.jsonl")] == [(9100, 1e-3)]
    assert [c["returncode"] for c in lines(out / "costs.jsonl")] == [0, 1]
    assert "noise" in (out / "stopped.log").read_text()


def test_the_grid_never_writes_into_an_existing_folder(tmp_path):
    out = tmp_path / "grid"
    out.mkdir()
    (out / "kept").write_text("kept\n")
    with pytest.raises(PortError, match="already exists"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert [p.name for p in out.iterdir()] == ["kept"] and (out / "kept").read_text() == "kept\n"


def test_the_command_line_runs_a_grid_into_a_new_folder(tmp_path):
    out = tmp_path / "grid"
    done = subprocess.run([sys.executable, "-m", "swarm.maps.drive", "grid", "--out-dir", str(out), "--seeds", "9100",
                           "--agents", "50"], env=ENV, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    assert len(lines(out / "rows.jsonl")) == len(an.NOISES) == len(lines(out / "costs.jsonl"))


def test_the_registered_grid_is_the_analysis_grid():
    assert (drive.SEEDS, drive.AGENTS, drive.NOISES) == (an.SEEDS, an.AGENTS, an.NOISES)


def test_each_row_is_on_disk_before_the_next_run_starts(tmp_path, monkeypatch):
    # so a grid process killed mid-grid (a Pi restart) keeps the rows of every run that ended
    out, seen, real = tmp_path / "grid", [], drive.watchdog.run_watched

    def watched(*args, **kwargs):
        seen.append(tuple(len((out / name).read_text().splitlines()) for name in ("rows.jsonl", "costs.jsonl")))
        return real(*args, **kwargs)

    monkeypatch.setattr(drive.watchdog, "run_watched", watched)
    drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3, 1e-2, 1e-4))
    assert seen == [(0, 0), (1, 1), (2, 2)]


def test_the_grid_runs_every_seed_when_agents_and_noises_come_as_one_shot_iterators(tmp_path):
    rows = drive.grid(tmp_path / "grid", seeds=iter((9100, 9101)), agents=iter((50,)), noises=iter((1e-3,)))
    assert [r["seed"] for r in rows] == [9100, 9101]


def test_fewer_agents_than_the_50_agent_world_is_refused_never_blamed_on_a_fit():
    with pytest.raises(PortError, match="at least 50"):
        drive.run(9100, 20, 1e-3)


def test_an_evaluated_agent_the_larger_world_does_not_place_stops_the_run_never_blamed_on_a_fit(monkeypatch):
    # the pre-registration says it can't happen ("every evaluated agent is still placed"); if it does, it is the
    # instrument's failure, so it must not become a fit's row and an exclusion
    from dataclasses import replace
    real = st.graph
    small = nested(9100, 50, 1e-3)
    dropped = max(real(small.maps, fits.anchor(small.maps)).agents)  # an evaluated agent

    def graph(maps, anchor):
        g = real(maps, anchor)
        return g if len(maps) == 50 else replace(g, agents=tuple(a for a in g.agents if a != dropped))

    monkeypatch.setattr(drive.st, "graph", graph)
    with pytest.raises(PortError, match="not placed in the 150-agent world"):
        drive.run(9100, 150, 1e-3)


@pytest.mark.parametrize("empty", ["seeds", "agents", "noises"])
def test_an_empty_grid_is_refused_never_written_as_no_rows(tmp_path, empty):
    out = tmp_path / "grid"
    with pytest.raises(PortError, match=f"no {empty}"):
        drive.grid(out, **{"seeds": (9100,), "agents": (50,), "noises": (1e-3,), empty: ()})
    assert not out.exists()


def test_costs_carry_the_exact_child_numbers_from_wait4_not_the_polled_peak(tmp_path, monkeypatch):
    def watched(argv, **kwargs):
        Path(argv[argv.index("--out") + 1]).write_text(json.dumps(drive.run(9100, 50, 1e-3)))
        return drive.watchdog.Watched(returncode=0, peak_bytes=1, killed=None, seconds=4.0, child_peak_bytes=2,
                                      child_cpu_seconds=3.0)

    monkeypatch.setattr(drive.watchdog, "run_watched", watched)
    out = tmp_path / "grid"
    drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,))
    [cost] = lines(out / "costs.jsonl")
    assert (cost["peak_bytes"], cost["cpu_seconds"], cost["seconds"]) == (2, 3.0, 4.0)


def test_a_run_that_exits_0_with_no_row_stops_the_grid_and_names_the_run(tmp_path, monkeypatch):
    def watched(argv, **kwargs):  # a clean exit that wrote nothing
        return drive.watchdog.Watched(returncode=0, peak_bytes=1, killed=None, seconds=0.1, child_peak_bytes=1,
                                      child_cpu_seconds=0.1)

    monkeypatch.setattr(drive.watchdog, "run_watched", watched)
    out = tmp_path / "grid"
    with pytest.raises(drive.Stopped, match="seed 9100, 50 agents, noise 0.001: exited 0 with no row"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert (out / "rows.jsonl").read_text() == "" and (out / "stopped.log").exists()


# One maths thread per run. On a busy Pi, OpenBLAS's default threads (one per core) spun against the other load: a
# 450-agent run took 19.5 to 27.7 s, and 3.8 to 3.9 s with one thread. The thread count also moves the last digits of
# the errors (rounding order), so it is part of what a row depends on, and the stamp records it.
def test_each_run_s_child_starts_with_one_maths_thread(tmp_path, monkeypatch):
    seen = []

    def watched(argv, **kwargs):
        seen.append({name: os.environ.get(name) for name in drive.THREADS})
        Path(argv[argv.index("--out") + 1]).write_text(json.dumps(drive.run(9100, 50, 1e-3)))
        return drive.watchdog.Watched(returncode=0, peak_bytes=1, killed=None, seconds=0.1, child_peak_bytes=1,
                                      child_cpu_seconds=0.1)

    monkeypatch.setattr(drive.watchdog, "run_watched", watched)
    drive.grid(tmp_path / "grid", seeds=(9100,), agents=(50,), noises=(1e-4, 1e-3))
    assert seen == [dict.fromkeys(drive.THREADS, "1")] * 2
    assert set(drive.THREADS) >= {"OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                                  "VECLIB_MAXIMUM_THREADS"}


def test_the_grid_puts_this_process_s_environment_back_after_a_stop(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "7")
    monkeypatch.delenv("OMP_NUM_THREADS", raising=False)
    monkeypatch.setattr(drive.watchdog, "run_watched", lambda argv, **kwargs: drive.watchdog.Watched(
        returncode=0, peak_bytes=1, killed="memory", seconds=0.1, child_peak_bytes=1, child_cpu_seconds=0.1))
    with pytest.raises(drive.Stopped):
        drive.grid(tmp_path / "grid", seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert os.environ["OPENBLAS_NUM_THREADS"] == "7" and "OMP_NUM_THREADS" not in os.environ


def test_the_stamp_records_the_thread_setting(tmp_path, monkeypatch):
    monkeypatch.setattr(drive.watchdog, "run_watched", lambda argv, **kwargs: drive.watchdog.Watched(
        returncode=1, peak_bytes=1, killed=None, seconds=0.1, child_peak_bytes=1, child_cpu_seconds=0.1))
    with pytest.raises(drive.Stopped):
        drive.grid(tmp_path / "grid", seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert json.loads((tmp_path / "grid" / "run.json").read_text())["threads"] == dict.fromkeys(drive.THREADS, "1")


def test_the_environment_is_put_back_when_the_watchdog_itself_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "7")
    monkeypatch.delenv("OMP_NUM_THREADS", raising=False)

    def broken(argv, **kwargs):  # a fault inside the block, as a launcher that can't start would raise
        assert os.environ["OPENBLAS_NUM_THREADS"] == "1"
        raise drive.watchdog.Fault("the launcher did not report")

    monkeypatch.setattr(drive.watchdog, "run_watched", broken)
    with pytest.raises(drive.watchdog.Fault):
        drive.grid(tmp_path / "grid", seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert os.environ["OPENBLAS_NUM_THREADS"] == "7" and "OMP_NUM_THREADS" not in os.environ


# A shortage of memory is the machine's failure, not a fit's: as a row it would read as an exclusion of that seed and
# noise, one that depends on the machine. So MemoryError is never a row; the run fails and the grid stops (Rio Grande,
# ad5e9e57, who raised one inside a fit and saw it become a row).
def test_a_memory_error_in_a_fit_is_not_a_row(monkeypatch):
    def short(g, name):
        raise MemoryError("Unable to allocate 9.00 GiB")

    monkeypatch.setattr(drive.fits, "frames", short)
    with pytest.raises(MemoryError, match="9.00 GiB"):
        drive.run(9100, 50, 1e-3)


SHORT_CHILD = """import sys
from swarm.maps import drive, fits
def short(g, name):
    raise MemoryError("Unable to allocate 9.00 GiB")
fits.frames = short
sys.exit(drive.main(sys.argv[1:]))
"""


def test_a_child_that_runs_short_of_memory_stops_the_grid_and_names_the_run(tmp_path, monkeypatch):
    real = drive.watchdog.run_watched

    def watched(argv, **kwargs):  # the real watchdog and a real child, whose fits run short of memory
        assert argv[1:4] == ["-m", "swarm.maps.drive", "one"]
        return real([argv[0], "-c", SHORT_CHILD, *argv[3:]], **kwargs)

    monkeypatch.setattr(drive.watchdog, "run_watched", watched)
    out = tmp_path / "grid"
    with pytest.raises(drive.Stopped, match=r"seed 9100, 50 agents, noise 0.001: exited 1 with no row "
                                            r"\(MemoryError: Unable to allocate 9.00 GiB\)"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert (out / "rows.jsonl").read_text() == "" and "MemoryError" in (out / "stopped.log").read_text()


def test_the_stamp_records_the_python_numpy_and_scipy_versions(tmp_path, monkeypatch):
    import platform
    import scipy
    monkeypatch.setattr(drive.watchdog, "run_watched", lambda argv, **kwargs: drive.watchdog.Watched(
        returncode=1, peak_bytes=1, killed=None, seconds=0.1, child_peak_bytes=1, child_cpu_seconds=0.1))
    with pytest.raises(drive.Stopped):
        drive.grid(tmp_path / "grid", seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert json.loads((tmp_path / "grid" / "run.json").read_text())["versions"] == {
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}
