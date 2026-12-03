"""Exploratory, after the development run (README.md): do the frames' z and w gaps against L come from CG's
tolerance? 12,150 agents, seed 9821, each arm's frames solved at CG's default rtol (1e-10) and at 1e-13. From the
repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-pair-fit-dev/frames_tight.py
"""
import json, sys
import numpy as np
sys.path.insert(0, "docs/superpowers/results/2026-12-03-maps-pair-fit-dev")
import pair_fit_dev_build as b
from swarm.maps import fits, scale, solve, world
seed, n = 9821, 12150
anchor = fits.anchor(world.nested(seed, 50, 1e-3).maps)
maps = world.nested(seed, n, 1e-3).maps
g = {arm: b.build(maps, anchor, seed, arm) for arm in "LCB"}
out = {}
for rtol in (1e-10, 1e-13):
    f = {arm: scale.frames(g[arm], solve.CG(rtol=rtol)) for arm in "LCB"}
    for arm in "CB":
        out[f"{arm} vs L, rtol {rtol:g}"] = [b.frames_gap(f[arm][0], f["L"][0]), b.frames_gap(f[arm][1], f["L"][1])]
    if rtol == 1e-13:
        tight = f
    else:
        loose = f
for arm in "LC":
    out[f"{arm} at 1e-10 vs itself at 1e-13"] = [b.frames_gap(loose[arm][0], tight[arm][0]),
                                                 b.frames_gap(loose[arm][1], tight[arm][1])]
for k, v in out.items():
    print(f"{k}: z {v[0]:.3g}, w {v[1]:.3g}")
