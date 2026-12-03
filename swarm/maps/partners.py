"""Partners without counting every pair (spec docs/superpowers/specs/2026-12-03-maps-pairs-per-agent.md).

`st.graph` finds an agent's partners by counting every pair of agents that share a station (`shared_counts`), and the
pairs grow as the square of the agents: at 100k agents, about 610 times the 4050-agent graph (the scale run, 8f02dc2f).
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
    m = whole("m", m, 1, MAX_AGENTS)
    seed = whole("seed", seed, 0, MAX_SEED)
    return _draw(maps, holders(maps), m, seed)


def _draw(maps: Sequence[Mapping], held_by: dict, m: int, seed: int) -> Iterator[tuple[int, tuple[int, ...]]]:
    for a, held in enumerate(maps):
        rng = np.random.default_rng((seed, a))
        drawn: set[int] = set()
        for s in held:
            others = held_by[s]  # a among them, in increasing order
            n = len(others) - 1
            k = min(m, n)  # 0 for a station only a holds: nothing drawn, and the stream unmoved
            me = bisect_left(others, a)
            drawn.update(others[t + (t >= me)] for t in rng.choice(n, k, replace=False).tolist())  # t skips a
        yield a, tuple(sorted(drawn))


def graph_capped(maps: Any, anchor: Any, k: Any, m: Any, seed: Any, similarity: Any = st.pair_similarity) -> st.Graph:
    """st.graph's Graph from each agent's k heaviest candidates (`candidates(maps, m, seed)`), without counting every
    pair. A candidate sharing 2 or more stations with the agent is weighed as st.pair_weights weighs a pair, and the
    agent keeps its k largest, ties to the lower index; a pair stays when either agent keeps it (the weights runs'
    exact cap). The agents are placed breadth-first from the anchor over the kept pairs, as st.graph places them, and
    `pairs` and `shared` hold the kept pairs among them. With m and k past everything, it is st.graph's pairs, placement
    and tree."""
    maps = _maps(maps)
    anchor = whole("anchor", anchor, 0, len(maps) - 1)
    k = whole("k", k, 1, MAX_AGENTS)
    kept: set[tuple[int, int]] = set()
    for a, drawn in candidates(maps, m, seed):
        weighed = []
        for b in drawn:
            stations = _shared(maps, a, b)
            if len(stations) >= 2:  # either order of the sides gives the same w: floating point addition commutes
                name = f"the pair ({show(min(a, b))}, {show(max(a, b))})"
                w = st._weigh(name, ((a, maps[a]), (b, maps[b])), stations)
                weighed.append((-w, b))
        kept.update((min(a, b), max(a, b)) for _, b in sorted(weighed)[:k])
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


def _shared(maps: Sequence[Mapping], a: int, b: int) -> tuple:
    """The stations agents a and b share, sorted, as st.graph lists a pair's shared stations; refused when they are of
    kinds that don't compare, which have no order to keep."""
    common = set(maps[a]) & set(maps[b])
    try:
        return tuple(sorted(common))
    except TypeError:
        kinds = " and ".join(sorted({type(s).__name__ for s in common}))
        raise PortError(f"agents {show(a)} and {show(b)} share stations that can't be put in order "
                        f"({kinds}), so the pair's shared stations have no fixed order") from None
