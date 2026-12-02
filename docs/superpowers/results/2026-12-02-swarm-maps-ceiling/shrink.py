"""Test the guess in README "Gluing noisy maps": anchored least squares shrinks other frames' scales toward the
zero-scale gauge. Diagnosis on the same seeds (3200-3202) and world as glue.py; not a registration.
All three fits use the agents the chain places and the stations they share, nothing else.
- lsq: anchored least squares (the anchor's frame is the identity), as in glue.py.
- eig: no anchor. Eliminate the offsets, then take the smallest eigenvector of the scales' quadratic form (scales
  normalized, so the zero-scale gauge is excluded).
Scale ratio = |c * fitted scale| / |true scale| after the best similarity c to the truth; 1 is no shrink. Reported as
the geometric mean over agents 1 hop from the anchor and over agents 3 or more hops away (hops along >= 2-share
pairs). Usage: python shrink.py <folder holding sheaf_core.py from serenity/sheaf-core-carry 1d3680e6>
"""
from collections import deque
import numpy as np
from glue import world, sheaf, chain, lsq, position_error, sc


def hops(maps, anchor):
    dist = {anchor: 0}; todo = deque([anchor])
    while todo:
        a = todo.popleft()
        for b in range(len(maps)):
            if b not in dist and len(set(maps[a]) & set(maps[b])) >= 2:
                dist[b] = dist[a] + 1; todo.append(b)
    return dist


def eig(F, n):
    d = sc.coboundary(F).toarray(); L = d.T @ d
    Z = [4 * a + k for a in range(n) for k in (0, 1)]; W = [4 * a + k for a in range(n) for k in (2, 3)]
    pw = np.linalg.pinv(L[np.ix_(W, W)])
    Q = L[np.ix_(Z, Z)] - L[np.ix_(Z, W)] @ pw @ L[np.ix_(W, Z)]
    z = np.linalg.eigh(Q)[1][:, 0]; w = -pw @ L[np.ix_(W, Z)] @ z
    return {a: (complex(z[2 * a], z[2 * a + 1]), complex(w[2 * a], w[2 * a + 1])) for a in range(n)}


def ratios(frames, maps, truth, ztrue):
    est, tru = [], []
    for a in frames:
        for s, p in maps[a].items():
            est.append(frames[a][0] * p + frames[a][1]); tru.append(truth[s])
    est, tru = np.array(est), np.array(tru)
    c = np.linalg.lstsq(np.column_stack([est, np.ones_like(est)]), tru, rcond=None)[0][0]
    return {a: abs(c * frames[a][0]) / abs(ztrue[a]) for a in frames}


def gmean(xs):
    return float(np.exp(np.mean(np.log(xs)))) if xs else float("nan")


if __name__ == "__main__":
    agents, radius = 50, 0.13
    print("seed noise | error: chain, lsq, eig | scale ratio, 1 hop and >= 3 hops: lsq ; eig")
    for seed in (3200, 3201, 3202):
        rng = np.random.default_rng(seed); pts = rng.random((400, 2)); truth = pts[:, 0] + 1j * pts[:, 1]
        for noise in (0.0, 1e-4, 1e-3, 1e-2):
            maps, z, w = world(agents, radius, noise, seed)
            anchor = max(range(agents),
                         key=lambda a: sum(len(set(maps[a]) & set(maps[b])) >= 2 for b in range(agents)))
            dist = hops(maps, anchor); placed = sorted(dist); n = len(placed)
            sub = [maps[a] for a in placed]; zsub = [z[a] for a in placed]; at = placed.index(anchor)
            F = sheaf(sub)
            fits = {"chain": chain(sub, at), "lsq": lsq(F, at, n), "eig": eig(F, n)}
            err = {k: position_error(f, sub, range(n), truth) for k, f in fits.items()}
            band = {k: [[r for i, r in ratios(fits[k], sub, truth, zsub).items() if test(dist[placed[i]])]
                        for test in (lambda h: h == 1, lambda h: h >= 3)] for k in ("lsq", "eig")}
            print(f"{seed} {noise:g} | {err['chain']:.2e}, {err['lsq']:.2e}, {err['eig']:.2e} | "
                  f"{gmean(band['lsq'][0]):.3f}, {gmean(band['lsq'][1]):.3f} ; "
                  f"{gmean(band['eig'][0]):.3f}, {gmean(band['eig'][1]):.3f}", flush=True)
