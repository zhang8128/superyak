"""Development run of the pairs-per-agent spec (README.md): one case and one arm per process, so each peak is its own.
pairs_dev_all.py runs every case and arm under the memory watchdog. One row:

    python pairs_dev.py SEED AGENTS NOISE ARM        ARM: A, E, S2, S4, S8, S16 or control

The anchor and the evaluated agents come from the 50-agent world, as drive.setup takes them. Arm A's graph is st.graph
(every pair); E's and S(m)'s are graph_capped at k = 20, E with m past every holder (the exact cap), S(m) drawing m
per station with the case's seed. Every arm is scored by one fit, sync by its sparse stages (the spec's decision 3).
The control arm builds A's graph and compares that fit with the registered sync's (dense sheaf, offsets_global); it
is no arm, and its process isn't timed against the others."""
from __future__ import annotations

import json
import sys
import time

import numpy as np

from swarm.maps import fits, world
from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.ports import PortError

K = 20  # the cap the weights confirm measured, which the spec keeps
SMALL = 50  # the world the evaluated agents come from, as drive.setup
ARMS = ("A", "E", "S2", "S4", "S8", "S16", "control")


def sync(g: st.Graph) -> tuple[np.ndarray, np.ndarray]:
    z = st.rotations_sheaf_sparse(g) * st.scales_log(g)
    return z, st.offsets_global_pairs(g, z)


def main(seed: int, agents: int, noise: float, arm: str) -> dict:
    if arm not in ARMS:
        raise SystemExit(f"arm must be one of {ARMS}")
    small = world.nested(seed, SMALL, noise)
    anchor = fits.anchor(small.maps)
    evaluated = list(st.graph(small.maps, anchor).agents)
    w = small if agents == SMALL else world.nested(seed, agents, noise)
    row: dict = {"seed": seed, "agents": agents, "noise": noise, "arm": arm}
    t0 = time.perf_counter()
    try:
        if arm in ("A", "control"):
            g = st.graph(w.maps, anchor)
        else:
            g = pa.graph_capped(w.maps, anchor, K, len(w.maps) if arm == "E" else int(arm[1:]), seed)
    except PortError as error:
        row["refused"] = "graph: " + str(error)[:200]
        return row
    t1 = time.perf_counter()
    row.update(placed=len(g.agents), pairs=len(g.pairs), graph_s=round(t1 - t0, 4))
    lost = sorted(set(evaluated) - set(g.agents))
    if lost:
        row["refused"] = f"evaluated agents not placed: {lost[:10]}"
        return row
    try:
        z, offsets = sync(g)
    except PortError as error:
        row["refused"] = "fit: " + str(error)[:200]
        return row
    t2 = time.perf_counter()
    row.update(fit_s=round(t2 - t1, 4), error=fits.error(w, g, z, offsets, evaluated))
    if arm == "control":
        z_reg, offsets_reg = fits.frames(g, "sync")
        registered = fits.error(w, g, z_reg, offsets_reg, evaluated)
        row.update(registered=registered, gap=abs(row["error"] - registered) / registered,
                   frames_gap=float(np.abs(z - z_reg).max()))
    return row


if __name__ == "__main__":
    seed, agents, noise, arm = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    print(json.dumps(main(seed, agents, noise, arm)), flush=True)
