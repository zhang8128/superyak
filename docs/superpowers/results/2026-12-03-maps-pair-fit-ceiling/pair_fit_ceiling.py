"""Exploratory, not registered (Serenity, 3 December 2026): the ceiling for fitting graph_capped's kept pairs at once,
measured before a spec sets its bars. On scale.graph's graph (k = 20, m = 4, weighing V) it reports:
- how many shared stations a kept pair has, which sets an at-once fit's memory;
- the kept pairs' loop with the registered lstsq, with the closed form one pair at a time, and with the closed form's
  formula for every pair at once in numpy, given the stations the Graph's `shared` already holds (gather and
  arithmetic timed apart);
- the tree's lstsq calls, which _place makes and an at-once fit of the kept pairs leaves alone;
- each fit's worst disagreement with lstsq, and how close any pair comes to having no spread (V's SPREAD_SHARE test).
Run from the maps-weigh worktree, one thread:
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python pair_fit_ceiling.py <seed> <agents>
"""
import json
import sys
import time

import numpy as np

from swarm.maps import fits, partners as pa, stages as st, world

seed, agents = int(sys.argv[1]), int(sys.argv[2])
anchor = fits.anchor(world.nested(seed, 50, 1e-3).maps)  # as direct_build.py's main sets it
maps = world.nested(seed, agents, 1e-3).maps
t0 = time.perf_counter()
g = pa.graph_capped(maps, anchor, 20, 4, seed, weighing="V")
build_s = time.perf_counter() - t0
M = g.maps
pairs = [(a, b) for a, b, _, _ in g.pairs]
assert [(a, b) for a, b, _ in g.shared] == pairs  # `shared` lists the kept pairs in pairs' order
commons = [s for _, _, s in g.shared]
sizes = np.array([len(c) for c in commons])
assert sizes.min() >= 2


def best(f, repeat=2):
    times, out = [], None
    for _ in range(repeat):
        t = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - t)
    return min(times), out


def gather():
    n = np.array([complex(M[a][s]) for (a, b), c in zip(pairs, commons) for s in c])  # near: u * far + v ~ near
    f = np.array([complex(M[b][s]) for (a, b), c in zip(pairs, commons) for s in c])
    return n, f


starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))


def arithmetic(n, f):
    fm, nm = np.add.reduceat(f, starts) / sizes, np.add.reduceat(n, starts) / sizes
    df, dn = f - np.repeat(fm, sizes), n - np.repeat(nm, sizes)
    sxx = np.add.reduceat(np.abs(df) ** 2, starts)
    u = np.add.reduceat(df.conjugate() * dn, starts) / sxx
    return u, nm - u * fm, sxx


from itertools import chain
from operator import itemgetter

total = int(sizes.sum())


def gather_fast():  # each kept pair shares 2 or more stations, so itemgetter(*c) returns a tuple
    n = np.fromiter(chain.from_iterable(itemgetter(*c)(M[a]) for (a, b), c in zip(pairs, commons)), complex, total)
    f = np.fromiter(chain.from_iterable(itemgetter(*c)(M[b]) for (a, b), c in zip(pairs, commons)), complex, total)
    return n, f


lstsq_s, ref = best(lambda: [st.pair_similarity(M[a], M[b]) for a, b in pairs])
closed_s, closed = best(lambda: [st.pair_similarity_closed(M[a], M[b]) for a, b in pairs])
gather_s, (n, f) = best(gather)
arith_s, (u, v, sxx) = best(lambda: arithmetic(n, f))
gather_fast_s, (n2, f2) = best(gather_fast)
same_gather = bool(np.array_equal(n, n2) and np.array_equal(f, f2))
tree_s, _ = best(lambda: [st.pair_similarity(M[p], M[c]) for p, c, _, _ in g.tree])
ru, rv = np.array([x for x, _ in ref]), np.array([y for _, y in ref])


def worst(us, vs):
    du = np.abs(us - ru) / np.abs(ru)
    dv = np.abs(vs - rv) / np.maximum(np.abs(rv), 1.0)
    i = int(np.argmax(np.maximum(du, dv)))
    return {"worst_u": float(du.max()), "worst_v": float(dv.max()), "at_pair_stations": int(sizes[i])}


share = sxx / np.add.reduceat(np.abs(f) ** 2, starts)  # spread over sum |p|^2, as V's SPREAD_SHARE tests the weighing
print(json.dumps({
    "seed": seed, "agents": agents, "placed": len(g.agents), "pairs": len(pairs), "tree": len(g.tree),
    "build_s": round(build_s, 3),
    "stations_per_pair": {"mean": round(float(sizes.mean()), 3), "median": float(np.median(sizes)),
                          "p99": float(np.percentile(sizes, 99)), "max": int(sizes.max()), "total": int(sizes.sum())},
    "lstsq_loop_s": round(lstsq_s, 3), "closed_loop_s": round(closed_s, 3),
    "at_once_gather_s": round(gather_s, 3), "at_once_arith_s": round(arith_s, 3),
    "at_once_s": round(gather_s + arith_s, 3), "at_once_gather_fast_s": round(gather_fast_s, 3), "same_gather": same_gather,
    "at_once_fast_vs_lstsq": round(lstsq_s / (gather_fast_s + arith_s), 2), "tree_lstsq_s": round(tree_s, 3),
    "lstsq_share_of_build": round(lstsq_s / build_s, 4), "tree_share_of_build": round(tree_s / build_s, 4),
    "closed_vs_lstsq": round(lstsq_s / closed_s, 2), "at_once_vs_lstsq": round(lstsq_s / (gather_s + arith_s), 2),
    "at_once_vs_closed": round(closed_s / (gather_s + arith_s), 2),
    "closed_agree": worst(np.array([x for x, _ in closed]), np.array([y for _, y in closed])),
    "at_once_agree": worst(u, v), "at_once_equal_closed_bits": int(sum(1 for x, y, (cu, cv) in zip(u.tolist(), v.tolist(), closed) if x == cu and y == cv)), "at_once_nonfinite": int((~np.isfinite(u) | ~np.isfinite(v)).sum()),
    "least_spread_share": float(share.min()),
    "spread_share_under": {str(x): int((share < x).sum()) for x in (1e-24, 1e-12, 1e-8, 1e-4)},
    "bytes_per_station_entry_arrays": 16 * 6,  # n, f, df, dn, and two temporaries of complex128 at once, about
}))
