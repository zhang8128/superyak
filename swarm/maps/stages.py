"""The gluing stages (pre-registration 2026-12-02-maps-glue-preregistration.md, "The fits").

`graph` places the agents joined to the anchor by pairs sharing 2 or more stations. A fit is then three stages:
- rotations: `rotations_tree` (products along the breadth-first tree) or `rotations_sheaf` (the top eigenvector of
  the connection Laplacian's matrix, a sheaf of complex lines on the pair graph);
- scales: `scales_tree` (products along the tree) or `scales_log` (least squares on log scale differences);
- offsets: `offsets_tree` (carried along the tree; the tree's own frames only) or `offsets_global` (least
  squares over every shared station).

Frames are relative to the anchor, whose rotation and scale are 1 and offset 0: an agent's local point p sits at
z * p + w in the anchor's frame. `offsets_global_dense` is the development scripts' dense solve, kept only for the
registered sparse-against-dense check; no fit uses it.
"""
from __future__ import annotations

import cmath
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import ArpackError, LinearOperator, eigsh, spsolve

from swarm.ports import PortError, show, whole

Pair = tuple[int, int, complex, complex]


@dataclass(frozen=True)
class Graph:
    maps: tuple[Mapping[int, complex], ...]          # the placed agents' maps
    agents: tuple[int, ...]                          # their indices in the world, ascending
    anchor: int                                      # the anchor's index among them
    pairs: tuple[Pair, ...]                          # (a, b, u, v), a < b, sharing >= 2: u * p_b + v ~ p_a
    tree: tuple[Pair, ...]                           # (parent, child, u, v), breadth-first: u * p_child + v ~ p_parent
    shared: tuple[tuple[int, int, tuple[int, ...]], ...]   # (a, b, stations), a < b, sharing >= 1


def pair_similarity(near: Mapping[int, complex], far: Mapping[int, complex]) -> tuple[complex, complex]:
    """(u, v) with u * far + v closest to near on their shared stations, by least squares."""
    common = sorted(set(near) & set(far))
    A = np.array([[far[s], 1] for s in common])
    y = np.array([near[s] for s in common])
    u, v = np.linalg.lstsq(A, y, rcond=None)[0]
    if not (np.isfinite(u) and np.isfinite(v) and abs(u) > 0):
        raise PortError("a pair's shared stations fix no frame between them")
    return complex(u), complex(v)


def pair_similarity_closed(near: Mapping[int, complex], far: Mapping[int, complex]) -> tuple[complex, complex]:
    """pair_similarity's least squares in closed form, in plain Python: u = sum conj(f - mean f)(n - mean n) /
    sum |f - mean f|^2 and v = mean n - u mean f, over the shared stations. Unlike the general solver it refuses a pair
    sharing one station (graph never fits one). Not the registered path: graph uses it only when given it."""
    try:  # none shared or no spread (one station, or all coincide) divides by zero; a huge value overflows
        common = sorted(set(near) & set(far))
        f = [complex(far[s]) for s in common]
        n = [complex(near[s]) for s in common]
        fm, nm = sum(f) / len(f), sum(n) / len(n)
        sxx = sum(abs(x - fm) ** 2 for x in f)
        u = sum((x - fm).conjugate() * (y - nm) for x, y in zip(f, n)) / sxx
        v = nm - u * fm
    except (ArithmeticError, TypeError, ValueError):
        raise PortError("a pair's shared stations fix no frame between them") from None
    if not (abs(u) > 0 and np.isfinite(abs(u) + abs(v))):  # u = 0 maps far onto one point; NaN or inf fix nothing
        raise PortError("a pair's shared stations fix no frame between them")
    return u, v


def shared_counts(maps: Sequence[Mapping[int, complex]]) -> dict[tuple[int, int], int]:
    holders = defaultdict(list)
    for a, held in enumerate(maps):
        for s in held:
            holders[s].append(a)
    counts: dict[tuple[int, int], int] = defaultdict(int)
    for agents in holders.values():
        for i, a in enumerate(agents):
            for b in agents[i + 1:]:
                counts[(a, b)] += 1
    return counts


def _place(maps: Sequence[Mapping], anchor: int, near: Mapping[int, list[int]], similarity: Any
           ) -> tuple[tuple[int, ...], dict[int, int], tuple[Pair, ...]]:
    """Breadth-first from the anchor over `near` (an agent to its partners, every agent a key), each agent's partners
    in increasing order: the placed agents, ascending; each one's index among them; and the tree, (parent, child, u, v)
    in placement order with (u, v) from `similarity`. st.graph's placement, and the capped graph's
    (swarm/maps/partners.py)."""
    seen, edges, todo = {anchor}, [], deque([anchor])
    while todo:
        a = todo.popleft()
        for b in sorted(near[a]):
            if b not in seen:
                seen.add(b); todo.append(b)
                edges.append((a, b, *similarity(maps[a], maps[b])))
    agents = tuple(sorted(seen))
    index = {a: i for i, a in enumerate(agents)}
    return agents, index, tuple((index[a], index[b], u, v) for a, b, u, v in edges)


def graph(maps: Any, anchor: Any, similarity: Any = pair_similarity) -> Graph:
    """Place the agents the anchor reaches by pairs sharing 2 or more stations, in breadth-first order. Each pair's
    (u, v) comes from `similarity`: the registered pair_similarity unless another implementation is given."""
    if not isinstance(maps, Sequence) or not maps or not all(isinstance(m, Mapping) for m in maps):
        raise PortError("maps must be a non-empty list of maps")
    anchor = whole("anchor", anchor, 0, len(maps) - 1)
    _checked_maps(maps)
    counts = shared_counts(maps)
    near = defaultdict(list)
    for (a, b), k in counts.items():
        if k >= 2:
            near[a].append(b); near[b].append(a)
    agents, index, tree = _place(maps, anchor, near, similarity)
    placed = tuple(maps[a] for a in agents)
    pairs, shared = [], []
    for (a, b), k in sorted(counts.items()):
        if a in index and b in index:
            i, j = index[a], index[b]
            shared.append((i, j, tuple(sorted(set(maps[a]) & set(maps[b])))))
            if k >= 2:
                pairs.append((i, j, *similarity(maps[a], maps[b])))
    return Graph(placed, agents, index[anchor], tuple(pairs), tree, tuple(shared))



def _checked_maps(maps: Sequence[Mapping]) -> None:
    """The builders' refusals before any pair is made (st.graph's and partners.graph_capped's alike): a position that
    isn't a finite number, and stations of kinds that don't compare. pair_similarity hands positions straight to numpy's
    least squares, and fits.error reads every evaluated agent's positions: unchecked, a string, None or 10**400 gave
    numpy's UFuncTypeError, and a NaN LinAlgError with LAPACK's "illegal value" lines on stderr (step 5 of spec
    2026-12-03-maps-pairs-per-agent.md, and Rio Grande's review of it, for a station only one agent holds)."""
    for agent, held in enumerate(maps):
        for station, position in held.items():
            if not _finite_number(position):
                raise PortError(f"station {show(station)} in agent {show(agent)}'s map is at {show(position)}, not a "
                                "finite position")
    _stations_in_order(maps)


def _stations_in_order(maps: Sequence[Mapping]) -> None:
    """A pair's shared stations are kept sorted, and partners' draw walks each map's stations sorted, so stations of
    kinds that don't compare are refused by name, not by sorted's TypeError."""
    stations = set().union(*maps)
    try:
        sorted(stations)
    except TypeError:
        kinds = " and ".join(sorted({type(s).__name__ for s in stations}))
        raise PortError(f"the maps' stations can't be put in order ({kinds}), so neither a pair's shared stations nor "
                        "a draw has a fixed order") from None


TINY = np.finfo(float).tiny  # the smallest normal float, 2.2e-308


def _ratios(edges: Sequence, kind: str) -> np.ndarray:
    """The edges' u, refused unless each is a frame ratio: a number, finite and not 0. Unchecked, a NaN u gave NaN
    rotations and scales or numpy's LinAlgError, and an infinite u or a u of 0, whose angle numpy calls 0, gave
    rotation 1 without a word (tests/swarm/test_maps_refusals.py). graph() makes no such edge. The array is built
    with no dtype and refused unless numpy made it numeric: np.fromiter(dtype=complex) reads the string "1" as 1."""
    try:
        u = np.asarray([e[2] for e in edges])
    except (TypeError, ValueError, IndexError):
        raise PortError(f"a {kind}'s u is not a number, so it is not a frame ratio") from None
    if u.ndim != 1 or u.dtype.kind not in "biufc":
        raise PortError(f"a {kind}'s u is not a number, so it is not a frame ratio")
    with np.errstate(all="ignore"):  # a long double past float's range casts to inf: refused just below, unwarned
        u = u.astype(complex)
    size = np.abs(u)  # numpy's complex modulus is hypot: past float's range it gives inf without a warning
    # Rio Grande's rule (d67ae6cb): |u| finite and at least the smallest normal float. It holds every u finite and
    # not 0, and refuses one whose modulus overflows (1.7e308(1+i)) or whose u / |u| does (5e-324(1+i)).
    bad = ~(np.isfinite(size) & (size >= TINY))
    if bad.any():
        e = edges[int(np.argmax(bad))]
        raise PortError(f"the {kind} ({show(e[0])}, {show(e[1])}) has u = {show(e[2])}, which is not a frame ratio: "
                        "one is finite, and its modulus too, at least the smallest normal float")
    return u


NUMBER = (int, float, complex, np.number)  # what a position or a translation may be; np.str_ is not an np.number


def _finite_number(x: Any) -> bool:
    """x is a NUMBER and finite as a complex. Not np.isfinite: it raises TypeError on any whole number past int64,
    10**20 too. complex() takes every whole number in float's range and raises OverflowError past it (10**400)."""
    if not isinstance(x, NUMBER):
        return False
    try:
        return cmath.isfinite(complex(x))
    except OverflowError:
        return False


def _shared_fault(g: Graph) -> str:
    """Why a stage's sums over shared stations failed or came out not finite: the first shared station a map doesn't
    hold, or whose position isn't a finite number. Called only on that failure, so honest input pays nothing."""
    for a, b, stations in g.shared:
        for k in (a, b):
            for station in stations:
                if station not in g.maps[k]:
                    return (f"agent {show(k)}'s map does not hold station {show(station)}, which g.shared lists for "
                            f"the pair ({show(a)}, {show(b)})")
                if not _finite_number(g.maps[k][station]):
                    return (f"station {show(station)} in agent {show(k)}'s map is at {show(g.maps[k][station])}, "
                            "not a finite position")
    return ("the shared stations' positions, times their frames, overflow the sums: no finite position comes "
            "out")


def _joined(g: Graph, edges: Sequence, kind: str) -> None:
    """Refuse unless `edges` (g.pairs or g.shared, each edge's first two entries its agents) join every placed agent to
    the anchor. Nothing ties an agent in another piece to the anchor's frame, so its rotation, scale or offset is
    undetermined: unchecked, both global offsets gave NaN with only a MatrixRankWarning, scales_log blamed floating
    point range and the sheaf a repeated top eigenvalue (step 4 of spec 2026-12-03-maps-pairs-per-agent.md).
    graph() and graph_capped place only agents their pairs join; each stage checks it just before its solve, after
    its own checks of what it reads."""
    n = len(g.agents)
    a = np.fromiter((e[0] for e in edges), dtype=np.intp, count=len(edges))
    b = np.fromiter((e[1] for e in edges), dtype=np.intp, count=len(edges))
    _, piece = connected_components(sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
    apart = np.flatnonzero(piece != piece[g.anchor])
    if len(apart):
        raise PortError(f"the graph's {kind} don't join every placed agent to the anchor: {len(apart)} of the {n} lie "
                        f"apart from it (the first is agent {apart[0]}), so nothing fixes their frames relative to it")


def rotations_tree(g: Graph) -> np.ndarray:
    _ratios(g.tree, "tree edge")
    r = np.ones(len(g.agents), dtype=complex)
    for parent, child, u, _ in g.tree:
        r[child] = r[parent] * u / abs(u)
    return r


def rotations_sheaf(g: Graph) -> np.ndarray:
    _ratios(g.pairs, "pair")
    _joined(g, g.pairs, "pairs")
    n = len(g.agents)
    M = np.zeros((n, n), dtype=complex)
    for a, b, u, _ in g.pairs:
        M[a, b] = np.exp(-1j * np.angle(u)); M[b, a] = np.conj(M[a, b])
    lam, vectors = np.linalg.eigh(M)
    return _unit_rotations(g, lam, vectors[:, -1])


def _unit_rotations(g: Graph, lam: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The sheaf's rule after the eigen-solve, for both implementations: refuse a repeated top eigenvalue, then each
    agent's rotation is its entry of the top eigenvector x, made unit and turned so the anchor's is 1. lam ascending,
    its last two the top two."""
    if len(lam) > 1 and lam[-1] - lam[-2] <= 1e-9 * max(1.0, abs(lam[-1])):
        raise PortError("the sheaf leaves the rotations undetermined: its top eigenvalue is repeated (a loop whose "
                        "rotations compose to a half turn does this)")
    if np.any(np.abs(x) < 1e-12):  # partners that disagree by a half turn about an agent (test_maps_fast_sheaf)
        raise PortError("the sheaf's top eigenvector vanishes at an agent, so it gives that agent no rotation")
    x = x / np.abs(x)
    r = x / x[g.anchor]
    r[g.anchor] = 1
    return r


def rotations_sheaf_sparse(g: Graph) -> np.ndarray:
    """rotations_sheaf by a sparse matrix and Lanczos (scipy's eigsh): only the top two eigenvalues and the top
    eigenvector, which is all the registered stage uses, from a fixed start. That makes it repeatable in practice,
    not by construction: scipy 1.17.1's eigsh hands a complex matrix to eigs without its rng (arpack.py, read on the
    Mac), so when ARPACK asks for a fresh vector, eigs draws one from a generator the OS seeds (Rio Grande,
    b25a765c: 72 draws in one call on a star of 50, none on the development worlds, and 60 runs on each of 10 stars
    and bipartite graphs gave one bit pattern). Lanczos from one start finds one copy of a repeated eigenvalue, so
    the second comes from the matrix with the top eigenvector projected out: its top eigenvalue is the second
    counted with repeats, and a half-turn loop is refused as the registered stage refuses it. That run needs its own
    start: the first start's part in a repeated top space is exactly the vector projected out, so from it the
    deflated run could never see the other copy (it missed it at 200 and 400 agents). Below 4 agents it is the
    registered stage (ARPACK takes k < n - 1). A second implementation of the rotations port; nothing registered
    uses it."""
    n, m = len(g.agents), len(g.pairs)
    if n < 4:
        return rotations_sheaf(g)
    a = np.fromiter((i for i, _, _, _ in g.pairs), dtype=np.intp, count=m)
    b = np.fromiter((j for _, j, _, _ in g.pairs), dtype=np.intp, count=m)
    phase = np.exp(-1j * np.angle(_ratios(g.pairs, "pair")))
    _joined(g, g.pairs, "pairs")  # with 4 or more agents, this refuses a graph with no pairs too
    M = sp.coo_matrix((np.concatenate([phase, phase.conj()]), (np.concatenate([a, b]), np.concatenate([b, a]))),
                      shape=(n, n)).tocsr()
    first, second_start = (np.random.default_rng(seed).standard_normal(n).astype(complex) for seed in (0, 1))
    try:
        top, x = eigsh(M, k=1, which="LA", v0=first, tol=0)
    except ArpackError as e:  # ArpackNoConvergence is one too
        raise PortError(f"Lanczos found no top eigenvector of the sheaf: {str(e)[:200]}") from None
    x = x[:, 0] / np.linalg.norm(x[:, 0])

    def deflated(v: np.ndarray) -> np.ndarray:
        v = v.ravel()
        w = M @ (v - x * (x.conj() @ v))
        return w - x * (x.conj() @ w)

    try:
        second = eigsh(LinearOperator((n, n), matvec=deflated, dtype=complex), k=1, which="LA", v0=second_start,
                       tol=0)[0]
    except ArpackError as e:
        raise PortError(f"Lanczos found no second eigenvalue of the sheaf: {str(e)[:200]}") from None
    return _unit_rotations(g, np.array([second[0], top[0]]), x)


def _in_range(s: np.ndarray, stage: str) -> np.ndarray:
    """Scales, refused unless each is finite and above 0. Ratios that are each fine compound along the graph, and
    unchecked a chain of them overflowed with a warning or underflowed to a scale of exactly 0 without a word."""
    if not np.all(np.isfinite(s) & (s > 0)):
        raise PortError(f"{stage}'s scales leave floating point range: a product of the |u| it compounds is 0 or "
                        "infinite")
    return s


def scales_tree(g: Graph) -> np.ndarray:
    _ratios(g.tree, "tree edge")
    s = np.ones(len(g.agents))
    with np.errstate(all="ignore"):  # a product out of range is refused below, not warned about
        for parent, child, u, _ in g.tree:
            s[child] = s[parent] * abs(u)
    return _in_range(s, "scales_tree")


def _anchored_solve(n: int, anchor: int, rows: list, cols: list, vals: list, rhs: np.ndarray) -> np.ndarray:
    """Solve the normal equations L x = rhs with x[anchor] = 0, L sparse and given by (rows, cols, vals)."""
    x = np.zeros(n, dtype=rhs.dtype)
    L = sp.coo_matrix((vals, (rows, cols)), shape=(n, n)).tocsr().astype(rhs.dtype)
    keep = [i for i in range(n) if i != anchor]
    x[keep] = np.atleast_1d(spsolve(L[keep][:, keep].tocsc(), rhs[keep]))
    return x


def _laplacian_entries(edges):
    rows, cols, vals = [], [], []
    for a, b in edges:
        rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [1.0, 1.0, -1.0, -1.0]
    return rows, cols, vals


def scales_log(g: Graph, solve: Any = _anchored_solve) -> np.ndarray:
    """The log scales' least squares over the pairs. `solve` is the linear solve: the direct one by default, or
    swarm/maps/solve.py's CG."""
    _ratios(g.pairs, "pair")
    n = len(g.agents)
    rhs = np.zeros(n)
    for a, b, u, _ in g.pairs:
        rhs[b] += np.log(abs(u)); rhs[a] -= np.log(abs(u))
    rows, cols, vals = _laplacian_entries((a, b) for a, b, *_ in g.pairs)
    _joined(g, g.pairs, "pairs")
    with np.errstate(all="ignore"):  # a scale out of range is refused just below, not warned about
        s = np.exp(solve(n, g.anchor, rows, cols, vals, rhs))
    return _in_range(s, "scales_log")


def _spread(m: Mapping[int, complex], stations: Sequence[int]) -> float:
    """The stations' spread in one agent's own frame: the sum of |p - mean p|^2, as the weights runs computed it."""
    p = np.array([complex(m[s]) for s in stations])  # complex128: a huge int overflows to inf, refused, not raised
    return float(np.sum(np.abs(p - p.mean()) ** 2))


def _weigh(name: str, sides: tuple[tuple[Any, Mapping], tuple[Any, Mapping]], stations: Sequence[Any]) -> float:
    """One pair's w = 1 / (1/S_i + 1/S_j), `sides` its two (agent, map) in order and `stations` the ones they share,
    refused by `name` as pair_weights says. pair_weights' arithmetic, and the capped graph's (swarm/maps/partners.py),
    so both weigh a pair alike."""
    if len(stations) < 2:
        raise PortError(f"{name} shares fewer than 2 stations, so they fix no frame between them")
    spreads = []
    for agent, held in sides:  # each side's stations checked, then its spread: side a's refusals before side b's
        for station in stations:
            if station not in held:
                raise PortError(f"{name}: agent {show(agent)}'s map does not hold station {show(station)}, which "
                                "g.shared lists for it")
            if not _finite_number(held[station]):  # as the registered stages refuse it (_shared_fault)
                raise PortError(f"{name}: station {show(station)} in agent {show(agent)}'s map is at "
                                f"{show(held[station])}, not a finite position")
        spreads.append(_side_spread(name, agent, held, stations))
    return _w(name, spreads)


def _weigh_checked(name: str, sides: tuple[tuple[Any, Mapping], tuple[Any, Mapping]], stations: Sequence[Any]) -> float:
    """_weigh's arithmetic and its refusals, without its checks of the stations: for a caller that has made them
    already, as graph_capped has (_checked_maps holds every position a finite number, and its stations come from both
    maps, 2 or more). The same spreads and w, bit for bit, refused in the same order (spec
    2026-12-03-maps-graph-weighing, arm A)."""
    return _w(name, [_side_spread(name, agent, held, stations) for agent, held in sides])


def _side_spread(name: str, agent: Any, held: Mapping, stations: Sequence[Any]) -> float:
    """One side's spread, refused when it isn't finite or is 0."""
    with np.errstate(all="ignore"):  # a spread that isn't finite is refused just below, not warned about
        spread = _spread(held, stations)
    if not np.isfinite(spread):
        raise PortError(f"{name}: its shared stations' spread in agent {show(agent)}'s frame is "
                        f"{show(spread)}, not finite")
    if spread == 0:
        raise PortError(f"{name}: its shared stations have no spread in agent {show(agent)}'s frame, so the "
                        "pair fixes nothing there")
    return spread


def _w(name: str, spreads: Sequence[float]) -> float:
    """w = 1 / (1/S_a + 1/S_b) from two spreads, each positive and finite; refused if it leaves floating point range."""
    # Python floats, as the weights runs computed it. With each spread positive and finite, w can't be infinite; but
    # 1 / 5e-311 is inf (not an error), and then w is 0, a weight that would drop the pair without a word.
    w = 1 / (1 / spreads[0] + 1 / spreads[1])
    if not w > 0:
        raise PortError(f"{name}: its spreads, {spreads[0]:.3g} and {spreads[1]:.3g}, are so small that w leaves "
                        "floating point range")
    return w


def pair_weights(g: Graph) -> np.ndarray:
    """Each pair's weight, in g.pairs' order: w = 1 / (1/S_i + 1/S_j), S_k the spread of the pair's shared stations in
    agent k's own frame. It is the inverse of the variance of the pair's rotation angle and log |u| when every frame
    has noise of one size (spec 2026-12-03-maps-weighted-fit; results 2026-12-02-maps-weights-dev and -confirm). A pair
    that can't be weighed is refused, by name: no entry in g.shared, fewer than 2 shared stations, a station a map
    doesn't hold, a position that isn't a finite number, a spread that is 0 or not finite, or spreads so small that w
    leaves floating point range."""
    shared = {(a, b): stations for a, b, stations in g.shared}
    w = np.empty(len(g.pairs))
    for k, (a, b, *_) in enumerate(g.pairs):
        name = f"the pair ({show(a)}, {show(b)})"
        if (a, b) not in shared:
            raise PortError(f"{name} has no entry in g.shared, so its shared stations are unknown")
        w[k] = _weigh(name, ((a, g.maps[a]), (b, g.maps[b])), shared[a, b])
    return w


def _weighted_sheaf(g: Graph, w: np.ndarray) -> np.ndarray:
    """rotations_sheaf with each pair's entry times its weight w[k], k its place in g.pairs, then the registered rule
    (_unit_rotations: the repeat and vanish refusals hold). With every w 1.0 it is rotations_sheaf bit for bit."""
    _ratios(g.pairs, "pair")
    n = len(g.agents)
    M = np.zeros((n, n), dtype=complex)
    for k, (a, b, u, _) in enumerate(g.pairs):
        M[a, b] = w[k] * np.exp(-1j * np.angle(u)); M[b, a] = np.conj(M[a, b])
    _joined(g, g.pairs, "pairs")
    lam, vectors = np.linalg.eigh(M)
    return _unit_rotations(g, lam, vectors[:, -1])


def _weighted_log(g: Graph, w: np.ndarray) -> np.ndarray:
    """scales_log's least squares with each pair's row weighted by w[k], k its place in g.pairs: a weighted Laplacian
    and right-hand side. With every w 1.0 it is scales_log bit for bit."""
    _ratios(g.pairs, "pair")
    n = len(g.agents)
    rhs = np.zeros(n)
    rows, cols, vals = [], [], []
    for k, (a, b, u, _) in enumerate(g.pairs):
        c = w[k]
        rhs[b] += c * np.log(abs(u)); rhs[a] -= c * np.log(abs(u))
        rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [c, c, -c, -c]
    _joined(g, g.pairs, "pairs")
    with np.errstate(all="ignore"):  # a scale out of range is refused just below, not warned about
        s = np.exp(_anchored_solve(n, g.anchor, rows, cols, vals, rhs))
    return _in_range(s, "scales_log_w")


def _unit_weights(g: Graph) -> np.ndarray:
    """pair_weights(g) divided by the largest, so the top weight is 1. A fit depends on its weights only up to one
    factor (an eigenvector of cM is one of M; a weighted least squares is the same with every weight times c), but
    the stages' floors and sums are absolute: unscaled, w carries the world's units squared, so a world scaled small
    was refused as a repeated eigenvalue and one near the top of float range overflowed (Rio Grande's review of
    b6b25de5). With the top weight 1 the sheaf's largest eigenvalue is at least 1, and every weight is at most 1. A
    weight that falls below float's normal range next to the largest is refused by pair, not rounded to 0 and lost."""
    w = pair_weights(g)
    if len(w) == 0:
        return w
    top = w.max()
    unit = w / top
    for k in np.flatnonzero(~(unit >= TINY)):
        a, b = g.pairs[k][:2]
        raise PortError(f"the pair ({show(a)}, {show(b)})'s weight, {w[k]:.3g}, is lost next to the largest, "
                        f"{top:.3g}: the weights span more than floating point range")
    return unit


def rotations_sheaf_w(g: Graph) -> np.ndarray:
    """The weighted sync fit's rotations (spec 2026-12-03-maps-weighted-fit.md): the sheaf with each pair weighted
    by pair_weights, the inverse of its rotation's variance when every frame has noise of one size, scaled so the
    largest is 1 (_unit_weights)."""
    return _weighted_sheaf(g, _unit_weights(g))


def scales_log_w(g: Graph) -> np.ndarray:
    """The weighted sync fit's scales: the log scales' least squares with each pair weighted by pair_weights, scaled
    so the largest is 1 (_unit_weights)."""
    return _weighted_log(g, _unit_weights(g))


def _frames(g: Graph, z: Any) -> np.ndarray:
    z = np.asarray(z)
    if z.shape != (len(g.agents),) or not np.issubdtype(z.dtype, np.number):
        raise PortError(f"frames must be one number per placed agent ({len(g.agents)})")
    z = z.astype(complex)
    if not np.all(np.isfinite(z)) or np.any(z == 0):
        raise PortError("every frame must be finite and not 0")
    return z


# How far frames may be from the tree's own (|z_child - z_parent u| / |z_parent u|, on every tree edge) for
# offsets_tree to take them. Measured (port_check.py, dev seeds): tree frames at most 3.7e-16; other frames at least
# 1.4e-2 at noise 1e-4 or more, and within 3.2e-14 at noise 0, where they are the tree's own up to rounding.
TREE_FRAMES_TOLERANCE = 1e-9


def offsets_tree(g: Graph, z: Any) -> np.ndarray:
    """Carried along the tree with each edge's own translation v, which belongs to the edge's own u: right only for
    the tree's own frames (z_child = z_parent u), so other frames are refused (spec 2026-12-02-maps-stage-contracts)."""
    z = _frames(g, z)
    off = 0
    with np.errstate(all="ignore"):  # a NaN, infinite or zero u is refused below, not warned about
        for parent, child, u, _ in g.tree:  # every edge, not a maximum: max() skips a NaN after the first item
            expected = z[parent] * u  # u = 0 fails the bound, since _frames refuses a frame of 0
            if not (np.isfinite(expected) and abs(z[child] - expected) <= TREE_FRAMES_TOLERANCE * abs(expected)):
                off += 1
    if off:
        raise PortError(f"offsets_tree takes only the tree's own frames (z_child = z_parent u on every tree edge); "
                        f"{off} of {len(g.tree)} tree edges are not within {TREE_FRAMES_TOLERANCE:g} of them: use "
                        "offsets_tree_refit or offsets_global")
    return offsets_tree_unchecked(g, z)


def offsets_tree_unchecked(g: Graph, z: Any) -> np.ndarray:
    """offsets_tree's arithmetic without its range check, as the registered grid ran it. Only the registered A4 uses
    it, through fits.REGISTERED_EXCEPTIONS, so that its rows still reproduce."""
    z = _frames(g, z)
    w = np.zeros(len(g.agents), dtype=complex)
    with np.errstate(all="ignore"):  # a product or a sum past float's range is refused below, not warned about
        for parent, child, _, v in g.tree:
            try:  # a translation is taken when z_parent v is a finite number, as a position is (Rio Grande, d67ae6cb)
                step = z[parent] * v
            except (TypeError, ValueError, OverflowError):
                step = None
            if not _finite_number(step):
                raise PortError(f"the tree edge ({show(parent)}, {show(child)}) has v = {show(v)}, and z_parent v is "
                                "not a finite translation")
            w[child] = w[parent] + step
            if not cmath.isfinite(w[child]):
                raise PortError(f"the tree offsets leave floating point range at agent {show(child)}: the translations "
                                "carried along the tree overflow")
    return w


def offsets_tree_refit(g: Graph, z: Any) -> np.ndarray:
    """Along the tree, each child's offset refit to the frames given: the mean, over the stations it shares with its
    parent, of z_parent p_parent + w_parent - z_child p_child. On the tree's own frames (z_child = z_parent u) this is
    offsets_tree, since the edge's least-squares v is mean(p_parent) - u mean(p_child); with other frames,
    offsets_tree's v belongs to the edge's u, not to them. Development only (after the registered grid): no fit uses
    it."""
    z = _frames(g, z)
    w = np.zeros(len(g.agents), dtype=complex)
    for parent, child, _, _ in g.tree:  # breadth-first: a parent's offset is set before its children's
        common = sorted(set(g.maps[parent]) & set(g.maps[child]))
        if not common:
            raise PortError(f"the tree edge ({show(parent)}, {show(child)}) joins agents that share no station, so "
                            "the child's offset can't be refit")
        try:
            with np.errstate(all="ignore"):  # a position that isn't finite is refused just below, not warned about
                w[child] = np.mean([z[parent] * g.maps[parent][s] + w[parent] - z[child] * g.maps[child][s]
                                    for s in common])
        except (TypeError, ValueError, OverflowError):  # a position that isn't a number, or one past float's range
            w[child] = np.nan
        if not np.isfinite(w[child]):
            for k in (parent, child):  # name the cause: a position that isn't a finite number, or else the sum
                for s in common:
                    if not _finite_number(g.maps[k][s]):
                        raise PortError(f"the tree edge ({show(parent)}, {show(child)}): station {show(s)} in agent "
                                        f"{show(k)}'s map is at {show(g.maps[k][s])}, not a finite position")
            raise PortError(f"the tree edge ({show(parent)}, {show(child)}): its shared stations' positions are "
                            "finite, but times their frames they overflow, so no finite offset comes out")
    return w


def offsets_global(g: Graph, z: Any, solve: Any = _anchored_solve) -> np.ndarray:
    """Least squares over every shared station, w_a - w_b = z_b p_b - z_a p_a, by its normal equations: the graph
    Laplacian weighted by shared-station counts, the anchor's row and column removed, solved by `solve`: directly
    (spsolve) by default, or by swarm/maps/solve.py's CG."""
    z = _frames(g, z)
    n = len(g.agents)
    rhs = np.zeros(n, dtype=complex)
    edges = []
    try:
        with np.errstate(all="ignore"):  # a position that isn't finite is refused just below, not warned about
            for a, b, stations in g.shared:
                for s in stations:
                    c = z[b] * g.maps[b][s] - z[a] * g.maps[a][s]
                    rhs[a] += c; rhs[b] -= c
                    edges.append((a, b))
    except (KeyError, TypeError, ValueError, OverflowError):  # a station a map doesn't hold, or a position
        # that isn't a number or is past float's range
        raise PortError(_shared_fault(g)) from None
    if not np.all(np.isfinite(rhs)):
        raise PortError(_shared_fault(g))
    rows, cols, vals = _laplacian_entries(edges)
    _joined(g, g.shared, "shared edges")
    return solve(n, g.anchor, rows, cols, vals, rhs)


def offsets_global_pairs(g: Graph, z: Any, solve: Any = _anchored_solve) -> np.ndarray:
    """offsets_global's normal equations summed per pair, not per shared station: a pair sharing k stations adds k to
    the Laplacian and z_b sum p_b - z_a sum p_a to the right-hand side. The same matrix, built in arrays the size of
    the pairs; the right-hand side sums in another order, so it agrees to rounding, not bit for bit. A second
    implementation of the offsets port (fits.OFFSET_EDGES); nothing registered uses it. `solve` as offsets_global."""
    z = _frames(g, z)
    n, m = len(g.agents), len(g.shared)
    a = np.fromiter((i for i, _, _ in g.shared), dtype=np.intp, count=m)
    b = np.fromiter((j for _, j, _ in g.shared), dtype=np.intp, count=m)
    k = np.fromiter((len(stations) for _, _, stations in g.shared), dtype=float, count=m)
    try:
        with np.errstate(all="ignore"):  # a position that isn't finite is refused just below, not warned about
            c = np.fromiter((z[j] * sum(g.maps[j][s] for s in stations) - z[i] * sum(g.maps[i][s] for s in stations)
                             for i, j, stations in g.shared), dtype=complex, count=m)
    except (KeyError, TypeError, ValueError, OverflowError):  # a station a map doesn't hold, or a position
        # that isn't a number or is past float's range
        raise PortError(_shared_fault(g)) from None
    rhs = np.zeros(n, dtype=complex)
    with np.errstate(all="ignore"):  # a term or a sum that isn't finite is refused just below, not warned about
        np.add.at(rhs, a, c)
        np.add.at(rhs, b, -c)
    if not np.all(np.isfinite(rhs)):  # a term that isn't finite reaches rhs too, so one check holds both
        raise PortError(_shared_fault(g))
    rows, cols = np.concatenate([a, b, a, b]), np.concatenate([a, b, b, a])
    _joined(g, g.shared, "shared edges")
    return solve(n, g.anchor, rows, cols, np.concatenate([k, k, -k, -k]), rhs)


def offsets_global_dense(g: Graph, z: Any) -> np.ndarray:
    """The development scripts' dense solve of the same system, one row per shared station. Check-only."""
    z = _frames(g, z)
    n = len(g.agents)
    rows, rhs = [], []
    for a, b, stations in g.shared:
        for s in stations:
            r = np.zeros(n, dtype=complex); r[a], r[b] = 1, -1
            rows.append(r); rhs.append(z[b] * g.maps[b][s] - z[a] * g.maps[a][s])
    r = np.zeros(n, dtype=complex); r[g.anchor] = 1
    rows.append(r); rhs.append(0)
    return np.linalg.lstsq(np.array(rows), np.array(rhs), rcond=None)[0]
