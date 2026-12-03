"""The pair fit's band probe: build step 2 of docs/superpowers/specs/2026-12-03-maps-pair-fit.md, measured before B is
called done (as Rio Grande's 261e9f83 measured arm V's band).

Seeded pairs of 2 to 300 stations, built at and around every margin of the spec's decision 4, each fitted by C
(st.pair_similarity_closed) one at a time and by B (partners._fitted_at_once, one pair a chunk, so each pair's margins
decide for it alone). Per family it counts the pairs where one refuses and the other doesn't, which must be 0; the
pairs B fitted by falling back whose values aren't C's bit for bit, which must be 0; and the worst difference where
both fit, by `close`'s scale |x_B - x_C| / max(1, |x_C|), which must be at most 1e-12 (decision 6, amended: B against
C). It also counts the pairs B decided alone, so a family where every pair fell back can't pass on C's work alone;
the honest family is the control, where B must decide nearly every pair alone.

Run from the repository root: OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python -W error
docs/superpowers/results/2026-12-03-maps-pair-fit-band/band_probe.py
Seed 9832: not the tests' 9830 and 9831, the development run's 9821 and 9822, or the confirm's 9823."""
from __future__ import annotations

import random
import sys
from datetime import datetime, timezone

import numpy as np

from swarm.maps import partners as pa
from swarm.maps import stages as st
from swarm.ports import PortError

SEED = 9832
SIZES = (2, 3, 5, 8, 17, 40, 100, 300)
EPS = [0.0] + [10 ** (-k / 2) for k in range(8, 36)]  # 1e-4 down to about 3e-18, by half decades, and exactly 0
TOLERANCE = 1e-12


def gauss(rng, scale=1.0):
    return complex(rng.gauss(0, scale), rng.gauss(0, scale))


def honest(rng, n, scale=1.0):
    """near = u far + v + noise 1e-3, with u a rotation and scale near 1: what the worlds' pairs look like."""
    far = [gauss(rng, scale) for _ in range(n)]
    u = complex(rng.uniform(0.5, 2), rng.uniform(-1, 1))
    v = gauss(rng, 5 * scale)
    return [u * x + v + gauss(rng, 1e-3 * scale) for x in far], far


def coinciding_far(rng, n, eps):
    """Every far position at one point, moved by eps of its size: eps 0 is the fresh reviewer's case."""
    p = complex(rng.uniform(-1e3, 1e3), rng.uniform(-1e3, 1e3))
    return [gauss(rng) for _ in range(n)], [p + eps * abs(p) * gauss(rng) for _ in range(n)]


def coinciding_near(rng, n, eps):
    far, near = coinciding_far(rng, n, eps)
    return near, far


def nearly_orthogonal(rng, n, eps):
    """Near deviations with their part along the far deviations taken out, then eps of the far ones put back: num is
    about eps sxx. With 2 stations nothing is left once that part is out, so near coincides."""
    far = [gauss(rng) for _ in range(n)]
    near = [gauss(rng) for _ in range(n)]
    fm, nm = sum(far) / n, sum(near) / n
    df = [x - fm for x in far]
    t = sum(a.conjugate() * (y - nm) for a, y in zip(df, near)) / sum(abs(a) ** 2 for a in df)
    return [y - t * a + eps * a for y, a in zip(near, df)], far


def shifted(rng, n, by):
    near, far = honest(rng, n)
    a = by * complex(rng.choice((1, -1)), rng.choice((1, -1)))
    b = by * complex(rng.choice((1, -1)), rng.choice((1, -1)))
    return [x + a for x in near], [x + b for x in far]  # each map moved in its own frame


def magnitudes(rng, n, powers):
    near, far = honest(rng, n)
    kn, kf = powers
    return [x * 10.0 ** kn for x in near], [x * 10.0 ** kf for x in far]


POWERS = (-160, -155, -151, -150, -149, -145, 0, 145, 149, 150, 151, 155, 160)
FAMILIES = [  # (name, build, parameters, repeats per size and parameter)
    ("honest (control)", lambda rng, n, _: honest(rng, n), [None], 250),
    ("coinciding far", coinciding_far, EPS, 10),
    ("coinciding near", coinciding_near, EPS, 10),
    ("nearly orthogonal", nearly_orthogonal, EPS, 10),
    ("shifted", shifted, [1e2, 1e3, 1e4, 1e5, 1e6, 1e9], 40),
    ("magnitudes", magnitudes, [(kn, kf) for kn in POWERS for kf in POWERS], 2),
]


def c_fit(near, far):
    try:
        return st.pair_similarity_closed(dict(enumerate(near)), dict(enumerate(far)))
    except PortError:
        return None


def b_fit(near, far):
    """(B's (u, v) or None if refused, whether B decided alone)."""
    maps = [dict(enumerate(near)), dict(enumerate(far))]
    try:
        got, fell_back = pa._fitted_at_once(maps, [(0, 1)], [tuple(range(len(far)))], 1)
    except PortError:
        return None, False
    return got[0], fell_back == 0


def tightest(near, far):
    """How near decision 4's tightest test a pair sits: the smallest of each quantity over its bound (or bound over
    quantity, for an upper bound). Over 1 passes every test; a pair B decides alone near 1 is just inside."""
    f, n = np.array(far, dtype=complex), np.array(near, dtype=complex)
    with np.errstate(all="ignore"):
        df, dn = f - f.mean(), n - n.mean()
        sxx, snn = np.sum(np.abs(df) ** 2), np.sum(np.abs(dn) ** 2)
        num = np.sum(df.conjugate() * dn)
        u = num / sxx
        v = n.mean() - u * f.mean()
        ratios = [sxx / pa.SPREAD_LOW, pa.SPREAD_HIGH / sxx, snn / pa.SPREAD_LOW, pa.SPREAD_HIGH / snn,
                  sxx / (pa.FIT_SHARE * np.sum(np.abs(f) ** 2)), snn / (pa.FIT_SHARE * np.sum(np.abs(n) ** 2)),
                  abs(num) / (pa.NUM_SHARE * np.sqrt(sxx) * np.sqrt(snn)),
                  abs(u) / pa.SPREAD_LOW, pa.SPREAD_HIGH / abs(u), abs(v) / pa.SPREAD_LOW, pa.SPREAD_HIGH / abs(v)]
    return float(min(ratios))


def gap(x, ref):
    return abs(x - ref) / max(1.0, abs(ref))


def main() -> int:
    print(f"band probe, seed {SEED}, Python {sys.version.split()[0]}, numpy {np.__version__}, "
          f"started {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC")
    print("family | pairs | C refuses | C refuses, B keeps | B refuses, C keeps | B alone | fallback not C's bits | "
          "worst B-C both fit | worst B-C, B alone | tightest margin, B alone")
    rng = random.Random(SEED)
    failed = False
    for name, build, params, repeats in FAMILIES:
        pairs = c_refuses = c_only = b_only = alone = bits = 0
        worst = worst_alone = 0.0
        nearest = float("inf")
        for n in SIZES:
            for param in params:
                for _ in range(repeats):
                    near, far = build(rng, n, param)
                    c = c_fit(near, far)
                    b, decided = b_fit(near, far)
                    pairs += 1
                    c_refuses += c is None
                    alone += decided
                    if c is None and b is not None:
                        c_only += 1
                    elif b is None and c is not None:
                        b_only += 1
                    elif c is not None:
                        g = max(gap(b[0], c[0]), gap(b[1], c[1]))
                        worst = max(worst, g)
                        if decided:
                            worst_alone = max(worst_alone, g)
                            nearest = min(nearest, tightest(near, far))
                        elif b != c:
                            bits += 1
        print(f"{name} | {pairs} | {c_refuses} | {c_only} | {b_only} | {alone} | {bits} | {worst:.3e} | "
              f"{worst_alone:.3e} | {nearest:.3g}")
        failed |= c_only > 0 or b_only > 0 or bits > 0 or worst > TOLERANCE
    print(f"finished {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC")
    print("VERDICT:", "FAIL" if failed else
          "PASS: no refusal disagreements, fallbacks are C's bits, both-fit within 1e-12")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
