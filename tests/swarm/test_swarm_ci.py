"""The tiny CI case is wired in: `make check-swarm` runs the suite and the tiny pipeline under the watchdog, `make check`
runs it, and CI's engram job runs it (spec, tests: "One tiny pipeline (3 agents, 1 world) end to end in CI")."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def dry_run(target):
    return subprocess.run(["make", "-n", target], cwd=ROOT, capture_output=True, text=True, timeout=60)


def test_check_swarm_runs_the_suite_and_the_tiny_pipeline_under_the_watchdog():
    done = dry_run("check-swarm")
    assert done.returncode == 0, done.stderr
    recipe = done.stdout.replace("\\\n", " ")  # make -n prints a continued recipe line as it is written
    assert "-m pytest tests/swarm" in recipe
    assert re.search(r"-m swarm\.watchdog .*-- .*-m swarm\.run swarm/pipelines/tiny\.json", recipe)


def test_make_check_includes_check_swarm():
    check = next(line for line in (ROOT / "Makefile").read_text(encoding="utf-8").splitlines()
                 if line.startswith("check:"))
    assert "check-research-tasks" in check.split()  # the control: the line the pattern found is the real one
    assert "check-swarm" in check.split()


def test_ci_engram_job_runs_check_swarm_after_setting_up_engram():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    setup, swarm = ci.find("run: make setup-engram"), ci.find("run: make check-swarm")
    assert setup != -1 and swarm > setup
    assert ci.count("run: make check-swarm") == 1
