"""Development run of the iterative solve (swarm/maps/solve.py) on the scale runs' S(4) graph: one size and one arm per
process, so each peak is its own. solve_dev_all.py runs them under the memory watchdog. One row:

    python solve_dev.py SEED AGENTS NOISE ARM        ARM: D (the direct solve), C (CG), C0 (CG without Jacobi)

The graph is the pairs runs' S(4): graph_capped at k = 20 and m = 4, drawn with the seed. The anchor and the evaluated
agents come from the 50-agent world, as drive.setup takes them. The fit is the scale runs' sync by its sparse stages,
with the arm's solve in scales_log and offsets_global_pairs. Each stage is timed, and the CG arms record each call's
iterations and relative residual."""
from __future__ import annotations

import json
import sys
import time

from swarm.maps import fits, solve, world
from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.ports import PortError

K, M, SMALL = 20, 4, 50  # the pairs runs' cap and draw; the world the evaluated agents come from
ARMS = {"D": lambda: st._anchored_solve, "C": lambda: solve.CG(jacobi=True),
        "C0": lambda: solve.CG(jacobi=False)}


def main(seed: int, agents: int, noise: float, arm: str) -> dict:
    if arm not in ARMS:
        raise SystemExit(f"arm must be one of {sorted(ARMS)}")
    small = world.nested(seed, SMALL, noise)
    anchor = fits.anchor(small.maps)
    evaluated = list(st.graph(small.maps, anchor).agents)
    w = small if agents == SMALL else world.nested(seed, agents, noise)
    row: dict = {"seed": seed, "agents": agents, "noise": noise, "arm": arm}
    t0 = time.perf_counter()
    try:
        g = pa.graph_capped(w.maps, anchor, K, M, seed)
    except PortError as error:
        row["refused"] = "graph: " + str(error)[:200]
        return row
    t1 = time.perf_counter()
    row.update(placed=len(g.agents), pairs=len(g.pairs), graph_s=round(t1 - t0, 4))
    lost = sorted(set(evaluated) - set(g.agents))
    if lost:
        row["refused"] = f"evaluated agents not placed: {lost[:10]}"
        return row
    s = ARMS[arm]()
    try:
        rotations = st.rotations_sheaf_sparse(g)
        t2 = time.perf_counter()
        z = rotations * st.scales_log(g, solve=s)
        t3 = time.perf_counter()
        offsets = st.offsets_global_pairs(g, z, solve=s)
        t4 = time.perf_counter()
    except PortError as error:
        row["refused"] = "fit: " + str(error)[:200]
        return row
    row.update(rotations_s=round(t2 - t1, 4), scales_s=round(t3 - t2, 4), offsets_s=round(t4 - t3, 4),
               fit_s=round(t4 - t1, 4), error=fits.error(w, g, z, offsets, evaluated))
    if arm != "D":
        row["calls"] = [[k, r] for k, r in s.calls]  # scales_log's, then offsets_global_pairs'
    return row


if __name__ == "__main__":
    seed, agents, noise, arm = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    print(json.dumps(main(seed, agents, noise, arm)), flush=True)
