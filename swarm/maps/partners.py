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
from typing import Any, Iterator, Mapping, Sequence

import numpy as np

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


WEIGHINGS = ("P", "A", "V")  # spec 2026-12-03-maps-graph-weighing: graph_capped's arms for weighing a candidate


def graph_capped(maps: Any, anchor: Any, k: Any, m: Any, seed: Any, similarity: Any = st.pair_similarity,
                 weighing: Any = "P") -> st.Graph:
    """st.graph's Graph from each agent's k heaviest candidates (`candidates(maps, m, seed)`), without counting every
    pair. A candidate sharing 2 or more stations with the agent is weighed as st.pair_weights weighs a pair, and the
    agent keeps its k largest, ties to the lower index; a pair stays when either agent keeps it (the weights runs'
    exact cap). The agents are placed breadth-first from the anchor over the kept pairs, as st.graph places them, and
    `pairs` and `shared` hold the kept pairs among them. With m and k past everything, it is st.graph's pairs, placement
    and tree."""
    maps = _maps(maps)
    st._checked_maps(maps)  # every position, and the stations' order, by st.graph's rule
    anchor = whole("anchor", anchor, 0, len(maps) - 1)
    k = whole("k", k, 1, MAX_AGENTS)
    if not isinstance(weighing, str) or weighing not in WEIGHINGS:
        raise PortError(f"weighing must be one of {', '.join(WEIGHINGS)}, not {show(weighing)}")
    kept: set[tuple[int, int]] = set()
    for a, drawn in candidates(maps, m, seed):
        weighed = sorted((-w, b) for w, b in _weighed(maps, a, drawn, weighing))
        kept.update((min(a, b), max(a, b)) for _, b in weighed[:k])
    near = defaultdict(list)
    for a, b in kept:
        near[a].append(b); near[b].append(a)
    agents, index, tree = st._place(maps, anchor, near, similarity)
    pairs, shared = [], []
    for a, b in sorted(kept):
        if a in index:  # then b is placed too: the pair joins them
            pairs.append((index[a], index[b], *similarity(maps[a], maps[b])))
            shared.append((index[a], index[b], _shared(maps, a, b)))
    return st.Graph(tuple(maps[a] for a in agents), agents, index[anchor], tuple(pairs), tree, tuple(shared))


def _weighed(maps: Sequence[Mapping], a: int, drawn: Sequence[int], weighing: str) -> list[tuple[float, int]]:
    """(w, b) for each candidate b in `drawn` sharing 2 or more stations with agent a, in drawn's order, weighed by
    the arm `weighing` names (spec 2026-12-03-maps-graph-weighing): "P" by st._weigh, as graph_capped always has; "A"
    by its arithmetic alone (st._weigh_checked), the same w bit for bit; "V" by _weighed_at_once. graph_capped has
    run st._checked_maps, which A and V rely on. A pair either arm can't weigh is refused by name as P refuses it.
    In the spec's confirm at 100,000 on the Pi (medians of three runs) A took 0.8756 of P's time and V 0.4846 of
    A's. graph_capped's default stays P, so registered runs that replace st._weigh still reach it (decision 9,
    amended); A's place is V's fallback, and scale.graph passes V."""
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
# position equal; V's mean adds in another order than P's (numpy's mean adds in blocks of 8, reduceat left to right),
# so V's spread of equal positions can be a rounding's worth over 0, at most about (n eps)^2 of their sum of |p|^2:
# under 1e-27 up to 300 stations, so 1e-24 catches it. Over 1e-24 the mean's rounding enters a spread at second order
# only (the deviations sum to 0), which bounds V's difference from P only loosely; measured, it was a few parts in 1e8
# at worst (Rio Grande, 261e9f83: 300 pairs at each of 2 to 300 stations near the band, worst relative V - P
# 3.11e-08). Inside [1e-300, 1e300] neither spread is 0, infinite, or so small that w leaves range (1/S overflows
# below 5.6e-309). Any other spread sends the agent to A, which is P's arithmetic: a wider band costs time, never an
# answer.
SPREAD_LOW, SPREAD_HIGH, SPREAD_SHARE = 1e-300, 1e300, 1e-24


def _shared(maps: Sequence[Mapping], a: int, b: int) -> tuple:
    """The stations agents a and b share, sorted, as st.graph lists a pair's shared stations (graph_capped has checked
    that the maps' stations can be put in order)."""
    return tuple(sorted(set(maps[a]) & set(maps[b])))
