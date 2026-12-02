"""Ceiling, part 2: can a misreported map be seen? Pairwise (a partner sharing >= 3 stations leaves a residual) against
global (the misreport removes the consistent frames: the sheaf Laplacian's null space shrinks). Plus hand-built controls
for both counts. No accuracy measured; generic positions, exact data apart from the one distorted map.
"""
import numpy as np

def rows_for(pos, agents):
    rows = []
    for a in range(agents):
        for b in range(a + 1, agents):
            for s in set(pos[a]) & set(pos[b]):
                for part in (0, 1):
                    row = np.zeros(4 * agents)
                    for agent, sign in ((a, 1.0), (b, -1.0)):
                        p = pos[agent][s]
                        coeff = [p.real, -p.imag, 1, 0] if part == 0 else [p.imag, p.real, 0, 1]
                        row[4 * agent:4 * agent + 4] += sign * np.array(coeff)
                    rows.append(row)
    return np.array(rows)

def nullity(d):
    w = np.linalg.eigvalsh(d.T @ d)
    return int((w <= 1e-9 * max(w.max(), 1.0)).sum())

def pinned_to(d, anchor, agents):
    w, v = np.linalg.eigh(d.T @ d)
    null = v[:, w <= 1e-9 * max(w.max(), 1.0)]
    na = null[4 * anchor:4 * anchor + 4]
    ra = np.linalg.matrix_rank(na, tol=1e-6)
    return [a for a in range(agents) if np.linalg.matrix_rank(np.vstack([na, null[4 * a:4 * a + 4]]), tol=1e-6) == ra]

def pair_residual(pa, pb):
    """Least-squares residual of the best similarity taking pb's points onto pa's (common stations)."""
    common = sorted(set(pa) & set(pb))
    A = np.array([[pb[s], 1] for s in common])
    y = np.array([pa[s] for s in common])
    sol, *_ = np.linalg.lstsq(A, y, rcond=None)
    return np.linalg.norm(A @ sol - y)

def frames(true_pos_by_agent, rng):
    out = []
    for stations in true_pos_by_agent:
        z = (0.5 + rng.random()) * np.exp(2j * np.pi * rng.random()); w = rng.random() + 1j * rng.random()
        out.append({s: (t - w) / z for s, t in stations.items()})
    return out

def distort(pos_a, rng):
    return {s: p + 0.05 * (rng.normal() + 1j * rng.normal()) for s, p in pos_a.items()}

def detect(pos, a, agents, rng):
    bad = list(pos); bad[a] = distort(pos[a], rng)
    pairwise = any(len(set(bad[a]) & set(bad[b])) >= 3 and pair_residual(bad[a], bad[b]) > 1e-6
                   for b in range(agents) if b != a)
    glob = nullity(rows_for(bad, agents)) < nullity(rows_for(pos, agents))
    return pairwise, glob

def controls():
    rng = np.random.default_rng(1)
    t = {s: complex(*rng.random(2)) for s in range(8)}
    # Placement: A and B share 2 stations (pinned pairwise); C shares 1 with A and a different 1 with B.
    maps = frames([{0: t[0], 1: t[1], 2: t[2]}, {0: t[0], 1: t[1], 3: t[3]}, {2: t[2], 3: t[3], 4: t[4]}], rng)
    pinned = pinned_to(rows_for(maps, 3), 0, 3)
    print("control, placement: global pins", pinned, "(want [0, 1, 2]); C's pairwise shares:",
          len(set(maps[2]) & set(maps[0])), len(set(maps[2]) & set(maps[1])), "(want 1 1)")
    # Twisted triangle: each pair shares exactly 2 stations; distort one map.
    maps = frames([{0: t[0], 1: t[1], 2: t[2], 3: t[3]}, {2: t[2], 3: t[3], 4: t[4], 5: t[5]},
                   {4: t[4], 5: t[5], 0: t[0], 1: t[1]}], rng)
    print("control, triangle of 2-shares: (pairwise sees it, global sees it) =", detect(maps, 0, 3, rng),
          "(want False, True)")
    # A pair sharing 4 stations: pairwise sees it; global too.
    maps = frames([{0: t[0], 1: t[1], 2: t[2], 3: t[3]}, {0: t[0], 1: t[1], 2: t[2], 3: t[3]}], rng)
    print("control, a pair sharing 4: (pairwise, global) =", detect(maps, 0, 2, rng), "(want True, True)")

def run(stations, agents, radius, seed):
    rng = np.random.default_rng(seed)
    pts = rng.random((stations, 2)); centres = rng.random((agents, 2)); true = pts[:, 0] + 1j * pts[:, 1]
    seen = [np.flatnonzero(np.hypot(*(pts - c).T) <= radius) for c in centres]
    pos = frames([{int(s): true[s] for s in ss} for ss in seen], rng)
    d = rows_for(pos, agents)
    counts = {"both": 0, "pairwise only": 0, "global only": 0, "neither": 0}
    for a in range(agents):
        if len(pos[a]) < 2:
            continue
        p, g = detect(pos, a, agents, rng)
        counts["both" if p and g else "pairwise only" if p else "global only" if g else "neither"] += 1
    return counts

if __name__ == "__main__":
    controls()
    print("stations 400; seeds 3100-3102 (unused before); sums over 3 seeds; agents with >= 2 stations")
    for agents, radius in ((50, 0.09), (50, 0.13), (100, 0.09), (100, 0.13)):
        total = {}
        for s in range(3):
            for k, v in run(400, agents, radius, 3100 + s).items():
                total[k] = total.get(k, 0) + v
        print(f"agents {agents} radius {radius}: {total}", flush=True)
