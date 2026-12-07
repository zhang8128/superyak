"""EXPLORATORY, not registered: what it costs to hand back the shared stations' names from an object array (the
spec's decision 1) rather than from np.asarray of the names, which changes some names; and which names change.

On the kept pairs of `scale.graph` at one seed and size, the shared stations' codes are found as
assemble_ceiling.py finds them (keyed rows, one searchsorted, 65,536 pairs a chunk). Then each pair's names are made
into a tuple two ways, timed apart (best of `repeats`): from np.asarray(stations), as the ceiling did, and from
np.fromiter(stations, dtype=object). Both must give `scale.graph`'s `shared` exactly. Then, on four small sets of
names, whether each way gives back the very same objects (`is`). Prints one JSON row.

    PYTHONPATH=<checkout> python names_timing.py <seed> <agents> [repeats]
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

from swarm.maps import fits, layout, partners as pa, scale, world

SMALL, NOISE, CHUNK = 50, 1e-3, pa.CHUNK


def rows(lay, agents):
    start, size = lay.ptr[agents], lay.ptr[agents + 1] - lay.ptr[agents]
    item = np.repeat(np.arange(len(agents), dtype=np.int64), size)
    first = np.zeros(len(agents), dtype=np.int64)
    np.cumsum(size[:-1], out=first[1:])
    at = np.arange(int(size.sum()), dtype=np.int64) - np.repeat(first, size) + np.repeat(start, size)
    return at, item


def codes(lay, A, B):
    """Each chunk's shared codes, and where each pair's run of them starts."""
    S, out = len(lay.stations), []
    for begin in range(0, len(A), CHUNK):
        a, b = A[begin:begin + CHUNK], B[begin:begin + CHUNK]
        at_a, item_a = rows(lay, a)
        at_b, item_b = rows(lay, b)
        key_a, key_b = item_a * S + lay.code[at_a], item_b * S + lay.code[at_b]
        where = np.searchsorted(key_b, key_a)
        where[where == len(key_b)] = 0
        hit = key_b[where] == key_a
        sizes = np.bincount(item_a[hit], minlength=len(a))
        starts = np.zeros(len(a), dtype=np.int64)
        np.cumsum(sizes[:-1], out=starts[1:])
        out.append((lay.code[at_a[hit]], starts))
    return out


def tuples(names, chunks):
    shared = []
    for code, starts in chunks:
        shared += map(tuple, map(np.ndarray.tolist, np.split(names[code], starts[1:])))
    return shared


def best(f, repeats):
    times, out = [], None
    for _ in range(repeats):
        t0 = time.perf_counter(); out = f(); times.append(time.perf_counter() - t0)
    return min(times), out


def same_objects(names):
    """Whether each way gives back the very names, for a set of names and the codes [last, first]."""
    pick = [len(names) - 1, 0]
    want = [names[i] for i in pick]
    plain = np.asarray(names)[pick].tolist()
    held = np.fromiter(names, dtype=object, count=len(names))[pick].tolist()
    return {"asarray": all(x is y for x, y in zip(plain, want)), "asarray_equal": plain == want,
            "object": all(x is y for x, y in zip(held, want))}


def main(seed: int, agents: int, repeats: int) -> dict:
    w = world.nested(seed, agents, NOISE)
    anchor = fits.anchor(world.nested(seed, SMALL, NOISE).maps)
    g = scale.graph(w.maps, anchor, seed)
    maps = pa._maps(w.maps)
    lay = layout.build(maps)
    A = np.fromiter((g.agents[i] for i, _, _, _ in g.pairs), np.int64, len(g.pairs))
    B = np.fromiter((g.agents[j] for _, j, _, _ in g.pairs), np.int64, len(g.pairs))
    chunks = codes(lay, A, B)
    want = [s for _, _, s in g.shared]
    plain_s, plain = best(lambda: tuples(np.asarray(lay.stations), chunks), repeats)
    plain_ok = plain == want
    del plain
    held_s, held = best(lambda: tuples(np.fromiter(lay.stations, dtype=object, count=len(lay.stations)), chunks),
                        repeats)
    cases = {"int and float": (1, 2.5, 3), "str": ("a", "b", "c"), "tuple": ((0, 1), (0, 2), (1, 0)),
             "bool, int and float": (False, 2, 3.5)}
    return {"seed": seed, "agents": agents, "pairs": len(want), "entries": int(sum(map(len, want))),
            "stations": len(lay.stations), "asarray_s": round(plain_s, 4), "object_s": round(held_s, 4),
            "object_over_asarray": round(held_s / plain_s, 4), "asarray_is_graph": plain_ok,
            "object_is_graph": held == want, "numpy": np.__version__,
            "same_objects": {k: same_objects(v) for k, v in cases.items()}}


if __name__ == "__main__":
    print(json.dumps(main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 3)))
