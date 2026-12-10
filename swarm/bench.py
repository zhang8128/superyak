"""The benchmark: each stage's exact CPU time and exact peak memory as N grows (spec, rule 3).

    python -m swarm.bench [--agents 10,30,100] [--out FILE.jsonl]

Each stage runs alone (`python -m swarm.run --stage I`) in a process of its own under the watchdog, so its peak is its
own and not the stage before it. The first row is the baseline, a process that only imports the modules: every stage's
time and peak include it, so a stage's own share is its row less the baseline. CPU seconds are user plus system time
from wait4, exact and blind to waiting. The Mac runs N of 100 or less (spec, memory); larger N run on the Pi.

The peaks come through the watchdog's launcher, so each is the stage's own whatever this process holds. On Linux the
floor is the launcher's size, about 13 MB: a stage under it would read as 13 MB there. The baseline is above it (20.4
MB on the Pi, 2026-12-02), so every row is the stage's own. Before the launcher, every row on the Pi read this
process's peak instead (21.8 MB in all nine rows at N 10 and 100; Rio Grande, 301b02f6).

Before anything is measured, one unmeasured process loads ncat's kernel, which compiles it into the user's cache on a
machine that has not built it yet; so no row holds a compile, and the cells row holds only loading it.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

from swarm.agents import MAX_AGENTS
from swarm.ports import PortError, _is_whole, read_jsonl, show, write_jsonl
from swarm.watchdog import MB, run_watched

ON_MAC = sys.platform == "darwin"
MAX_AGENTS_ON_MAC = 100
LIMIT_BYTES = 2048 * MB
WORLD = {"form": "graph", "seed": 1, "depth": 8, "width": 10, "branching": 3, "arrivals": 3, "round_trips": 0.2,
         "back_steps": 0}
PLAN = {"kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 3}
SEED = 1
LATER_SEED = 11
# Every module in swarm.run.MODULES, once, in the pipeline's order (stage I is the I-th): its out-files, for `records`.
OUT_PORTS = {"world": ("world.jsonl",), "swarm": ("walks.jsonl", "exposure.jsonl", "labels.jsonl"),
             "count": ("steps.jsonl",), "cells": ("routes.jsonl",), "route": ("route.jsonl",),
             "route-cells": ("route-cells.jsonl",), "score": ("errors.jsonl", "summary.jsonl"),
             "later": ("later.jsonl", "groups.jsonl"), "score-routes": ("outcomes.jsonl",)}


def check_agents(agents: Any) -> list[int]:
    """Return `agents` if it is a non-empty list of distinct whole numbers the machine may run; else raise."""
    if not isinstance(agents, list) or not agents:
        raise PortError("agents must be a non-empty list of whole numbers")
    for count in agents:
        if not _is_whole(count) or not 1 <= count <= MAX_AGENTS:
            raise PortError(f"agents: each N must be a whole number from 1 to {MAX_AGENTS}, got {show(count)}")
    if len(set(agents)) != len(agents):
        raise PortError("agents: each N once")
    if ON_MAC and max(agents) > MAX_AGENTS_ON_MAC:
        raise PortError(f"agents: the Mac runs N of {MAX_AGENTS_ON_MAC} or less (spec, memory); run N={max(agents)} "
                        "on the Pi")
    return agents


def _pipeline(agents: int) -> dict:
    return {"kind": "swarm.pipeline", "version": 1, "name": f"bench-{agents}", "stages": [
        {"module": "world", "params": WORLD, "out": {"world": "world.jsonl"}},
        {"module": "swarm", "in": {"world": "world.jsonl"},
         "params": {"plan": {**PLAN, "agents": agents}, "seed": SEED},
         "out": {"walks": "walks.jsonl", "exposure": "exposure.jsonl", "labels": "labels.jsonl"}},
        {"module": "count", "in": {"walks": "walks.jsonl", "exposure": "exposure.jsonl"},
         "out": {"steps": "steps.jsonl"}},
        {"module": "cells", "in": {"walks": "walks.jsonl"}, "out": {"routes": "routes.jsonl"}},
        {"module": "route", "in": {"walks": "walks.jsonl"}, "params": {"start": "S"}, "out": {"route": "route.jsonl"}},
        {"module": "route-cells", "in": {"routes": "routes.jsonl"}, "params": {"start": "S"},
         "out": {"route": "route-cells.jsonl"}},
        {"module": "score", "in": {"walks": "walks.jsonl", "labels": "labels.jsonl", "steps": "steps.jsonl"},
         "out": {"errors": "errors.jsonl", "summary": "summary.jsonl"}},
        {"module": "later", "in": {"world": "world.jsonl", "route": "route.jsonl"},
         "params": {"plan": {"agents": agents, "holdout": agents // 2}, "seed": LATER_SEED},
         "out": {"later": "later.jsonl", "groups": "groups.jsonl"}},
        {"module": "score-routes", "in": {"later": "later.jsonl", "groups": "groups.jsonl"},
         "out": {"outcomes": "outcomes.jsonl"}},
    ]}


def _measure(argv: list[str], what: str, log: Path) -> tuple[float, int]:
    result = run_watched(argv, limit_bytes=LIMIT_BYTES, poll=0.05, output=log)
    if result.killed or result.returncode != 0:
        said = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] or ["no output"]
        raise PortError(f"{what}: {result.killed and 'killed for ' + result.killed or 'exit ' + str(result.returncode)}"
                        f": {said[0]}")
    return result.child_cpu_seconds, result.child_peak_bytes


def run_bench(agents: list[int]) -> list[dict]:
    """The baseline row, then one row per stage per N: module, agents, cpu_seconds, peak_bytes, records."""
    check_agents(agents)
    python = sys.executable
    rows = []
    with tempfile.TemporaryDirectory(prefix="swarm-bench-") as scratch:
        root = Path(scratch)
        _measure([python, "-c", "from swarm import cells; cells._ncat()"], "kernel build", root / "kernel.log")
        cpu, peak = _measure([python, "-c", "import swarm.run"], "baseline", root / "baseline.log")
        rows.append({"module": "baseline", "agents": 0, "cpu_seconds": cpu, "peak_bytes": peak, "records": 0})
        for count in agents:
            pipeline, folder = root / f"bench-{count}.json", root / f"n{count}"
            pipeline.write_text(json.dumps(_pipeline(count)), encoding="utf-8")
            for index, module in enumerate(OUT_PORTS):
                argv = [python, "-m", "swarm.run", "--stage", str(index), str(pipeline), str(folder)]
                cpu, peak = _measure(argv, f"N={count} stage {index} ({module})", root / f"n{count}-{index}.log")
                records = sum(1 for name in OUT_PORTS[module] for _ in read_jsonl(folder / name))
                rows.append({"module": module, "agents": count, "cpu_seconds": cpu, "peak_bytes": peak,
                             "records": records})
    return rows


def _agents(text: str) -> list[int]:
    try:
        return [int(part) for part in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError(f"agents must be whole numbers joined by commas, got {show(text)}") from None


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.bench",
                                     description="Each stage's exact CPU time and peak memory as N grows.")
    parser.add_argument("--agents", type=_agents, default=[10, 30, 100], help="N values, e.g. 10,30,100")
    parser.add_argument("--out", default=None, help="also write the rows to this JSON-lines file")
    args = parser.parse_args(argv)
    try:
        rows = run_bench(args.agents)
    except PortError as error:
        parser.error(str(error))
    if args.out:
        write_jsonl(args.out, rows)
    print(f"{'module':<13}{'N':>7}{'CPU s':>9}{'peak MB':>9}{'records':>9}")
    for row in rows:
        print(f"{row['module']:<13}{row['agents']:>7}{row['cpu_seconds']:>9.3f}{row['peak_bytes'] / MB:>9.1f}"
              f"{row['records']:>9}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
