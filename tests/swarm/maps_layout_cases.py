"""Maps and helpers shared by the layout arms' tests (test_maps_layout.py for N, test_maps_native.py for R):
V's answer for an agent, an answer as exact bits, shifted and hand-built maps, and which bounds of V's band a
case trips. Not a test module."""
from __future__ import annotations

import numpy as np

from swarm.maps import partners as pa

K, M = 20, 4
SHIFTS = [0, 1e6 * (1 + 1j), 1e9 * (1 - 1j)]


def shifted(maps, by):
    return [{s: p + by for s, p in m.items()} for m in maps]


def by_v(maps, a, drawn):
    """V's answer for agent a and its draw, as pa._weighed hands it the candidates sharing 2 or more stations."""
    weighed = [(b, s) for b in drawn if len(s := pa._shared(maps, a, b)) >= 2]
    return pa._weighed_at_once(maps, a, weighed)


def bits(answer):
    """An answer with every w as its exact bits, so 0.1 + 0.2 and 0.3 differ, and the types checked."""
    if answer is None:
        return None
    assert all(type(w) is float and type(b) is int for w, b in answer)
    return [(w.hex(), b) for w, b in answer]


# Hand-built maps: agent 0 holds stations 0 to 3; agent 1 shares none of them, 2 shares one, 3 shares two, 4 all four.
def small(names=lambda s: s, scale=1.0):
    pos = [1 + 2j, -3 + 0.5j, 0.25 - 1j, 4 + 4j, -2 - 2j, 7 + 1j]
    held = {0: [0, 1, 2, 3], 1: [4, 5], 2: [0, 4, 5], 3: [1, 3, 5], 4: [0, 1, 2, 3, 5]}
    return [{names(s): complex(pos[s] * scale * (1 + 0.1 * a) + 0.01 * a * s) for s in held[a]} for a in range(5)]


def tripped(maps, a, drawn):
    """Which bounds of V's band each side of each weighed pair fails, by V's own formula for one pair: the control
    that a case reaches only the bound it is here for."""
    out = set()
    for b in drawn:
        stations = pa._shared(maps, a, b)
        if len(stations) < 2:
            continue
        for held in (maps[a], maps[b]):
            p = np.array([complex(held[s]) for s in stations])
            starts, sizes = np.array([0]), np.array([len(p)])
            with np.errstate(all="ignore"):
                spread = np.add.reduceat(np.abs(p - np.repeat(np.add.reduceat(p, starts) / sizes, sizes)) ** 2,
                                         starts)[0]
                total = np.add.reduceat(np.abs(p) ** 2, starts)[0]
            out |= {name for name, ok in [("LOW", spread >= pa.SPREAD_LOW), ("HIGH", spread <= pa.SPREAD_HIGH),
                                          ("SHARE", spread > pa.SPREAD_SHARE * total)] if not ok}
    return out


# Every position the same number, on three shared stations: their mean doesn't come out exact (a group of 2 or 4
# does), so the spread is a rounding's worth, over the band's floor but under SPREAD_SHARE of the sum of |p|^2.
ROUNDING = [{s: 0.1 + 0.7j for s in range(3)} for _ in range(2)]
