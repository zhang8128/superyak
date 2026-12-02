"""The run driver for the maps grid (pre-registration 2026-12-02-maps-glue-preregistration.md): one row per run, in
the form swarm.maps.analysis reads, failures included.

    python -m swarm.maps.drive grid --out ROWS.jsonl [--limit-mb 2048] [--seeds A-B] [--agents 50,150,450]
    python -m swarm.maps.drive one SEED AGENTS NOISE [--out ROW.json]

A run draws the nested world at its agent count and noise. The anchor and the evaluated agents are those of the same
seed's 50-agent world at that noise ("Anchor and evaluated agents"): the anchor rule's agent, and the agents the chain
places from it. Each registered fit gives its frames, and its error over the evaluated agents' stations. A fit that
raises makes a row naming it, with no errors: the analysis reads that as an exclusion. Anything that fails outside
every fit (drawing the world, placing the agents) is not a fit's failure, so it is never made a row: it is raised.

`grid` runs each run in a process of its own under the watchdog and appends its row to the rows file as it ends. A run
the watchdog kills, or one that ends with no row, stops the grid with Stopped, naming the run: the pre-registration has
no exclusion for those (its memory check before the grid is there to rule them out), so a person decides. The rows
before it stay in the file. A rows file that already exists is never written over.

The secondary reports (A3, sync's scale ratios, pair and constraint counts per run) are not rows; they come later.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable

from swarm import watchdog
from swarm.maps import fits
from swarm.maps import stages as st
from swarm.maps.analysis import AGENTS, FITS, KEYS, NOISES, SEEDS
from swarm.maps.world import nested
from swarm.ports import MAX_TEXT, PortError, show

SMALL = 50  # the world whose anchor and placed agents every agent count uses


class Stopped(RuntimeError):
    """A run of the grid ended with no row: killed by the watchdog, or failed outside every fit."""


def run(seed: int, agents: int, noise: float) -> dict[str, Any]:
    """One run's row: {"seed", "agents", "noise", "evaluated", "errors", "raised"}."""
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
    errors: dict[str, float] | None = {}
    raised = None
    for name in FITS:
        try:
            z, w = fits.frames(g, name)
            errors[name] = fits.error(world, g, z, w, evaluated)
        except Exception as error:  # a fit's own failure: the row says which fit and why
            errors, raised = None, {"fit": name, "reason": f"{type(error).__name__}: {error}"[:MAX_TEXT]}
            break
    row = {"seed": seed, "agents": agents, "noise": noise, "evaluated": len(evaluated), "errors": errors,
           "raised": raised}
    assert tuple(row) == KEYS
    return row


def _where(seed: int, agents: int, noise: float) -> str:
    return f"seed {show(seed)}, {show(agents)} agents, noise {show(noise)}"


def grid(out: str | Path, *, seeds: Iterable[int] = SEEDS, agents: Iterable[int] = AGENTS,
         noises: Iterable[float] = NOISES, limit_mb: int = 2048, timeout: float | None = None) -> list[dict]:
    """Run every (seed, agents, noise) in that order, each under the watchdog; return the rows, as written to `out`."""
    out, seeds, agents, noises = Path(out), tuple(seeds), tuple(agents), tuple(noises)  # each is read once per seed
    for name, values in (("seeds", seeds), ("agents", agents), ("noises", noises)):
        if not values:
            raise PortError(f"no {name} given: a grid with no runs would write no rows")
    if out.exists():
        raise PortError(f"{out} already exists; the grid never writes over a rows file")
    rows = []
    with open(out, "x") as file, tempfile.TemporaryDirectory(prefix="maps-drive-") as scratch:
        runs = ((seed, n, noise) for seed in seeds for n in agents for noise in noises)
        for number, (seed, n, noise) in enumerate(runs):
            where, row_file = _where(seed, n, noise), Path(scratch) / f"row-{number}.json"  # never a stale one
            result = watchdog.run_watched(
                [sys.executable, "-m", "swarm.maps.drive", "one", str(seed), str(n), repr(noise), "--out",
                 str(row_file)], limit_bytes=limit_mb * watchdog.MB, timeout=timeout,
                output=Path(scratch) / "run.log")
            if result.killed:
                raise Stopped(f"{where}: killed by the watchdog for {result.killed}")
            if result.returncode != 0 or not row_file.exists():
                log = (Path(scratch) / "run.log").read_text(errors="replace").strip().splitlines()
                raise Stopped(f"{where}: exited {result.returncode} with no row"
                              + (f" ({log[-1][:MAX_TEXT]})" if log else ""))
            row = json.loads(row_file.read_text())
            file.write(json.dumps(row) + "\n")
            file.flush()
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
    many.add_argument("--out", required=True, help="the rows file (JSON lines); never written over")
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
        rows = grid(args.out, seeds=args.seeds, agents=args.agents, limit_mb=args.limit_mb)
    except (Stopped, PortError) as error:
        print(f"swarm.maps.drive: {error}", file=sys.stderr)
        return 1
    print(f"{len(rows)} rows in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
