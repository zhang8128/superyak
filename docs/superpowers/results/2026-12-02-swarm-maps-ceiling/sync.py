"""A fit whose residual can't shrink with scale (README "The shrink guess, tested": next candidate).
DEVELOPMENT seeds 3300-3304, declared here before the first run: they choose among fits and are spent by it. A
registration draws its seeds from a range none of these scripts has used.
- sync: (1) each pair sharing >= 2 stations gives its relative frame u = z_b / z_a by pairwise least squares;
  (2) rotations from the top eigenvector of the connection Laplacian's matrix (entries e^{-i arg u}; a sheaf of
  complex lines on the pair graph); (3) log scales by least squares on log|u| (gauge: anchor 0), which can't reach
  scale 0; (4) offsets by least squares on every shared station with the scales fixed (gauge: anchor 0).
- chain, lsq (anchored), eig (anchor-free): as in glue.py and shrink.py.
Error as in shrink.py (RMS position after the best similarity, over the agents the chain places); scale ratio for
sync at 1 hop and 3+ hops. Usage: python sync.py <folder holding sheaf_core.py from sheaf-core-carry 1d3680e6>
"""
import numpy as np
from glue import world, sheaf, chain, lsq, position_error, pair_sim
from shrink import hops, eig, ratios, gmean


def sync(maps, anchor):
    n = len(maps)
    pairs = [(a, b, *pair_sim(maps[a], maps[b])) for a in range(n) for b in range(a + 1, n)
             if len(set(maps[a]) & set(maps[b])) >= 2]
    M = np.zeros((n, n), dtype=complex)
    for a, b, u, _ in pairs:
        M[a, b] = np.exp(-1j * np.angle(u)); M[b, a] = np.conj(M[a, b])
    x = np.linalg.eigh(M)[1][:, -1]; x = x / np.abs(x)
    A = np.zeros((len(pairs) + 1, n)); y = np.zeros(len(pairs) + 1)
    for k, (a, b, u, _) in enumerate(pairs):
        A[k, b], A[k, a], y[k] = 1.0, -1.0, np.log(abs(u))
    A[-1, anchor] = 1.0
    z = np.exp(np.linalg.lstsq(A, y, rcond=None)[0]) * x
    rows, rhs = [], []
    for a in range(n):
        for b in range(a + 1, n):
            for s in set(maps[a]) & set(maps[b]):
                r = np.zeros(n, dtype=complex); r[a], r[b] = 1, -1
                rows.append(r); rhs.append(z[b] * maps[b][s] - z[a] * maps[a][s])
    r = np.zeros(n, dtype=complex); r[anchor] = 1; rows.append(r); rhs.append(0)
    w = np.linalg.lstsq(np.array(rows), np.array(rhs), rcond=None)[0]
    return {a: (z[a], w[a]) for a in range(n)}


if __name__ == "__main__":
    agents, radius = 50, 0.13
    print("seed noise | error: chain, lsq, eig, sync | sync scale ratio, 1 hop and >= 3 hops")
    for seed in (3300, 3301, 3302, 3303, 3304):
        rng = np.random.default_rng(seed); pts = rng.random((400, 2)); truth = pts[:, 0] + 1j * pts[:, 1]
        for noise in (0.0, 1e-4, 1e-3, 1e-2, 3e-2):
            maps, z, w = world(agents, radius, noise, seed)
            anchor = max(range(agents),
                         key=lambda a: sum(len(set(maps[a]) & set(maps[b])) >= 2 for b in range(agents)))
            dist = hops(maps, anchor); placed = sorted(dist); n = len(placed)
            sub = [maps[a] for a in placed]; zsub = [z[a] for a in placed]; at = placed.index(anchor)
            F = sheaf(sub)
            fits = {"chain": chain(sub, at), "lsq": lsq(F, at, n), "eig": eig(F, n), "sync": sync(sub, at)}
            err = {k: position_error(f, sub, range(n), truth) for k, f in fits.items()}
            rs = ratios(fits["sync"], sub, truth, zsub)
            near = [r for i, r in rs.items() if dist[placed[i]] == 1]
            far = [r for i, r in rs.items() if dist[placed[i]] >= 3]
            print(f"{seed} {noise:g} | {err['chain']:.2e}, {err['lsq']:.2e}, {err['eig']:.2e}, {err['sync']:.2e} | "
                  f"{gmean(near):.3f}, {gmean(far):.3f}", flush=True)
