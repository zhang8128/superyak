"""One arm's process in the pair fit's confirm (README.md): the capped graph built twice with one arm, by the
development run's own `build` (graph_capped at k = 20, m = 4, weighing V, drawn with the seed; the arm's similarity
and fitting), on world.nested at noise 1e-3 with the anchor from the 50-agent world of the same seed, unshifted.
Prints one JSON row, and writes what the pass condition compares to a .npz file for pair_fit_confirm_compare.py.

    PYTHONPATH=. python pair_fit_confirm_build.py <seed> <agents> <arm: L|C|B> <dump: a .npz path>

The row's graph_s is the faster of the two builds; both are kept, with the Graph's hash for each (the development
run's: agents, anchor, pairs, tree, shared, by repr). The dump holds a hash of the Graph's structure (agents, anchor
and shared, by repr), then the (a, b) and the (u, v) of its pairs and of its tree as arrays: Python's complex is
numpy's complex128, so u and v are stored to the last bit. After timing, untimed, B's row counts the chunks that fell
back to C, as the development run did, and every row reports the mean number of stations its kept pairs share.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

from swarm.maps import fits, partners as pa, stages as st, world

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "2026-12-03-maps-pair-fit-dev"))
import pair_fit_dev_build as dev  # noqa: E402  the development run's arms, K, M, noise and hash, as committed


def structure(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.shared)).encode()).hexdigest()


def arrays(entries: list) -> tuple[np.ndarray, np.ndarray]:
    """(a, b) as int64 and (u, v) as complex128, one row per entry."""
    ab = np.array([(a, b) for a, b, _, _ in entries], dtype=np.int64).reshape(-1, 2)
    uv = np.array([(u, v) for _, _, u, v in entries], dtype=complex).reshape(-1, 2)
    return ab, uv


def main(seed: int, agents: int, arm: str, dump: str) -> dict:
    if arm not in dev.ARMS:
        raise SystemExit(f"the arm must be one of {sorted(dev.ARMS)}")
    anchor = fits.anchor(world.nested(seed, dev.SMALL, dev.NOISE).maps)
    maps = world.nested(seed, agents, dev.NOISE).maps
    row: dict = {"seed": seed, "agents": agents, "noise": dev.NOISE, "arm": arm}
    times, hashes = [], []
    for _ in range(2):
        t0 = time.perf_counter()
        g = dev.build(maps, anchor, seed, arm)
        times.append(round(time.perf_counter() - t0, 4))
        hashes.append(dev.sha(g))
    row.update(graph_s=min(times), builds_s=times, placed=len(g.agents), pairs=len(g.pairs), graph_sha256=hashes[0],
               builds_agree=hashes[0] == hashes[1],
               mean_stations=round(sum(len(held) for _, _, held in g.shared) / len(g.shared), 4))
    pairs_ab, pairs_uv = arrays(g.pairs)
    tree_ab, tree_uv = arrays(g.tree)
    np.savez(dump, structure=np.array(structure(g)), pairs_ab=pairs_ab, pairs_uv=pairs_uv, tree_ab=tree_ab,
             tree_uv=tree_uv)
    if arm == "B":
        placed = [(g.agents[a], g.agents[b]) for a, b, _, _ in g.pairs]
        _, fell_back = pa._fitted_at_once(maps, placed, [pa._shared(maps, a, b) for a, b in placed], pa.CHUNK)
        row.update(chunks=-(-len(placed) // pa.CHUNK), chunks_fell_back=fell_back)
    return row


if __name__ == "__main__":
    args = sys.argv[1:]
    print(json.dumps(main(int(args[0]), int(args[1]), args[2], args[3]), default=str), flush=True)
