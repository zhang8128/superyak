"""The run driver for the maps grid (pre-registration 2026-12-02-maps-glue-preregistration.md): one row per run, in
the form swarm.maps.analysis reads, failures included.

    python -m swarm.maps.drive grid --out-dir NEW_FOLDER [--limit-mb 2048] [--seeds A-B] [--agents 50,150,450]
    python -m swarm.maps.drive one SEED AGENTS NOISE [--out ROW.json]

A run draws the nested world at its agent count and noise. The anchor and the evaluated agents are those of the same
seed's 50-agent world at that noise ("Anchor and evaluated agents"): the anchor rule's agent, and the agents the chain
places from it. Each registered fit gives its frames, and its error over the evaluated agents' stations. A fit that
raises makes a row naming it, with no errors: the analysis reads that as an exclusion. Anything that fails outside
every fit (drawing the world, placing the agents) is not a fit's failure, so it is never made a row: it is raised.

`grid` writes into a new folder: run.json (the settings, the commit and whether the swarm package had uncommitted
changes; uncommitted code is refused on the registered seeds 6000 to 6019 and recorded on others), rows.jsonl, and
costs.jsonl beside it (each run's watchdog numbers: exit, kill, seconds, exact peak bytes and CPU seconds; the rows
can't hold them, since the analysis refuses extra fields). Each run is a process of its own under the watchdog; its row
and its costs are flushed before the next run starts. A run the watchdog kills, or one that ends with no row, stops the
grid with Stopped, naming the run, and its log is kept as stopped.log; so does a MemoryError inside a fit, which run()
lets through rather than writing it as the fit's failure. The pre-registration has no exclusion for those (its memory
check before the grid is there to rule them out), so a person decides.

A stopped grid is not resumed. A person starts it again in a new folder and keeps the old one to compare: the runs are
deterministic at a fixed thread count and fixed versions, both in run.json (one thread and four gave different last
digits, Rio Grande and Serenity, 2026-12-02), and a whole grid is about 5 minutes on the Pi (measured 2026-12-02 at
noise 1e-2: 0.6, 0.7 and 3.5 s a run at 50, 150 and 450 agents; 107 MB peak at 450).

The secondary reports (A3, sync's scale ratios, pair and constraint counts per run) are not rows: swarm.maps.secondary
measures them in a sweep of its own after the grid, with this module's loop (sweep).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import platform
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable, Iterator

import numpy as np
import scipy

from swarm import watchdog
from swarm.stamp import code
from swarm.maps import fits
from swarm.maps import stages as st
from swarm.maps.analysis import AGENTS, FITS, KEYS, NOISES, SEEDS
from swarm.maps.world import World, nested
from swarm.ports import MAX_TEXT, PortError, show

SMALL = 50  # the world whose anchor and placed agents every agent count uses
REGISTERED = "2026-12-02-maps-glue-preregistration.md"
# Each run's child gets one maths thread. On the busy Pi, OpenBLAS's default (a thread per core) spun against other
# load: a 450-agent run took 19.5 to 27.7 s, and 3.8 to 3.9 s with one thread. The count also moves the errors' last
# digits (rounding order), so a row depends on it and the stamp records it. Read by the libraries when they load, so
# it is set in the child's environment, before numpy starts.
THREADS = {name: "1" for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                                  "VECLIB_MAXIMUM_THREADS")}


class Stopped(RuntimeError):
    """A run of the grid ended with no row: killed by the watchdog, or failed outside every fit."""


def setup(seed: int, agents: int, noise: float) -> tuple[World, st.Graph, list[int]]:
    """A run's world, its placed agents' graph from the 50-agent world's anchor, and the evaluated agents (the ones the
    chain places in the 50-agent world); shared by run() and swarm.maps.secondary."""
    if not isinstance(agents, int) or isinstance(agents, bool) or agents < SMALL:
        raise PortError(f"agents must be a whole number of at least {SMALL}, the world the evaluated agents come from;"
                        f" got {show(agents)}")
    small = nested(seed, SMALL, noise)
    anchor = fits.anchor(small.maps)
    evaluated = list(st.graph(small.maps, anchor).agents)
    world = small if agents == SMALL else nested(seed, agents, noise)
    g = st.graph(world.maps, anchor)
    lost = sorted(set(evaluated) - set(g.agents))
    if lost:  # the pre-registration says this can't happen; if it does, it is no fit's failure
        raise PortError(f"evaluated agents {lost[:10]} are not placed in the {agents}-agent world")
    return world, g, evaluated


def run(seed: int, agents: int, noise: float) -> dict[str, Any]:
    """One run's row: {"seed", "agents", "noise", "evaluated", "errors", "raised"}."""
    world, g, evaluated = setup(seed, agents, noise)
    errors: dict[str, float] | None = {}
    raised = None
    for name in FITS:
        try:
            z, w = fits.frames(g, name)
            errors[name] = fits.error(world, g, z, w, evaluated)
        except MemoryError:  # the machine's failure, not the fit's: as a row it would be a machine-made exclusion
            raise
        except Exception as error:  # a fit's own failure: the row says which fit and why
            errors, raised = None, {"fit": name, "reason": f"{type(error).__name__}: {error}"[:MAX_TEXT]}
            break
    row = {"seed": seed, "agents": agents, "noise": noise, "evaluated": len(evaluated), "errors": errors,
           "raised": raised}
    assert tuple(row) == KEYS
    return row


def versions() -> dict[str, str]:
    """What else a row's last digits depend on, besides the code and THREADS (a run's child uses this interpreter)."""
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}


@contextlib.contextmanager
def one_thread() -> Iterator[None]:
    """THREADS in this process's environment while the block runs, so a child started in it inherits them; the
    environment is put back as it was, even on an exception. The watchdog passes on the environment it gets."""
    before = {name: os.environ.get(name) for name in THREADS}
    os.environ.update(THREADS)
    try:
        yield
    finally:
        for name, value in before.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def _where(seed: int, agents: int, noise: float) -> str:
    return f"seed {show(seed)}, {show(agents)} agents, noise {show(noise)}"


def grid(out_dir: str | Path, *, seeds: Iterable[int] = SEEDS, agents: Iterable[int] = AGENTS,
         noises: Iterable[float] = NOISES, limit_mb: int = 2048, timeout: float | None = None) -> list[dict]:
    """Run every (seed, agents, noise) in that order, each under the watchdog, into the new folder `out_dir`; return
    the rows, as written to its rows.jsonl."""
    return sweep(out_dir, seeds=seeds, agents=agents, noises=noises, limit_mb=limit_mb, timeout=timeout,
                 module="swarm.maps.drive", sink="rows.jsonl")


def sweep(out_dir: str | Path, *, seeds: Iterable[int], agents: Iterable[int], noises: Iterable[float], limit_mb: int,
          timeout: float | None, module: str, sink: str, stamp_extra: dict | None = None) -> list[dict]:
    """grid()'s loop, for any module whose `one SEED AGENTS NOISE --out FILE` writes one run's JSON: each run a child
    of its own under the watchdog, its output and costs flushed before the next; `stamp_extra` joins run.json.
    swarm.maps.secondary uses it for its measures."""
    out, seeds, agents, noises = Path(out_dir), tuple(seeds), tuple(agents), tuple(noises)  # each read once per seed
    for name, values in (("seeds", seeds), ("agents", agents), ("noises", noises)):
        if not values:
            raise PortError(f"no {name} given: a grid with no runs would write no rows")
    if out.exists():
        raise PortError(f"{out} already exists; a grid starts in a new folder and never writes into an old one")
    stamp = {"registered": REGISTERED, "seeds": list(seeds), "agents": list(agents), "noises": list(noises),
             "limit_mb": limit_mb, "timeout": timeout, "threads": dict(THREADS), "versions": versions(),
             **(stamp_extra or {}), **code()}
    spent = sorted(set(seeds) & set(SEEDS))
    if stamp["dirty"] and spent:
        raise PortError(f"the swarm package has uncommitted changes (or no commit: {stamp['commit']}); the registered "
                        f"seeds ({spent[0]} and others here) run only from committed code")
    out.mkdir(parents=True)
    (out / "run.json").write_text(json.dumps(stamp, indent=1) + "\n")
    rows = []
    with open(out / sink, "x") as written, open(out / "costs.jsonl", "x") as costs, \
            tempfile.TemporaryDirectory(prefix="maps-drive-") as scratch:
        runs = ((seed, n, noise) for seed in seeds for n in agents for noise in noises)
        for number, (seed, n, noise) in enumerate(runs):
            where, row_file = _where(seed, n, noise), Path(scratch) / f"row-{number}.json"  # never a stale one
            log = Path(scratch) / f"run-{number}.log"
            with one_thread():
                result = watchdog.run_watched(
                    [sys.executable, "-m", module, "one", str(seed), str(n), repr(noise), "--out",
                     str(row_file)], limit_bytes=limit_mb * watchdog.MB, timeout=timeout, output=log)
            costs.write(json.dumps({"seed": seed, "agents": n, "noise": noise, "returncode": result.returncode,
                                    "killed": result.killed, "seconds": result.seconds,
                                    "peak_bytes": result.child_peak_bytes,
                                    "cpu_seconds": result.child_cpu_seconds}) + "\n")
            costs.flush()
            if result.killed or result.returncode != 0 or not row_file.exists():
                said = log.read_text(errors="replace") if log.exists() else ""
                (out / "stopped.log").write_text(said)
                if result.killed:
                    raise Stopped(f"{where}: killed by the watchdog for {result.killed}")
                last = said.strip().splitlines()
                raise Stopped(f"{where}: exited {result.returncode} with no row"
                              + (f" ({last[-1][:MAX_TEXT]})" if last else ""))
            row = json.loads(row_file.read_text())
            written.write(json.dumps(row) + "\n")
            written.flush()
            rows.append(row)
    return rows


def _seeds(text: str) -> range:
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.maps.drive", description="Run the maps grid.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("one", help="one run's row, as JSON")
    one.add_argument("seed", type=int)
    one.add_argument("agents", type=int)
    one.add_argument("noise", type=float)
    one.add_argument("--out", help="write the row here instead of printing it")
    many = commands.add_parser("grid", help="every run of the grid, each under the watchdog")
    many.add_argument("--out-dir", required=True, help="a new folder for run.json, rows.jsonl and costs.jsonl")
    many.add_argument("--limit-mb", type=int, default=2048)
    many.add_argument("--seeds", type=_seeds, default=SEEDS, help="A-B; default the registered 6000-6019")
    many.add_argument("--agents", type=lambda t: tuple(int(a) for a in t.split(",")), default=AGENTS)
    args = parser.parse_args(argv)
    if args.command == "one":
        if not math.isfinite(args.noise):
            parser.error("noise must be finite")
        text = json.dumps(run(args.seed, args.agents, args.noise))
        if args.out:
            Path(args.out).write_text(text + "\n")
        else:
            print(text)
        return 0
    try:
        rows = grid(args.out_dir, seeds=args.seeds, agents=args.agents, limit_mb=args.limit_mb)
    except (Stopped, PortError) as error:
        print(f"swarm.maps.drive: {error}", file=sys.stderr)
        return 1
    print(f"{len(rows)} rows in {Path(args.out_dir) / 'rows.jsonl'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
