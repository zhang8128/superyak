"""Does np.add.reduceat add left to right? Compare, for group sizes 2..140, float64 and complex128:
reduceat; a plain left fold; and x[0] + (a left fold of x[1:] started from -0.0), numpy's reduce shape for n-1 < 8."""
import functools, operator
import numpy as np
rng = np.random.default_rng(7)
for dtype in (np.float64, np.complex128):
    ltr_bad, first_plus_bad = [], []
    for n in range(2, 141):
        for trial in range(20):
            x = rng.standard_normal(n) * 10.0 ** rng.integers(-3, 4, n)
            if dtype is np.complex128:
                x = x + 1j * rng.standard_normal(n)
            x = x.astype(dtype)
            r = np.add.reduceat(x, [0])[0]
            ltr = functools.reduce(operator.add, x.tolist())
            fp = x[0] + functools.reduce(operator.add, x[1:].tolist(), dtype(-0.0))
            if r != ltr:
                ltr_bad.append(n); break
        for trial in range(20):
            x = rng.standard_normal(n).astype(np.float64)
            if dtype is np.complex128:
                x = (x + 1j * rng.standard_normal(n)).astype(dtype)
            r = np.add.reduceat(x, [0])[0]
            fp = x[0] + functools.reduce(operator.add, x[1:].tolist(), dtype(-0.0))
            if r != fp:
                first_plus_bad.append(n); break
    print(dtype.__name__, "left fold differs first at", ltr_bad[:6], "of", len(ltr_bad), "sizes;",
          "x0 + fold(rest) differs first at", first_plus_bad[:6], "of", len(first_plus_bad))
print(np.__version__)
