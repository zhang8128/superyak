"""The registered fits (pre-registration 2026-12-02-maps-glue-preregistration.md, "The fits"), each a tuple of stages,
so an ablation is a different tuple and never new code; the anchor rule; and the error every claim reads.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from swarm.ports import PortError, show, whole
from swarm.maps import stages as st
from swarm.maps.world import World

FITS = {
    "chain": ("tree", "tree", "tree"),
    "sync": ("sheaf", "log", "global"),
    "A1": ("tree", "log", "global"),
    "A2": ("sheaf", "tree", "global"),
    "A4": ("sheaf", "log", "tree"),
}
SECONDARY = {"A3": ("tree", "tree", "global")}
# Fits that earned a place after the grid, each by a measured gain on fresh seeds: not FITS, the registered grid, and
# not SECONDARY, the pre-registration's own list. Nothing that runs the grid reads it, so the grid's rows don't change.
# sync_w: each pair weighted by w = 1/(1/S_i + 1/S_j), 40 of 40 cases better than sync in the confirm run
# (docs/superpowers/results/2026-12-02-maps-weights-confirm; spec
# docs/superpowers/specs/2026-12-03-maps-weighted-fit.md), at 450 and 1350 agents. At 50 agents it refuses 2 of 5
# development seeds: the weights localize the sheaf's top eigenvector (test_maps_weighted.py says how).
ADDED = {"sync_w": ("sheaf_w", "log_w", "global")}

ROTATIONS = {"tree": st.rotations_tree, "sheaf": st.rotations_sheaf, "sheaf_w": st.rotations_sheaf_w}
SCALES = {"tree": st.scales_tree, "log": st.scales_log, "log_w": st.scales_log_w}
OFFSETS = {"tree": st.offsets_tree, "global": st.offsets_global}

# The offsets port (spec 2026-12-02-maps-stage-contracts.md): each stage's declared edges ("tree": the tree's edges;
# "shared": every pair sharing a station) and the frames it takes, as (rotations, scales) names, None for any.
# tree_refit is an implementation of the port but in no fit until a pre-registration uses it.
OFFSET_EDGES = {"tree": "tree", "tree_refit": "tree", "global": "shared", "global_pairs": "shared"}
OFFSET_RANGE = {"tree": {("tree", "tree")}, "tree_refit": None, "global": None, "global_pairs": None}

# The registered A4 (sheaf, log, tree) lies outside offsets_tree's range. It keeps its registered arithmetic,
# unchecked, so its rows still reproduce; it is the only fit allowed here (the spec above, test_maps_ports.py).
REGISTERED_EXCEPTIONS = {"A4": st.offsets_tree_unchecked}


def anchor(maps: Any) -> int:
    """The agent with the most partners sharing 2 or more stations; ties go to the lowest index."""
    partners = [0] * len(maps)
    for (a, b), k in st.shared_counts(maps).items():
        if k >= 2:
            partners[a] += 1; partners[b] += 1
    return max(range(len(maps)), key=lambda a: (partners[a], -a))


def _stages(name: Any) -> tuple[str, str, str]:
    stages = FITS.get(name) if isinstance(name, str) else None
    stages = stages or (SECONDARY.get(name) if isinstance(name, str) else None)
    stages = stages or (ADDED.get(name) if isinstance(name, str) else None)
    if stages is None:
        raise PortError(f"no fit named {show(name)}; the fits are {sorted(FITS)}, secondary, {sorted(SECONDARY)}, and "
                        f"added, {sorted(ADDED)}")
    return stages


def composes(name: Any) -> bool:
    """Whether the fit's frames lie in the range of its offsets stage."""
    rotations, scales, offsets = _stages(name)
    taken = OFFSET_RANGE[offsets]
    return taken is None or (rotations, scales) in taken


def frames(g: st.Graph, name: Any) -> tuple[np.ndarray, np.ndarray]:
    """The fit's frames for the placed agents, relative to the anchor: (z, w)."""
    rotations, scales, offsets = _stages(name)
    z = ROTATIONS[rotations](g) * SCALES[scales](g)
    return z, REGISTERED_EXCEPTIONS.get(name, OFFSETS[offsets])(g, z)


def error(world: World, g: st.Graph, z: Any, w: Any, evaluated: Any) -> float:
    """RMS station position over the evaluated agents' stations, after the best similarity to the truth."""
    if not isinstance(evaluated, (tuple, list)) or not evaluated:
        raise PortError("evaluated must be a non-empty list of placed agents")
    index = {a: i for i, a in enumerate(g.agents)}
    for a in evaluated:
        if whole("an evaluated agent", a, 0, len(world.maps) - 1) not in index:
            raise PortError(f"agent {a} is evaluated but not placed")
    z, w = np.asarray(z, dtype=complex), np.asarray(w, dtype=complex)
    if z.shape != w.shape or z.shape != (len(g.agents),):
        raise PortError(f"frames must be one per placed agent ({len(g.agents)})")
    est, tru = [], []
    for a in evaluated:
        i = index[a]
        for s, p in g.maps[i].items():
            est.append(z[i] * p + w[i]); tru.append(world.stations[s])
    est, tru = np.array(est), np.array(tru)
    A = np.column_stack([est, np.ones_like(est)])
    c = np.linalg.lstsq(A, tru, rcond=None)[0]
    return float(np.sqrt(np.mean(np.abs(A @ c - tru) ** 2)))
