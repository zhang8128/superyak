"""One run of the assembly measurement (README.md; spec docs/superpowers/specs/2026-12-07-maps-assemble.md, decisions
2, 5 and 6): `scale.graph`'s build with weighing N and each fitting in its place, C ("each", today's) and D ("layout"),
in the run's order, each built twice in this one process, the faster kept. The world is the next cost's
(world.nested at noise 1e-3, the anchor from the 50-agent world of the same seed), unshifted. Prints one JSON row.

    PYTHONPATH=<the run's archive> python assemble_build.py <seed> <agents> <order: CD|DC> [<C's sha256> <B's sha256>]

Every build's graph_sha256 is in the row. Given the known hashes (the Pi's plan), the row says whether each C build
is C's Graph and each D build is B's (decision 2). Without them (the Mac and the smoke), B's Graph (fitting "at_once")
is built once more, untimed, after the timed builds, and the row says whether D's is it. At 5,000 agents or fewer,
C's Graph is also checked against scale.graph's own, untimed.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
import time

import numpy as np

from swarm.maps import fits, partners as pa, scale, stages as st, world

SMALL, NOISE = 50, 1e-3
FITTING = {"C": "each", "D": "layout", "B": "at_once"}
ORDERS = ("CD", "DC")  # the arms' order turns with the run (decision 5)


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()).hexdigest()


def build(maps: list, anchor: int, seed: int, arm: str) -> st.Graph:
    """scale.graph's build, weighing by N, with `arm`'s fitting: graph_capped at scale.K and scale.M, the tree fitted
    by the closed form, as scale.graph calls it."""
    return pa.graph_capped(maps, anchor, scale.K, scale.M, seed, similarity=st.pair_similarity_closed, weighing="N",
                           fitting=FITTING[arm])


def main(seed: int, agents: int, order: str, known: tuple[str, str] | None) -> dict:
    if order not in ORDERS:
        raise SystemExit(f"the order must be one of {', '.join(ORDERS)}")
    row: dict = {"seed": seed, "agents": agents, "noise": NOISE, "order": order, "numpy": np.__version__,
                 "python": platform.python_version()}
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    maps = world.nested(seed, agents, NOISE).maps
    for arm in order:
        times, hashes, placed, pairs = [], [], 0, 0
        for _ in range(2):
            t0 = time.perf_counter()
            g = build(maps, anchor, seed, arm)
            times.append(round(time.perf_counter() - t0, 4))
            hashes.append(sha(g))
            placed, pairs = len(g.agents), len(g.pairs)
            del g  # one Graph held at a time, as the next cost's build holds it
        row[arm] = {"graph_s": min(times), "builds_s": times, "graph_sha256": hashes[0],
                    "builds_agree": hashes[0] == hashes[1], "placed": placed, "pairs": pairs}
        if known is not None:
            row[arm]["same_as_known"] = hashes[0] == known[0 if arm == "C" else 1]
    if known is None:
        b = sha(build(maps, anchor, seed, "B"))
        row["B_graph_sha256"] = b
        row["d_is_b"] = row["D"]["graph_sha256"] == b
    if agents <= 5000:
        row["c_is_scale_graph"] = sha(scale.graph(maps, anchor, seed)) == row["C"]["graph_sha256"]
    row["ratio_d_c"] = round(row["D"]["graph_s"] / row["C"]["graph_s"], 4)
    return row


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) not in (3, 5):
        raise SystemExit(__doc__)
    print(json.dumps(main(int(args[0]), int(args[1]), args[2], (args[3], args[4]) if len(args) == 5 else None)),
          flush=True)
