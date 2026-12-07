"""Partners without counting every pair (spec docs/superpowers/specs/2026-12-03-maps-pairs-per-agent.md).

`st.graph` finds an agent's partners by counting every pair of agents that share a station (`shared_counts`), and the
pairs grow as the square of the agents: at 100k agents, about 610 times the 4050-agent graph (the scale run, ce4bb688).
Here an agent's partners come from the holder lists instead:

- `holders`: each station's agents, from one pass over the maps.
- `candidates`: for each agent, m of each held station's other holders, drawn without replacement by a generator
  seeded from (seed, agent), one agent at a time. A partner sharing s of the agent's stations can be drawn at each of
  them, so the draw leans toward the partners that overlap most.
- `graph_capped`: each agent keeps the k of its candidates sharing 2 or more stations with the largest w
  (st.pair_weights' formula), a pair stays when either agent keeps it, and the agents are placed from the anchor over
  the pairs kept.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from itertools import chain
from operator import itemgetter
from typing import Any, Iterator, Mapping, Sequence

import numpy as np

from swarm.maps import layout
from swarm.maps import native
from swarm.maps import stages as st
from swarm.maps.world import MAX_AGENTS, MAX_SEED
from swarm.ports import PortError, show, whole


def _maps(maps: Any) -> Sequence[Mapping]:
    if not isinstance(maps, Sequence) or not maps or not all(isinstance(m, Mapping) for m in maps):
        raise PortError("maps must be a non-empty list of maps")  # as st.graph says it
    return maps


def holders(maps: Any) -> dict[Any, tuple[int, ...]]:
    """Each station's agents, in increasing order, from one pass over the maps."""
    held_by = defaultdict(list)
    for a, held in enumerate(_maps(maps)):
        for s in held:
            held_by[s].append(a)
    return {s: tuple(agents) for s, agents in held_by.items()}


def candidates(maps: Any, m: Any, seed: Any) -> Iterator[tuple[int, tuple[int, ...]]]:
    """(agent, its candidates) for each agent in order, one at a time, so only one agent's draw is held (the spec's
    decision 5). An agent's candidates are sorted and distinct: at each station it holds, min(m, the station's other
    holders) of them, drawn without replacement by default_rng((seed, agent)). The holder lists are built here, so they
    always match the maps."""
    maps = _maps(maps)
    st._stations_in_order(maps)  # the draw walks each map's stations in sorted order
    m = whole("m", m, 1, MAX_AGENTS)
    seed = whole("seed", seed, 0, MAX_SEED)
    return _draw(maps, holders(maps), m, seed)


def _draw(maps: Sequence[Mapping], held_by: dict, m: int, seed: int) -> Iterator[tuple[int, tuple[int, ...]]]:
    for a, held in enumerate(maps):
        rng = np.random.default_rng((seed, a))
        drawn: set[int] = set()
        for s in sorted(held):  # so equal maps draw alike, whatever their key order
            others = held_by[s]  # a among them, in increasing order
            n = len(others) - 1
            k = min(m, n)  # 0 for a station only a holds: nothing drawn, and the stream unmoved
            me = bisect_left(others, a)
            drawn.update(others[t + (t >= me)] for t in rng.choice(n, k, replace=False).tolist())  # t skips a
        yield a, tuple(sorted(drawn))


WEIGHINGS = ("P", "A", "V", "N", "R")  # specs 2026-12-03-maps-graph-weighing, 2026-12-06-maps-layout: weighing arms
FITTINGS = ("each", "at_once", "layout")  # graph_capped's arms for fitting the kept pairs: specs
# 2026-12-03-maps-pair-fit (each, at_once) and 2026-12-07-maps-assemble (layout)
CHUNK = 65_536  # kept pairs fitted at once together (decision 5): about 1M station entries at 14.87 a pair


def graph_capped(maps: Any, anchor: Any, k: Any, m: Any, seed: Any, similarity: Any = st.pair_similarity,
                 weighing: Any = "P", fitting: Any = "each") -> st.Graph:
    """st.graph's Graph from each agent's k heaviest candidates (`candidates(maps, m, seed)`), without counting every
    pair. A candidate sharing 2 or more stations with the agent is weighed as st.pair_weights weighs a pair, and the
    agent keeps its k largest, ties to the lower index; a pair stays when either agent keeps it (the weights runs'
    exact cap). The agents are placed breadth-first from the anchor over the kept pairs, as st.graph places them, and
    `pairs` and `shared` hold the kept pairs among them. With m and k past everything, it is st.graph's pairs, placement
    and tree. `fitting` "each" fits each kept pair by `similarity`; "at_once" fits them by _fitted_at_once, the closed
    form's formula, so it needs `similarity` to be st.pair_similarity_closed, which still fits the tree; "layout" is
    the same arithmetic on positions found in the maps' layout (layout.fitted), and builds "at_once"'s Graph."""
    maps = _maps(maps)
    st._checked_maps(maps)  # every position, and the stations' order, by st.graph's rule
    anchor = whole("anchor", anchor, 0, len(maps) - 1)
    k = whole("k", k, 1, MAX_AGENTS)
    if not isinstance(weighing, str) or weighing not in WEIGHINGS:
        raise PortError(f"weighing must be one of {', '.join(WEIGHINGS)}, not {show(weighing)}")
    if not isinstance(fitting, str) or fitting not in FITTINGS:
        raise PortError(f"fitting must be one of {', '.join(FITTINGS)}, not {show(fitting)}")
    if fitting != "each" and similarity is not st.pair_similarity_closed:
        raise PortError(f"fitting {fitting} fits by st.pair_similarity_closed's formula, so similarity must be "
                        "st.pair_similarity_closed")
    kept: set[tuple[int, int]] = set()
    laid = layout.build(maps) if weighing in ("N", "R") else None  # once a call
    if weighing == "R":
        layout.checked(laid)  # once a call: R's calls pass it to the library
    for a, drawn in candidates(maps, m, seed):
        weighed = sorted((-w, b) for w, b in _weighed(maps, a, drawn, weighing, laid))
        kept.update((min(a, b), max(a, b)) for _, b in weighed[:k])
    near = defaultdict(list)
    for a, b in kept:
        near[a].append(b); near[b].append(a)
    agents, index, tree = st._place(maps, anchor, near, similarity)
    pairs, shared = [], []
    if fitting == "each":
        for a, b in sorted(kept):
            if a in index:  # then b is placed too: the pair joins them
                pairs.append((index[a], index[b], *similarity(maps[a], maps[b])))
                shared.append((index[a], index[b], _shared(maps, a, b)))
    else:
        placed = [(a, b) for a, b in sorted(kept) if a in index]
        if fitting == "at_once":
            stations = [_shared(maps, a, b) for a, b in placed]
            fitted, _ = _fitted_at_once(maps, placed, stations, CHUNK)
        else:  # from the weighing's layout when it built one, as N and R do; otherwise one built for the fit
            fitted, stations, _ = layout.fitted(laid if laid is not None else layout.build(maps), maps, placed, CHUNK)
        pairs = [(index[a], index[b], u, v) for (a, b), (u, v) in zip(placed, fitted)]
        shared = [(index[a], index[b], held) for (a, b), held in zip(placed, stations)]
    return st.Graph(tuple(maps[a] for a in agents), agents, index[anchor], tuple(pairs), tree, tuple(shared))


def _weighed(maps: Sequence[Mapping], a: int, drawn: Sequence[int], weighing: str,
             laid: layout.Layout | None = None) -> list[tuple[float, int]]:
    """(w, b) for each candidate b in `drawn` sharing 2 or more stations with agent a, in drawn's order, weighed by
    the arm `weighing` names (spec 2026-12-03-maps-graph-weighing): "P" by st._weigh, as graph_capped always has; "A"
    by its arithmetic alone (st._weigh_checked), the same w bit for bit; "V" by _weighed_at_once. graph_capped has
    run st._checked_maps, which A and V rely on. A pair either arm can't weigh is refused by name as P refuses it.
    In the spec's confirm at 100,000 on the Pi (medians of three runs) A took 0.8756 of P's time and V 0.4846 of
    A's. graph_capped's default stays P, so registered runs that replace st._weigh still reach it (decision 9,
    amended); A's place is V's fallback, and scale.graph passes V. "N" weighs from `laid`, the maps' layout
    (built here if not given), as V would, and "R" from `laid` checked, in Rust (spec 2026-12-06-maps-layout), each
    with A as its fallback too."""
    if weighing in ("N", "R"):
        if weighing == "N":
            at_once = layout.weigh(laid if laid is not None else layout.build(maps), a, drawn)
        else:
            at_once = native._weigh(laid if laid is not None else layout.checked(layout.build(maps)), a, drawn)
        if at_once is not None:
            return at_once
        weighing = "A"  # as V: an agent N or R hands back is weighed again one by one
    weighed = []
    for b in drawn:
        stations = _shared(maps, a, b)
        if len(stations) >= 2:
            weighed.append((b, stations))
    if weighing == "V":
        at_once = _weighed_at_once(maps, a, weighed)
        if at_once is not None:
            return at_once
        weighing = "A"  # a pair V would refuse: weighed again one by one, so the refusal is P's, in P's order
    weigh = st._weigh if weighing == "P" else st._weigh_checked
    # either order of the sides gives the same w: floating point addition commutes
    return [(weigh(f"the pair ({show(min(a, b))}, {show(max(a, b))})", ((a, maps[a]), (b, maps[b])), stations), b)
            for b, stations in weighed]


def _weighed_at_once(maps: Sequence[Mapping], a: int, weighed: Sequence[tuple[int, tuple]]) -> list | None:
    """Arm V: every (b, stations) of agent a's weighed at once in numpy, by st._spread's formula (each position minus
    its own pair's mean, never sum |p|^2 - |sum p|^2 / n, which cancels far from the origin), then w as st._w computes
    it. Its sums may add in another order than _spread's, so w may differ in the last bits. None, and the caller weighs
    that agent again one by one, unless every spread is in [SPREAD_LOW, SPREAD_HIGH] and over SPREAD_SHARE of its own
    sum of |p|^2 (below): there V's spreads, and so its refusals, can't come out other than P's."""
    if not weighed:
        return []
    sizes = np.array([len(stations) for _, stations in weighed])  # each 2 or more: no group of 0 for reduceat
    starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))
    held = maps[a]
    mine = np.array([complex(held[s]) for _, stations in weighed for s in stations])
    theirs = np.array([complex(maps[b][s]) for b, stations in weighed for s in stations])
    spreads = []
    with np.errstate(all="ignore"):  # a spread out of the band below sends the agent back to one by one
        for p in (mine, theirs):
            spread = np.add.reduceat(np.abs(p - np.repeat(np.add.reduceat(p, starts) / sizes, sizes)) ** 2, starts)
            if not ((spread >= SPREAD_LOW) & (spread <= SPREAD_HIGH)
                    & (spread > SPREAD_SHARE * np.add.reduceat(np.abs(p) ** 2, starts))).all():  # NaN fails too
                return None
            spreads.append(spread)
        w = 1 / (1 / spreads[0] + 1 / spreads[1])  # each 1/S at most 1e300: w is finite and over 0, as P's is here
    return [(float(x), b) for x, (b, _) in zip(w, weighed)]


# Where V decides alone (Rio Grande's read of 15fd4e42, 0f3cca89). P refuses a spread of exactly 0, which needs every
# position equal; V's mean adds in another order than P's (numpy's mean adds in blocks of 8, reduceat in an order of its
# own, not left to right: a left fold can differ from it from 3 terms up, numpy 2.4.3), so V's spread of equal positions
# can be a rounding's worth over 0, at most about (n eps)^2 of their sum of |p|^2: under 1e-27 up to 300 stations, so
# 1e-24 catches it. Over 1e-24 the mean's rounding enters a spread at second order only (the deviations sum to 0), which
# bounds V's difference from P only loosely; measured, it was a few parts in 1e8 at worst (Rio Grande, 261e9f83: 300
# pairs at each of 2 to 300 stations near the band, worst relative V - P 3.11e-08). Inside [1e-300, 1e300] neither
# spread is 0, infinite, or so small that w leaves range (1/S overflows below 5.6e-309). Any other spread sends the
# agent to A, which is P's arithmetic: a wider band costs time, never an answer.
SPREAD_LOW, SPREAD_HIGH, SPREAD_SHARE = 1e-300, 1e300, 1e-24

# Where the at-once pair fit decides alone (spec 2026-12-03-maps-pair-fit, decision 4): each spread over FIT_SHARE of
# its side's sum of |p|^2 and |num| over NUM_SHARE of sqrt(sxx snn).
FIT_SHARE, NUM_SHARE = 1e-12, 1e-10


def _fitted_at_once(maps: Sequence[Mapping], pairs: Sequence[tuple[int, int]], stations: Sequence[tuple], chunk: int
                    ) -> tuple[list[tuple[complex, complex]], int]:
    """(u, v) for each pair (a, b) in order, with u * p_b + v ~ p_a over its stations (sorted, as _shared lists
    them), as st.pair_similarity_closed(maps[a], maps[b]) fits it; and how many chunks fell back. The pairs are fitted
    `chunk` at a time by _chunk_at_once, and a chunk it won't decide is fitted by the closed form one pair at a time,
    in order, so a refusal is the closed form's, for the first pair in its order (the spec's decision 4)."""
    fitted, fell_back = [], 0
    for start in range(0, len(pairs), chunk):
        part = pairs[start:start + chunk]
        at_once = _chunk_at_once(maps, part, stations[start:start + chunk])
        if at_once is None:
            fell_back += 1
            at_once = [st.pair_similarity_closed(maps[a], maps[b]) for a, b in part]
        fitted += at_once
    return fitted, fell_back


def _chunk_at_once(maps: Sequence[Mapping], pairs: Sequence[tuple[int, int]], stations: Sequence[tuple]
                   ) -> list[tuple[complex, complex]] | None:
    """B's gather: each pair's near and far positions at its shared stations, read from the dicts in `stations`'
    order, then _sums_at_once on them. None if a pair shares fewer than 2 stations."""
    sizes = np.fromiter(map(len, stations), dtype=np.intp, count=len(stations))
    if sizes.min() < 2:  # one station fixes no frame; itemgetter of one key gives no tuple
        return None
    total = int(sizes.sum())
    near = np.fromiter(chain.from_iterable(itemgetter(*held)(maps[a]) for (a, _), held in zip(pairs, stations)),
                       complex, total)
    far = np.fromiter(chain.from_iterable(itemgetter(*held)(maps[b]) for (_, b), held in zip(pairs, stations)),
                      complex, total)
    return _sums_at_once(near, far, sizes)


def _sums_at_once(near: np.ndarray, far: np.ndarray, sizes: np.ndarray) -> list[tuple[complex, complex]] | None:
    """The closed form's formula for every pair at once in numpy (decision 3), on the pairs' near and far positions
    laid one pair after another, sizes[i] of them for pair i in its shared stations' order: each side's mean, the far
    spread sxx, the near spread snn and num = sum conj(f - mean f)(n - mean n) by np.add.reduceat, each position minus
    its own pair's mean, then u = num / sxx and v = mean n - u mean f. Its sums add in another order than the closed
    form's, so u and v may differ in the last bits. None, and the caller fits the chunk by the closed form, unless
    every pair shares 2 or more stations and passes decision 4's margins (below), where the two can't disagree about a
    refusal. B (_chunk_at_once) and D (layout.fitted) both fit by it (spec 2026-12-07-maps-assemble, decision 1)."""
    if sizes.min() < 2:  # one station fixes no frame
        return None
    starts = np.zeros(len(sizes), dtype=np.intp)
    np.cumsum(sizes[:-1], out=starts[1:])
    with np.errstate(all="ignore"):  # a value out of range fails a margin below, and the chunk goes to the closed form
        fm, nm = np.add.reduceat(far, starts) / sizes, np.add.reduceat(near, starts) / sizes
        df, dn = far - np.repeat(fm, sizes), near - np.repeat(nm, sizes)
        sxx = np.add.reduceat(np.abs(df) ** 2, starts)
        snn = np.add.reduceat(np.abs(dn) ** 2, starts)
        num = np.add.reduceat(df.conjugate() * dn, starts)
        u = num / sxx
        v = nm - u * fm
        size_u, size_v = np.abs(u), np.abs(v)
        decides = ((sxx >= SPREAD_LOW) & (sxx <= SPREAD_HIGH) & (snn >= SPREAD_LOW) & (snn <= SPREAD_HIGH)
                   & (sxx > FIT_SHARE * np.add.reduceat(np.abs(far) ** 2, starts))
                   & (snn > FIT_SHARE * np.add.reduceat(np.abs(near) ** 2, starts))
                   & (np.abs(num) > NUM_SHARE * np.sqrt(sxx) * np.sqrt(snn))  # sqrt(sxx snn), which can't overflow
                   # The four bands on |u| and |v| stay as the spec approved them, though by the algebra in
                   # docs/superpowers/results/2026-12-03-maps-pair-fit-mutants none changes what is refused: the two
                   # upper ones follow from the margins above, |u| >= 1e-300 can't change a refusal, and |v| >= 1e-300
                   # guards nothing C refuses (the reviewer judged it worth keeping). Their mutants survive for that.
                   & (size_u >= SPREAD_LOW) & (size_u <= SPREAD_HIGH)
                   & (size_v >= SPREAD_LOW) & (size_v <= SPREAD_HIGH))  # NaN fails every test
    if not decides.all():
        return None
    return list(zip(u.tolist(), v.tolist()))


def _shared(maps: Sequence[Mapping], a: int, b: int) -> tuple:
    """The stations agents a and b share, sorted, as st.graph lists a pair's shared stations (graph_capped has checked
    that the maps' stations can be put in order)."""
    return tuple(sorted(set(maps[a]) & set(maps[b])))
