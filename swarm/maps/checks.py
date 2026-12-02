"""The instrument's checks before the maps grid (pre-registration 2026-12-02-maps-glue-preregistration.md, "Checks of
the instrument, before the grid runs"), as one command:

    python -m swarm.maps.checks --out-dir NEW_FOLDER [--seeds A-B] [--agents 50,150,450] [--limit-mb 2048]

- Zero noise: at noise 0, for each seed and agent count, every fit's error is below 1e-9. It runs through the
  driver's grid (swarm.maps.drive), so each run is under the watchdog and the folder holds run.json (the code) and
  costs.jsonl. A fit that raises, or a run that stops the grid, fails the check.
- Nesting: the 50-agent world's stations and maps are equal, exactly, in the 150- and 450-agent worlds of the same
  seed, at noise 0 and at each registered noise. Nesting comes from the drawing order, so equality is exact: a
  tolerance could hide a re-draw. A control compares with the next seed's larger world, which must differ.
- Memory: a 450-agent run at noise 1e-2 completes under the watchdog's limit. It counts only on the Pi; the report
  names the machine. Its seed is development seed 3300, already spent, so no grid seed runs at a registered noise.

Sparse against dense and the development reproduction are already recorded (RECORDED below), so they are named here,
not run again. Exits 0 when every check holds, 1 otherwise. The folder must be new.
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from swarm import watchdog
from swarm.maps import drive
from swarm.maps.analysis import AGENTS, FITS, NOISES, SEEDS
from swarm.maps.world import nested
from swarm.ports import PortError, show

ZERO_BOUND = 1e-9
SMALL = drive.SMALL
MEMORY_SEED, MEMORY_AGENTS, MEMORY_NOISE = 3300, 450, 1e-2
RECORDED = {
    "sparse against dense": "docs/superpowers/results/2026-12-02-maps-glue-checks/sparse_dense.txt: HOLDS (e108aa14)",
    "development reproduction": "tests/swarm/test_maps_fits.py::"
                                "test_the_module_reproduces_the_development_errors_to_the_printed_digits",
}


def judge_zero_noise(rows: list[dict]) -> dict[str, Any]:
    """The zero-noise verdict on rows at noise 0: every fit's error below the bound, no fit raised, and some runs."""
    failures, errors = [], []
    for r in rows:
        where = f"seed {show(r['seed'])}, {show(r['agents'])} agents"
        if r["raised"] is not None:
            failures.append(f"{where}: {r['raised']['fit']} raised ({r['raised']['reason']})")
            continue
        for fit in FITS:
            error = r["errors"][fit]
            errors.append(error)
            if not error < ZERO_BOUND:  # NaN fails too
                failures.append(f"{where}: {fit}'s error {show(error)} is not below {show(ZERO_BOUND)}")
    return {"bound": ZERO_BOUND, "runs": len(rows), "worst": max(errors, default=None), "failures": failures,
            "holds": bool(rows) and not failures}


def zero_noise(out_dir: str | Path, *, seeds: Iterable[int] = SEEDS, agents: Iterable[int] = AGENTS,
               limit_mb: int = 2048) -> dict[str, Any]:
    """Run the grid at noise 0 into `out_dir` (a new folder) and judge its rows."""
    try:
        rows = drive.grid(out_dir, seeds=seeds, agents=agents, noises=(0.0,), limit_mb=limit_mb)
    except drive.Stopped as error:
        return {"bound": ZERO_BOUND, "runs": None, "worst": None, "failures": [f"the grid stopped: {error}"],
                "holds": False}
    return judge_zero_noise(rows)


def nesting(*, seeds: Iterable[int] = SEEDS, agents: Iterable[int] = AGENTS[1:],
            noises: Iterable[float] = (0.0, *NOISES)) -> dict[str, Any]:
    """The 50-agent world's stations and maps, exactly equal in each larger world of the same seed and noise."""
    seeds, agents, noises = tuple(seeds), tuple(agents), tuple(noises)
    if not seeds or not agents or not noises or min(agents) <= SMALL:
        raise PortError(f"nesting needs seeds, noises and agent counts above {SMALL}")
    failures = []
    for seed in seeds:
        for noise in noises:
            small = nested(seed, SMALL, noise)
            for n in agents:
                big = nested(seed, n, noise)
                where = f"seed {show(seed)}, noise {show(noise)}"
                if not np.array_equal(small.stations, big.stations):
                    failures.append(f"{where}: the stations differ in the {n}-agent world")
                failures += [f"{where}: agent {i}'s map differs in the {n}-agent world"
                             for i in range(SMALL) if small.maps[i] != big.maps[i]]
    small, other = nested(seeds[0], SMALL, noises[-1]), nested(seeds[0] + 1, agents[0], noises[-1])
    control_differs = any(small.maps[i] != other.maps[i] for i in range(SMALL))
    return {"seeds": len(seeds), "agents": list(agents), "noises": list(noises), "failures": failures,
            "control_differs": control_differs, "holds": not failures and control_differs}


def memory(*, seed: int = MEMORY_SEED, agents: int = MEMORY_AGENTS, noise: float = MEMORY_NOISE,
           limit_mb: int = 2048) -> dict[str, Any]:
    """One run under the watchdog: it holds if the run completes, with its row, under the limit."""
    with tempfile.TemporaryDirectory(prefix="maps-memory-") as scratch:
        row = Path(scratch) / "row.json"
        with drive.one_thread():  # as the grid runs it
            result = watchdog.run_watched(
                [sys.executable, "-m", "swarm.maps.drive", "one", str(seed), str(agents), repr(noise), "--out",
                 str(row)], limit_bytes=limit_mb * watchdog.MB, output=Path(scratch) / "run.log")
        wrote = row.exists()
    return {"seed": seed, "agents": agents, "noise": noise, "limit_mb": limit_mb, "threads": dict(drive.THREADS),
            "machine": platform.machine(),
            "system": platform.system(), "returncode": result.returncode, "killed": result.killed,
            "seconds": result.seconds, "peak_bytes": result.child_peak_bytes, "cpu_seconds": result.child_cpu_seconds,
            "holds": result.killed is None and result.returncode == 0 and wrote}


def _said(name: str, verdict: dict) -> str:
    lines = [f"{name}: {'HOLDS' if verdict['holds'] else 'FAILS'}"]
    lines += [f"  {failure}" for failure in verdict.get("failures", [])[:20]]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.maps.checks",
                                     description="The instrument's checks before the maps grid.")
    parser.add_argument("--out-dir", required=True, help="a new folder for checks.json, report.txt and zero/")
    parser.add_argument("--seeds", type=drive._seeds, default=SEEDS, help="A-B; default the registered 6000-6019")
    parser.add_argument("--agents", type=lambda t: tuple(int(a) for a in t.split(",")), default=AGENTS)
    parser.add_argument("--limit-mb", type=int, default=2048)
    parser.add_argument("--memory-seed", type=int, default=MEMORY_SEED)
    parser.add_argument("--memory-agents", type=int, default=MEMORY_AGENTS)
    args = parser.parse_args(argv)
    out = Path(args.out_dir)
    if out.exists():
        print(f"swarm.maps.checks: {out} already exists; the checks start in a new folder", file=sys.stderr)
        return 1
    out.mkdir(parents=True)
    try:
        report = {"zero_noise": zero_noise(out / "zero", seeds=args.seeds, agents=args.agents,
                                           limit_mb=args.limit_mb),
                  "nesting": nesting(seeds=args.seeds),
                  "memory": memory(seed=args.memory_seed, agents=args.memory_agents, limit_mb=args.limit_mb),
                  "recorded": RECORDED}
    except PortError as error:
        print(f"swarm.maps.checks: {error}", file=sys.stderr)
        return 1
    report["holds"] = all(report[name]["holds"] for name in ("zero_noise", "nesting", "memory"))
    (out / "checks.json").write_text(json.dumps(report, indent=1) + "\n")
    m = report["memory"]
    text = [_said("zero noise", report["zero_noise"]), _said("nesting", report["nesting"]), _said("memory", m),
            f"  {m['agents']} agents, noise {m['noise']}, seed {m['seed']} on {m['system']} {m['machine']}: peak "
            f"{m['peak_bytes'] / 1e6:.1f} MB against {m['limit_mb']} MB, {m['seconds']:.1f} s",
            *(f"recorded, {name}: {where}" for name, where in RECORDED.items()),
            f"all: {'HOLDS' if report['holds'] else 'FAILS'}"]
    (out / "report.txt").write_text("\n".join(text) + "\n")
    print("\n".join(text))
    return 0 if report["holds"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
