"""The secondary measures of the maps grid (pre-registration 2026-12-02-maps-glue-preregistration.md, "Secondary,
reported and not decided on"), per run:

- `A3`: the tree rotations, tree scales and global offsets fit, its error measured as the registered fits' are, over
  the same evaluated agents (swarm.maps.drive.setup);
- `sync_scale`: sync's scale ratios as in the development diagnosis shrink.py (results/2026-12-02-swarm-maps-ceiling):
  over every placed agent, the ratio |c * fitted scale| / |true scale| after the best similarity c (and offset) from
  the fitted positions to the truth, reported as the geometric mean over agents 1 hop from the anchor and over agents
  3 or more hops away, hops along pairs sharing 2 or more stations (the breadth-first tree's depth); an empty band is
  None, and each band's agent count travels with it;
- `pairs`: placed pairs sharing 2 or more stations; `constraints`: shared-station rows of the offsets system (one per
  station shared by two placed agents), so a reader sees how close the 450-agent runs came to the memory limit.

Each fit's geometric-mean error per cell is in swarm.maps.analysis, and each run's count of evaluated agents is in its
row, so neither is repeated here. A fit that raises is recorded with its reason, as in a row; a MemoryError is the
machine's failure and is raised, as in swarm.maps.drive. Nothing here is decided on.

    python -m swarm.maps.secondary one SEED AGENTS NOISE [--out MEASURE.json]
    python -m swarm.maps.secondary sweep --out-dir NEW_FOLDER [--limit-mb 2048] [--seeds A-B] [--agents 50,150,450]

`sweep` runs after the grid, over the same runs, with the driver's own loop (swarm.maps.drive.sweep): each run a child
of its own under the watchdog with one maths thread, measures.jsonl and costs.jsonl flushed per run, run.json stamped
with "measures": "swarm.maps.secondary", uncommitted code refused on the registered seeds. A measure that fails stops
this sweep, never the grid, which is why it is a pass of its own and not part of each grid run.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from swarm.maps import drive, fits
from swarm.maps import stages as st
from swarm.maps.analysis import AGENTS, NOISES, SEEDS
from swarm.maps.world import World
from swarm.ports import MAX_TEXT, PortError


def _gmean(values: list[float]) -> float | None:
    return float(np.exp(np.mean(np.log(values)))) if values else None


def hops(g: st.Graph) -> list[int]:
    """Each placed agent's hops from the anchor along pairs sharing 2 or more stations: its breadth-first depth."""
    depth = [0] * len(g.agents)
    for parent, child, _, _ in g.tree:  # breadth-first order: a parent's depth is set before its children's
        depth[child] = depth[parent] + 1
    return depth


def scale_ratios(world: World, g: st.Graph, z: Any, w: Any) -> dict[str, Any]:
    """shrink.py's scale ratios for frames (z, w) of the placed agents, by band of hops from the anchor."""
    z, w = np.asarray(z, dtype=complex), np.asarray(w, dtype=complex)
    est, tru = [], []
    for i in range(len(g.agents)):
        for s, p in g.maps[i].items():
            est.append(z[i] * p + w[i]); tru.append(world.stations[s])
    est, tru = np.array(est), np.array(tru)
    c = np.linalg.lstsq(np.column_stack([est, np.ones_like(est)]), tru, rcond=None)[0][0]
    ratio = [float(abs(c * z[i]) / abs(world.z[a])) for i, a in enumerate(g.agents)]
    depth = hops(g)
    near = [r for r, d in zip(ratio, depth) if d == 1]
    far = [r for r, d in zip(ratio, depth) if d >= 3]
    return {"hop_1": _gmean(near), "agents_1": len(near), "hop_3_or_more": _gmean(far), "agents_3_or_more": len(far)}


def _fit(g: st.Graph, name: str) -> tuple[Any, Any] | str:
    try:
        return fits.frames(g, name)
    except MemoryError:  # the machine's failure, never a record
        raise
    except Exception as error:
        return f"{type(error).__name__}: {error}"[:MAX_TEXT]


def measure(seed: int, agents: int, noise: float) -> dict[str, Any]:
    """One run's secondary measures: {"seed", "agents", "noise", "pairs", "constraints", "A3", "sync_scale"}."""
    world, g, evaluated = drive.setup(seed, agents, noise)
    a3 = _fit(g, "A3")
    sync = _fit(g, "sync")
    return {"seed": seed, "agents": agents, "noise": noise,
            "pairs": len(g.pairs), "constraints": sum(len(stations) for _, _, stations in g.shared),
            "A3": {"raised": a3} if isinstance(a3, str) else {"error": fits.error(world, g, *a3, evaluated)},
            "sync_scale": {"raised": sync} if isinstance(sync, str) else scale_ratios(world, g, *sync)}


def sweep(out_dir: str | Path, *, seeds: Iterable[int] = SEEDS, agents: Iterable[int] = AGENTS,
          noises: Iterable[float] = NOISES, limit_mb: int = 2048, timeout: float | None = None) -> list[dict]:
    """measure() for every (seed, agents, noise) of the grid, in that order, into the new folder `out_dir`."""
    return drive.sweep(out_dir, seeds=seeds, agents=agents, noises=noises, limit_mb=limit_mb, timeout=timeout,
                       module="swarm.maps.secondary", sink="measures.jsonl",
                       stamp_extra={"measures": "swarm.maps.secondary"})


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.maps.secondary",
                                     description="The maps grid's secondary measures.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("one", help="one run's measures, as JSON")
    one.add_argument("seed", type=int)
    one.add_argument("agents", type=int)
    one.add_argument("noise", type=float)
    one.add_argument("--out", help="write the measures here instead of printing them")
    many = commands.add_parser("sweep", help="every run of the grid, each under the watchdog")
    many.add_argument("--out-dir", required=True, help="a new folder for run.json, measures.jsonl and costs.jsonl")
    many.add_argument("--limit-mb", type=int, default=2048)
    many.add_argument("--seeds", type=drive._seeds, default=SEEDS, help="A-B; default the registered 6000-6019")
    many.add_argument("--agents", type=lambda t: tuple(int(a) for a in t.split(",")), default=AGENTS)
    args = parser.parse_args(argv)
    if args.command == "one":
        if not math.isfinite(args.noise):
            parser.error("noise must be finite")
        text = json.dumps(measure(args.seed, args.agents, args.noise), allow_nan=False)
        if args.out:
            Path(args.out).write_text(text + "\n")
        else:
            print(text)
        return 0
    try:
        measures = sweep(args.out_dir, seeds=args.seeds, agents=args.agents, limit_mb=args.limit_mb)
    except (drive.Stopped, PortError) as error:
        print(f"swarm.maps.secondary: {error}", file=sys.stderr)
        return 1
    print(f"{len(measures)} measures in {Path(args.out_dir) / 'measures.jsonl'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
