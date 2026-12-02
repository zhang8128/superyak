"""The port check behind 2026-12-02-maps-stage-contracts.md (dev seeds only). Run from the repo root:
    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-stage-contracts/port_check.py
"""
import numpy as np
from swarm.maps import drive
from swarm.maps import stages as st

def grad(g, z, w, edges):
    """Gradient of sum |z_a p_a + w_a - z_b p_b - w_b|^2 over the edges' shared stations, wrt each w, anchor dropped."""
    out = np.zeros(len(g.agents), dtype=complex)
    for a, b in edges:
        for s in sorted(set(g.maps[a]) & set(g.maps[b])):
            r = z[a] * g.maps[a][s] + w[a] - z[b] * g.maps[b][s] - w[b]
            out[a] += r; out[b] -= r
    out[g.anchor] = 0
    return np.abs(out).max()

for seed, agents, noise in ((9200, 150, 1e-2), (9201, 450, 1e-3), (9203, 50, 1e-4)):
    world, g, _ = drive.setup(seed, agents, noise)
    rt, rs = st.rotations_tree(g), st.rotations_sheaf(g)
    kt, kl = st.scales_tree(g), st.scales_log(g)
    print(f"seed {seed} agents {agents} noise {noise}: |rot|-1 max tree {np.abs(np.abs(rt)-1).max():.1e} sheaf "
          f"{np.abs(np.abs(rs)-1).max():.1e}; rot[anchor] {rt[g.anchor]:.3g} {rs[g.anchor]:.3g}; scales real>0 "
          f"{bool(np.all(np.isreal(kt)) and np.all(np.real(kt) > 0))} "
          f"{bool(np.all(np.isreal(kl)) and np.all(np.real(kl) > 0))}; "
          f"scale[anchor] {kt[g.anchor]:.3g} {kl[g.anchor]:.3g}")
    tree_edges = [(p, c) for p, c, _, _ in g.tree]
    all_edges = [(a, b) for a, b, _ in g.shared]
    for frames_name, z in (("tree frames", rt * kt), ("sheaf frames", rs * kl)):
        scale = np.abs(z).max() * max(abs(v) for m in g.maps for v in m.values())
        print(f"   {frames_name}: optimality, gradient/scale on own edges: "
              f"tree {grad(g, z, st.offsets_tree(g, z), tree_edges)/scale:.1e}"
              f"  tree_refit {grad(g, z, st.offsets_tree_refit(g, z), tree_edges)/scale:.1e}"
              f"  global {grad(g, z, st.offsets_global(g, z), all_edges)/scale:.1e}")
