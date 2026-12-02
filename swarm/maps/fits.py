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

ROTATIONS = {"tree": st.rotations_tree, "sheaf": st.rotations_sheaf}
SCALES = {"tree": st.scales_tree, "log": st.scales_log}
OFFSETS = {"tree": st.offsets_tree, "global": st.offsets_global}


def anchor(maps: Any) -> int:
    """The agent with the most partners sharing 2 or more stations; ties go to the lowest index."""
    partners = [0] * len(maps)
    for (a, b), k in st.shared_counts(maps).items():
        if k >= 2:
            partners[a] += 1; partners[b] += 1
    return max(range(len(maps)), key=lambda a: (partners[a], -a))


def frames(g: st.Graph, name: Any) -> tuple[np.ndarray, np.ndarray]:
    """The fit's frames for the placed agents, relative to the anchor: (z, w)."""
    stages = FITS.get(name) if isinstance(name, str) else None
    stages = stages or (SECONDARY.get(name) if isinstance(name, str) else None)
    if stages is None:
        raise PortError(f"no fit named {show(name)}; the fits are {sorted(FITS)} and, secondary, {sorted(SECONDARY)}")
    rotations, scales, offsets = stages
    z = ROTATIONS[rotations](g) * SCALES[scales](g)
    return z, OFFSETS[offsets](g, z)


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
