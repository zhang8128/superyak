"""Linear solves for the maps' stages. A stage solves its normal equations L x = rhs, L a weighted graph Laplacian, with
x[anchor] = 0: without the anchor's row and column, L is symmetric positive definite when the graph joins every agent to
the anchor, which the stages check before they solve and CG checks again for a direct caller (a piece apart from the
anchor otherwise gets a free constant, silently). stages._anchored_solve factors it (spsolve). CG here iterates:
conjugate gradients with a Jacobi (diagonal) preconditioner, vouching for each answer by its true residual. The scale
runs (docs/superpowers/results/2026-12-03-maps-pairs-scale/) found the factorization the fit's superlinear cost; CG
keeps a place in a fit only by a measured gain over it.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import cg

from swarm.ports import PortError, show


class CG:
    """A solve with stages._anchored_solve's arguments: CG(rtol, maxiter, jacobi)(n, anchor, rows, cols, vals, rhs).

    Its answer holds ||L x - rhs|| <= rtol ||rhs|| over the agents other than the anchor, computed from L after the run:
    CG's own stopping test reads a recurrence, so it runs to rtol / 10 to leave room. A run that doesn't converge
    in maxiter iterations (default 10 per unknown), an answer over its tolerance, and a right-hand side that isn't
    finite are refused with PortError. Each answer appends (iterations, relative residual) to `calls`. jacobi=True
    adds the diagonal (Jacobi) preconditioner. It is off by default: the solve confirm gave it its place only for a fit
    at least 15% faster at 100,000 agents on the Pi, and it was 10.8% (docs/superpowers/results/2026-12-03-maps-solve).
    """

    def __init__(self, rtol: float = 1e-10, maxiter: int | None = None, jacobi: bool = False) -> None:
        if not (type(rtol) is float and 0.0 < rtol < 1.0):  # nan fails the comparison
            raise PortError(f"CG's rtol must be a float above 0 and below 1, not {show(rtol)}")
        if maxiter is not None and not (type(maxiter) is int and maxiter >= 1):  # type(True) is bool, not int
            raise PortError(f"CG's maxiter must be a whole number of at least 1, not {show(maxiter)}")
        if type(jacobi) is not bool:
            raise PortError(f"CG's jacobi must be True or False, not {show(jacobi)}")
        self.rtol, self.maxiter, self.jacobi = rtol, maxiter, jacobi
        self.calls: list[tuple[int, float]] = []

    def __call__(self, n: int, anchor: int, rows: Any, cols: Any, vals: Any, rhs: np.ndarray) -> np.ndarray:
        x = np.zeros(n, dtype=rhs.dtype)
        keep = np.array([i for i in range(n) if i != anchor], dtype=np.intp)
        b = rhs[keep]
        if not np.all(np.isfinite(b)):
            raise PortError("the right-hand side is not finite, so CG has nothing to solve for")
        full = sp.coo_matrix((vals, (rows, cols)), shape=(n, n)).tocsr()
        full.eliminate_zeros()  # an entry that sums to 0 joins nothing in L x = rhs
        L = full.astype(rhs.dtype)[keep][:, keep]
        d = L.diagonal().real
        if not np.all(d > 0):
            raise PortError("an agent other than the anchor has no edge, so L has no positive diagonal to "
                            "precondition by")
        _, piece = connected_components(full, directed=False)
        apart = np.flatnonzero(piece != piece[anchor])
        if len(apart):  # whatever the right side: even x = 0 is one answer of many there
            raise PortError(f"the graph doesn't join every agent to the anchor: {len(apart)} of the {n} agents lie "
                            f"apart from the anchor (the first is agent {apart[0]}), so nothing fixes their values "
                            "relative to it")
        norm = float(np.linalg.norm(b))
        if norm == 0.0:  # a lone anchor, or nothing to move: x = 0 holds exactly
            self.calls.append((0, 0.0))
            return x
        maxiter = self.maxiter if self.maxiter is not None else 10 * len(keep)
        count = 0

        def tick(_: Any) -> None:
            nonlocal count
            count += 1

        M = sp.diags(1.0 / d) if self.jacobi else None
        y, info = cg(L, b, rtol=self.rtol / 10, atol=0.0, maxiter=maxiter, M=M, callback=tick)
        if info != 0:
            raise PortError(f"CG did not converge in {maxiter} iterations to a relative residual of {self.rtol:g}"
                            if info > 0 else f"CG refused its input (scipy's info {info})")
        with np.errstate(all="ignore"):  # an answer that isn't finite is refused just below, not warned about
            residual = float(np.linalg.norm(L @ y - b)) / norm
        if not residual <= self.rtol:  # nan fails the comparison too
            raise PortError(f"CG's answer has a relative residual of {residual:.3g}, over its tolerance {self.rtol:g}, "
                            f"after {count} iterations")
        self.calls.append((count, residual))
        x[keep] = y
        return x
