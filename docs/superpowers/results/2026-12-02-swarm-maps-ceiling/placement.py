"""Ceiling count for partial maps in agents' own frames (no outcome measured: what CAN be determined, not how well).

Stations are uniform in the unit square. Each agent maps the stations within radius r of a random centre, in its own
similarity frame: true position = z * p + w (z, w complex). Two agents' maps sharing station s give one linear
constraint z_a p_as + w_a = z_b p_bs + w_b, so frames are a vector sheaf: R^4 per agent, R^2 per shared station.
- Pairwise (plain): a pair sharing >= 2 stations pins its relative frame; union-find over those pairs.
- Global (the sheaf's nearest global section): agent a is pinned to anchor r when, in the null space of the sheaf
  Laplacian L = d^T d, a's block is a function of r's (rank of [N_r; N_a] equals rank of N_r).
Prints, per setting: agents, mean stations per map, share of overlapping pairs that share exactly 1 station, agents
with >= 2 stations, the largest pairwise cluster, the global pinned set containing it, and the gain.
"""
import sys
import numpy as np

def run(stations, agents, radius, seed):
    rng = np.random.default_rng(seed)
    pts = rng.random((stations, 2))
    centres = rng.random((agents, 2))
    seen = [np.flatnonzero(np.hypot(*(pts - c).T) <= radius) for c in centres]
    theta = rng.random(agents) * 2 * np.pi
    scale = 0.5 + rng.random(agents)
    off = rng.random(agents) + 1j * rng.random(agents)
    true = pts[:, 0] + 1j * pts[:, 1]
    local = [((true[s] - off[a]) / (scale[a] * np.exp(1j * theta[a]))) for a, s in enumerate(seen)]
    pos = [dict(zip(s.tolist(), l)) for s, l in zip(seen, local)]
    rows = []  # each shared station: residual z_a p_a + w_a - z_b p_b - w_b, as 2 real rows over 4*agents columns
    shared = {}
    for a in range(agents):
        for b in range(a + 1, agents):
            common = set(pos[a]) & set(pos[b])
            if common:
                shared[(a, b)] = len(common)
            for s in common:
                for part in (0, 1):  # real, imaginary
                    row = np.zeros(4 * agents)
                    for agent, sign in ((a, 1.0), (b, -1.0)):
                        p = pos[agent][s]
                        # z = zr + i zi, w = wr + i wi; z p + w = (zr pr - zi pi + wr) + i (zr pi + zi pr + wi)
                        coeff = [p.real, -p.imag, 1, 0] if part == 0 else [p.imag, p.real, 0, 1]
                        row[4 * agent:4 * agent + 4] += sign * np.array(coeff)
                    rows.append(row)
    parent = list(range(agents))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for (a, b), k in shared.items():
        if k >= 2:
            parent[find(a)] = find(b)
    mappable = [a for a in range(agents) if len(seen[a]) >= 2]
    clusters = {}
    for a in mappable:
        clusters.setdefault(find(a), []).append(a)
    best = max(clusters.values(), key=len) if clusters else []
    pinned = 0
    if best and rows:
        d = np.array(rows)
        L = d.T @ d
        w, v = np.linalg.eigh(L)
        null = v[:, w <= 1e-9 * max(w.max(), 1.0)]
        anchor = best[0]
        na = null[4 * anchor:4 * anchor + 4]
        ra = np.linalg.matrix_rank(na, tol=1e-6)
        for a in mappable:
            block = np.vstack([na, null[4 * a:4 * a + 4]])
            pinned += np.linalg.matrix_rank(block, tol=1e-6) == ra
    ones = sum(k == 1 for k in shared.values())
    return dict(stations_per_map=np.mean([len(s) for s in seen]), pairs=len(shared),
                one_share=ones / max(len(shared), 1), mappable=len(mappable), pairwise=len(best), glob=pinned)

if __name__ == "__main__":
    stations = 400
    print("stations 400 in the unit square; seeds 3000-3004 (unused before); means over 5 seeds")
    print("agents radius | stations/map | overlapping pairs, share sharing 1 | mappable | pairwise | global | gain")
    for agents in (50, 150):
        for radius in (0.04, 0.06, 0.09, 0.13):
            out = [run(stations, agents, radius, 3000 + s) for s in range(5)]
            m = lambda k: np.mean([o[k] for o in out])
            print(f"{agents:4d} {radius:.2f} | {m('stations_per_map'):5.1f} | {m('pairs'):7.0f}, "
                  f"{m('one_share'):.2f} | "
                  f"{m('mappable'):5.1f} | {m('pairwise'):5.1f} | {m('glob'):5.1f} | {m('glob') - m('pairwise'):+5.1f}",
                  flush=True)
