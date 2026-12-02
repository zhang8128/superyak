"""Glue noisy partial maps three ways (2026-12-02, Serenity; bounded on the Mac). Seeds 3200-3202, unused before.
Error = RMS station position after the best similarity to the truth, over the agents the chain places (both plain
methods place them). Control: at noise 0 both plain errors must be ~0.
- lsq: anchored least squares on sheaf_core's coboundary (gauge: the anchor's frame is the identity).
- chain: pairwise least-squares similarity along a BFS tree of pairs sharing >= 2 stations, from the anchor.
- sheaf_core: cohomology()'s H0 at its default tolerance; a frame exists only if the anchor's block has rank 4.
Usage: python glue.py <folder holding sheaf_core.py from serenity/sheaf-core-carry 1d3680e6>
"""
import hashlib, sys
from collections import deque
import numpy as np
sys.path.insert(0, sys.argv[1])
import sheaf_core as sc

def M(p):  # z p + w as a 2 x 4 real matrix on (zr, zi, wr, wi)
    return np.array([[p.real, -p.imag, 1, 0], [p.imag, p.real, 0, 1]])

def world(agents, radius, noise, seed):
    rng = np.random.default_rng(seed)
    pts = rng.random((400, 2)); true = pts[:, 0] + 1j * pts[:, 1]; centres = rng.random((agents, 2))
    z = (0.5 + rng.random(agents)) * np.exp(2j * np.pi * rng.random(agents))
    w = rng.random(agents) + 1j * rng.random(agents)
    maps = []
    for a, c in enumerate(centres):
        seen = np.flatnonzero(np.hypot(*(pts - c).T) <= radius)
        maps.append({int(s): (true[s] - w[a]) / z[a] + noise * (rng.normal() + 1j * rng.normal()) for s in seen})
    return maps, z, w

def sheaf(maps):
    names = [f"a{i}" for i in range(len(maps))]
    edges, tails, heads = [], [], []
    for a in range(len(maps)):
        for b in range(a + 1, len(maps)):
            for s in sorted(set(maps[a]) & set(maps[b])):
                edges.append((names[a], names[b])); tails.append(M(maps[a][s])); heads.append(M(maps[b][s]))
    base = sc.Base(tuple(names), tuple(edges))
    return sc.VectorSheaf(base, {n: 4 for n in names}, tuple(2 for _ in edges), tuple(tails), tuple(heads))

def pair_sim(pa, pb):  # (u, v) with u*pb + v ~= pa on the shared stations
    common = sorted(set(pa) & set(pb))
    A = np.array([[pb[s], 1] for s in common]); y = np.array([pa[s] for s in common])
    return np.linalg.lstsq(A, y, rcond=None)[0]

def chain(maps, anchor):
    frames = {anchor: (1 + 0j, 0j)}; todo = deque([anchor])
    while todo:
        a = todo.popleft()
        for b in range(len(maps)):
            if b not in frames and len(set(maps[a]) & set(maps[b])) >= 2:
                u, v = pair_sim(maps[a], maps[b]); za, wa = frames[a]
                frames[b] = (za * u, za * v + wa); todo.append(b)
    return frames

def lsq(F, anchor, n):
    d = sc.coboundary(F).toarray(); keep = [c for c in range(4 * n) if c // 4 != anchor]
    x = np.linalg.lstsq(d[:, keep], -d[:, 4 * anchor], rcond=None)[0]
    full = np.zeros(4 * n); full[keep] = x; full[4 * anchor] = 1.0
    return {a: (complex(full[4 * a], full[4 * a + 1]), complex(full[4 * a + 2], full[4 * a + 3])) for a in range(n)}

def position_error(frames, maps, agents, truth):
    est, tru = [], []
    for a in agents:
        for s, p in maps[a].items():
            est.append(frames[a][0] * p + frames[a][1]); tru.append(truth[s])
    est, tru = np.array(est), np.array(tru)
    A = np.column_stack([est, np.ones_like(est)]); c = np.linalg.lstsq(A, tru, rcond=None)[0]
    return float(np.sqrt(np.mean(np.abs(A @ c - tru) ** 2)))

if __name__ == "__main__":
    print("sheaf_core.py sha256", hashlib.sha256(open(sc.__file__, "rb").read()).hexdigest()[:16])
    agents, radius = 50, 0.13
    print(f"agents {agents}, radius {radius}, 400 stations; RMS position error after best similarity")
    for seed in (3200, 3201, 3202):
        rng = np.random.default_rng(seed); pts = rng.random((400, 2)); truth = pts[:, 0] + 1j * pts[:, 1]
        for noise in (0.0, 1e-6, 1e-4, 1e-3, 1e-2):
            maps, z, w = world(agents, radius, noise, seed)
            F = sheaf(maps)
            anchor = max(range(agents),
                         key=lambda a: sum(len(set(maps[a]) & set(maps[b])) >= 2 for b in range(agents)))
            ch = chain(maps, anchor); ls = lsq(F, anchor, agents); placed = sorted(ch)
            H = sc.cohomology(F)
            rank = np.linalg.matrix_rank(H.h0_basis[4 * anchor:4 * anchor + 4], tol=1e-8)
            print(f"seed {seed} noise {noise:g}: placed {len(placed)}; "
                  f"chain {position_error(ch, maps, placed, truth):.2e}, "
                  f"lsq {position_error(ls, maps, placed, truth):.2e} | sheaf_core dim H0 {H.dim_h0}, anchor block "
                  f"rank {rank} ({'a frame' if rank == 4 else 'no frame'})", flush=True)
