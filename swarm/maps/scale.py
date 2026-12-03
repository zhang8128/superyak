"""The path toward 100,000 agents: the graph and the fit that the measured runs chose, in one place.

Each part keeps its place by a measured gain over the plain method:
- The graph is the sampled cap, graph_capped at k = 20 and m = 4. In pairs per agent's confirm it beat every pair in
  40 of 40 cases and matched the exact cap in 37 of 40 (docs/superpowers/results/2026-12-03-maps-pairs-confirm).
- The fit is the sparse sheaf's rotations, scales_log and offsets_global_pairs, with CG for both solves. In the solve
  confirm it was the same fit as the direct solve within 2.34e-10, 6.4 and 6.9 times faster at 12,150 agents on the
  Mac, and it fitted 100,000 on the Pi in 662.7 s (docs/superpowers/results/2026-12-03-maps-solve). The direct solve,
  in pairs per agent's quiet run on the Pi (seed 9501, where the confirm's is 9701), took 3,091.5 s to fit 36,450 and
  didn't finish 100,000 within the hour (docs/superpowers/results/2026-12-03-maps-pairs-scale). CG runs without
  Jacobi, its default, as the solve confirm decided.

The registered fits (fits.py) keep the direct solve, so their rows still reproduce.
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
    """graph_capped's Graph at k = K and m = M, drawn with the seed; it refuses what graph_capped refuses."""
    return pa.graph_capped(maps, anchor, K, M, seed)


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
