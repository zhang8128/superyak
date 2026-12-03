"""One cell of the pair fit's development run (README.md): the capped graph built twice with one arm, as scale.graph
builds it (graph_capped at k = 20, m = 4, weighing V, drawn with the seed), on world.nested at noise 1e-3 with the
anchor from the 50-agent world of the same seed, every position shifted by the same complex number in each agent's
own frame. Prints one JSON row.

    PYTHONPATH=. python pair_fit_dev_build.py <seed> <agents> <shift: 0|1e6|1e9> <arm: L|C|B>

The arms (spec decision 1): L, similarity st.pair_similarity and fitting "each" (the build as it stands); C,
st.pair_similarity_closed and "each"; B, st.pair_similarity_closed and "at_once". The row's graph_s is the faster of
the two builds; both are kept, with the Graph's hash (agents, anchor, pairs, tree, shared, by repr) for each.

After timing, untimed: the reference (decision 6, amended: L at the origin, C when shifted) is built again and the row
reports whether the arm's Graph meets the pass condition against it (L's agents, anchor, shared, and the same (a, b)
in pairs and tree in the same order, exactly; each u and v within |x - x_ref| <= 1e-12 max(1, |x_ref|)) and the worst
such difference. Every row also reports its worst difference from C. B's rows report how many of its chunks fell back
to C. At 12,150 agents, unshifted, the row runs scale.frames on the arm's Graph and on L's and reports, for z and for
w, the largest |x - x_L| / max(1, |x_L|).
"""
from __future__ import annotations

import hashlib
import json
import sys
import time

import numpy as np

from swarm.maps import fits, partners as pa, scale, stages as st, world

K, M, SMALL, NOISE, TOLERANCE = 20, 4, 50, 1e-3, 1e-12
SHIFTS = {"0": 0j, "1e6": 1e6 * (1 + 1j), "1e9": 1e9 * (1 - 1j)}  # as tests/swarm/test_maps_pair_fit.py shifts
ARMS = {"L": (st.pair_similarity, "each"), "C": (st.pair_similarity_closed, "each"),
        "B": (st.pair_similarity_closed, "at_once")}
FRAMES_AT = 12150


def build(maps, anchor, seed, arm):
    similarity, fitting = ARMS[arm]
    return pa.graph_capped(maps, anchor, K, M, seed, similarity, "V", fitting)


def sha(g: st.Graph) -> str:
    return hashlib.sha256(repr((g.agents, g.anchor, g.pairs, g.tree, g.shared)).encode()).hexdigest()


def compare(g: st.Graph, ref: st.Graph) -> tuple[bool, float | None]:
    """(the same structure exactly, the worst u or v difference by close's scale), None when the structure differs."""
    if (g.agents, g.anchor, g.shared) != (ref.agents, ref.anchor, ref.shared):
        return False, None
    worst = 0.0
    for mine, theirs in ((g.pairs, ref.pairs), (g.tree, ref.tree)):
        if [(a, b) for a, b, _, _ in mine] != [(a, b) for a, b, _, _ in theirs]:
            return False, None
        for (_, _, u, v), (_, _, ru, rv) in zip(mine, theirs):
            worst = max(worst, abs(u - ru) / max(1.0, abs(ru)), abs(v - rv) / max(1.0, abs(rv)))
    return True, worst


def frames_gap(x: np.ndarray, ref: np.ndarray) -> float:
    return float(np.max(np.abs(x - ref) / np.maximum(1.0, np.abs(ref))))


def main(seed: int, agents: int, shift: str, arm: str) -> dict:
    if shift not in SHIFTS or arm not in ARMS:
        raise SystemExit(f"the shift must be one of {sorted(SHIFTS)} and the arm one of {sorted(ARMS)}")
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    w = world.nested(seed, agents, NOISE)
    c = SHIFTS[shift]
    maps = w.maps if c == 0 else [{s: p + c for s, p in m.items()} for m in w.maps]  # shift 0: the world's own
    row: dict = {"seed": seed, "agents": agents, "noise": NOISE, "shift": shift, "arm": arm}
    times, hashes = [], []
    for _ in range(2):
        t0 = time.perf_counter()
        g = build(maps, anchor, seed, arm)
        times.append(round(time.perf_counter() - t0, 4))
        hashes.append(sha(g))
    row.update(graph_s=min(times), builds_s=times, placed=len(g.agents), pairs=len(g.pairs), graph_sha256=hashes[0],
               builds_agree=hashes[0] == hashes[1])
    built = {arm: g}
    ref = "L" if shift == "0" else "C"
    for other in {ref, "C"} - {arm}:
        built[other] = build(maps, anchor, seed, other)
    same, worst = compare(g, built[ref])
    row.update(reference=ref, same_structure=same, worst_vs_reference=worst,
               passes=same and worst is not None and worst <= TOLERANCE)
    same_c, worst_c = compare(g, built["C"])
    row.update(worst_vs_c=worst_c if same_c else None, equals_c=sha(g) == sha(built["C"]))
    if arm == "B":
        placed = [(g.agents[a], g.agents[b]) for a, b, _, _ in g.pairs]
        _, fell_back = pa._fitted_at_once(maps, placed, [pa._shared(maps, a, b) for a, b in placed], pa.CHUNK)
        row.update(chunks=-(-len(placed) // pa.CHUNK), chunks_fell_back=fell_back)
    if agents == FRAMES_AT and shift == "0":
        lg = built.get("L") or build(maps, anchor, seed, "L")
        t0 = time.perf_counter()
        z, wf = scale.frames(g)
        row["frames_s"] = round(time.perf_counter() - t0, 4)
        if arm == "L":
            row.update(frames_z_gap=0.0, frames_w_gap=0.0)
        else:
            lz, lw = scale.frames(lg)
            row.update(frames_z_gap=frames_gap(z, lz), frames_w_gap=frames_gap(wf, lw))
    return row


if __name__ == "__main__":
    args = sys.argv[1:]
    print(json.dumps(main(int(args[0]), int(args[1]), args[2], args[3]), default=str), flush=True)
