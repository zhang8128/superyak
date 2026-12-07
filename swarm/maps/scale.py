"""The path toward 100,000 agents: the graph and the fit that the measured runs chose, in one place.

Each part keeps its place by a measured gain over the plain method:
- The graph is the sampled cap, graph_capped at k = 20 and m = 4. In pairs per agent's confirm it beat every pair in
  40 of 40 cases and matched the exact cap in 37 of 40 (docs/superpowers/results/2026-12-03-maps-pairs-confirm).
- The fit is the sparse sheaf's rotations, scales_log and offsets_global_pairs, with CG for both solves. In the solve
  confirm it was the same fit as the direct solve within 2.34e-10, 6.2 and 6.6 times faster at 12,150 agents on the
  Mac, and at 100,000 on the Pi its fit took 48.07 s of a 669.0 s run
  (docs/superpowers/results/2026-12-03-maps-solve). Those are the confirm's arm C0, CG without Jacobi, as this path
  runs it. The direct solve, in pairs per agent's quiet run on the Pi (seed 9501, where the confirm's is 9701), took
  3,091.5 s to fit 36,450 and didn't finish 100,000 within the hour
  (docs/superpowers/results/2026-12-03-maps-pairs-scale). CG runs without Jacobi, its default, as the solve confirm
  decided: Jacobi's arm C took 10.8% less time than C0 in the fit at 100,000, where its place needed 15%.

- The graph weighs each agent's candidates at once, arm V of the weighing spec (2026-12-03-maps-graph-weighing). In
  its confirm on the Pi at 100,000 agents, by the median of three runs, V's build took 258.060 s, 0.4846 of A's
  532.486 and 0.4244 of P's 608.125, with P's Graph in every row
  (docs/superpowers/results/2026-12-03-maps-weigh-confirm). It does so over the maps' layout, arm N of the layout
  spec (2026-12-06-maps-layout), V's answers bit for bit: on the Pi at 100,000 agents, by the medians of three runs,
  N's build took 141.9455 s, 0.6701 of V's 211.8122, with the known Graph in every build. R, the same calls in Rust,
  took 0.9573 of N's time, over its 0.85 bar: a tie, written down, so the weighing stays in numpy
  (docs/superpowers/results/2026-12-06-maps-layout).
- Each kept pair's similarity is the closed form, pair by pair, arm C of the pair fit spec (2026-12-03-maps-pair-fit).
  In its confirm on the Pi at 100,000 agents, by the medians of three runs, C's build took 208.475 s, 0.8231 of the
  least squares' 253.282, and met decision 6 against the least squares' Graph in every run (worst 1.31e-13). Fitting
  the pairs at once, arm B, took 0.8505 of C's time, over its 0.85 bar: a tie, written down, so the fit stayed pair by
  pair (docs/superpowers/results/2026-12-03-maps-pair-fit-confirm).
- With N in place, the kept pairs are fitted at once from the layout, arm D of the assembly spec
  (2026-12-07-maps-assemble): it finds their shared stations in the layout's arrays and fits them by B's arithmetic,
  so its Graph is B's bit for bit. On the Pi at 100,000 agents, by the medians of three runs, D's build took 101.6505 s,
  0.7170 of C's 141.7644, with B's known Graph in every build (docs/superpowers/results/2026-12-07-maps-assemble).
  The spanning tree is still fitted by the closed form, pair by pair.

The registered fits (fits.py) keep the direct solve, and graph_capped's defaults stay weighing P, least squares and
each pair alone, so their rows still reproduce.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from swarm.maps import partners as pa
from swarm.maps import solve
from swarm.maps import stages as st
from swarm.ports import PortError, show

K, M = 20, 4


def graph(maps: Any, anchor: Any, seed: Any) -> st.Graph:
    """graph_capped's Graph at k = K and m = M, drawn with the seed, weighed by arm N (V's answers, over the maps'
    layout) and the kept pairs fitted by arm D (layout.fitted: the fit at once's arithmetic over the same layout, B's
    Graph bit for bit), the tree by the closed form; it refuses what graph_capped refuses. N kept its place in the
    layout spec's confirm (2026-12-06-maps-layout) and D in the assembly's (2026-12-07-maps-assemble)."""
    return pa.graph_capped(maps, anchor, K, M, seed, similarity=st.pair_similarity_closed, weighing="N",
                           fitting="layout")


def frames(g: Any, cg: Any = None) -> tuple[np.ndarray, np.ndarray]:
    """(z, w) for g's placed agents, relative to the anchor. cg, a fresh solve.CG() unless given, records both calls:
    scales_log's, then offsets_global_pairs'."""
    if not isinstance(g, st.Graph):
        raise PortError(f"g must be a stages.Graph, not {show(g)}")
    if cg is None:
        cg = solve.CG()
    elif not isinstance(cg, solve.CG):
        raise PortError(f"cg must be a solve.CG, not {show(cg)}")
    z = st.rotations_sheaf_sparse(g) * st.scales_log(g, solve=cg)
    return z, st.offsets_global_pairs(g, z, solve=cg)
