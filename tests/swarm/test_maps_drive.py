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


def test_the_grid_writes_one_row_per_run_in_order_as_each_ends(tmp_path):
    out = tmp_path / "rows.jsonl"
    rows = drive.grid(out, seeds=(9100, 9101), agents=(50,), noises=(1e-3, 1e-2))
    assert [json.loads(line) for line in out.read_text().splitlines()] == rows
    assert [(r["seed"], r["agents"], r["noise"]) for r in rows] == [(9100, 50, 1e-3), (9100, 50, 1e-2),
                                                                     (9101, 50, 1e-3), (9101, 50, 1e-2)]
    assert rows[0] == drive.run(9100, 50, 1e-3)


def test_a_run_the_watchdog_kills_stops_the_grid_and_names_the_run(tmp_path):
    out = tmp_path / "rows.jsonl"
    with pytest.raises(drive.Stopped, match="seed 9100, 50 agents, noise 0.001: killed by the watchdog for memory"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,), limit_mb=1)
    assert out.read_text() == ""


def test_a_run_that_fails_outside_every_fit_stops_the_grid_and_keeps_the_rows_before_it(tmp_path):
    out = tmp_path / "rows.jsonl"
    with pytest.raises(drive.Stopped, match=r"seed 9100, 50 agents, noise -1\.0: exited 1"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3, -1.0))
    assert [(r["seed"], r["noise"]) for r in map(json.loads, out.read_text().splitlines())] == [(9100, 1e-3)]


def test_the_grid_never_writes_over_an_existing_rows_file(tmp_path):
    out = tmp_path / "rows.jsonl"
    out.write_text("kept\n")
    with pytest.raises(PortError, match="already exists"):
        drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3,))
    assert out.read_text() == "kept\n"


def test_the_registered_grid_is_the_analysis_grid():
    assert (drive.SEEDS, drive.AGENTS, drive.NOISES) == (an.SEEDS, an.AGENTS, an.NOISES)


def test_each_row_is_on_disk_before_the_next_run_starts(tmp_path, monkeypatch):
    # so a grid process killed mid-grid (a Pi restart) loses only the run it was on
    out, seen, real = tmp_path / "rows.jsonl", [], drive.watchdog.run_watched

    def watched(*args, **kwargs):
        seen.append(len(out.read_text().splitlines()))
        return real(*args, **kwargs)

    monkeypatch.setattr(drive.watchdog, "run_watched", watched)
    drive.grid(out, seeds=(9100,), agents=(50,), noises=(1e-3, 1e-2, 1e-4))
    assert seen == [0, 1, 2]


def test_the_grid_runs_every_seed_when_agents_and_noises_come_as_one_shot_iterators(tmp_path):
    rows = drive.grid(tmp_path / "rows.jsonl", seeds=iter((9100, 9101)), agents=iter((50,)), noises=iter((1e-3,)))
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
    out = tmp_path / "rows.jsonl"
    with pytest.raises(PortError, match=f"no {empty}"):
        drive.grid(out, **{"seeds": (9100,), "agents": (50,), "noises": (1e-3,), empty: ()})
    assert not out.exists()
