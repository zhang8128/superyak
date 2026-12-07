"""One run of the layout measurement (README.md; spec docs/superpowers/specs/2026-12-06-maps-layout.md, decisions 3, 6
and 7): `scale.graph`'s build with each arm in its place, V, N and R, in the run's order, each built twice in this one
process, the faster kept. The world is the next cost's (world.nested at noise 1e-3, the anchor from the 50-agent world
of the same seed), unshifted. Prints one JSON row.

    PYTHONPATH=<the run's archive> python layout_build.py <seed> <agents> <order: VNR|NRV|RVN> <library> [graph_sha256]

<library> is the absolute path of R's library that layout_all.py built for this run inside the run's archive. It must
be the file swarm.maps.native loads; its sha256 is taken before it is loaded and again after the last build, and the
run is refused (exit 3, the row still printed) if the two differ or the library loaded is another file. Every build's
graph_sha256 is in the row; given a known hash, the row says whether each arm built it (decision 3). At 5,000 agents
or fewer, V's Graph is also checked against scale.graph's own, untimed: the arm swapped in is the only change.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

from swarm.maps import fits, native, partners as pa, scale, stages as st, world

SMALL, NOISE = 50, 1e-3
ARMS = ("V", "N", "R")
ORDERS = ("VNR", "NRV", "RVN")  # the arms' order turns with the run (decision 6)


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()).hexdigest()


def file_sha(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build(maps: list, anchor: int, seed: int, arm: str) -> st.Graph:
    """scale.graph's build with `arm` weighing in place of V: graph_capped at scale.K and scale.M, each pair fitted by
    the closed form, as scale.graph calls it."""
    return pa.graph_capped(maps, anchor, scale.K, scale.M, seed, similarity=st.pair_similarity_closed, weighing=arm)


def main(seed: int, agents: int, order: str, library: str, known: str | None) -> tuple[dict, bool]:
    if order not in ORDERS:
        raise SystemExit(f"the order must be one of {', '.join(ORDERS)}")
    lib = Path(library)
    if not lib.is_absolute() or lib.resolve() != native.LIBRARY.resolve():
        raise SystemExit(f"the library {lib} isn't the file swarm.maps.native loads, {native.LIBRARY}")
    row: dict = {"seed": seed, "agents": agents, "noise": NOISE, "order": order, "library": str(lib),
                 "library_sha256": file_sha(lib)}
    loaded = native.library()
    row["library_loaded"] = str(Path(loaded._name).resolve())
    small = world.nested(seed, SMALL, NOISE)
    anchor = fits.anchor(small.maps)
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
            row[arm]["same_as_known"] = hashes[0] == known
    row["library_sha256_after"] = file_sha(lib)
    row["same_graph"] = len({row[a]["graph_sha256"] for a in ARMS}) == 1
    if agents <= 5000:
        row["v_is_scale_graph"] = sha(scale.graph(maps, anchor, seed)) == row["V"]["graph_sha256"]
    ok = row["library_sha256_after"] == row["library_sha256"] and row["library_loaded"] == str(lib.resolve())
    return row, ok


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) not in (4, 5):
        raise SystemExit(__doc__)
    out, ok = main(int(args[0]), int(args[1]), args[2], args[3], args[4] if len(args) == 5 else None)
    print(json.dumps(out), flush=True)
    sys.exit(0 if ok else 3)
