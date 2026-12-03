"""Partners without counting every pair (spec docs/superpowers/specs/2026-12-03-maps-pairs-per-agent.md).

`st.graph` finds an agent's partners by counting every pair of agents that share a station (`shared_counts`), and the
pairs grow as the square of the agents: at 100k agents, about 610 times the 4050-agent graph (the scale run, 8f02dc2f).
Here an agent's partners come from the holder lists instead:

- `holders`: each station's agents, from one pass over the maps.
- `candidates`: for each agent, m of each held station's other holders, drawn without replacement by a generator
  seeded from (seed, agent), one agent at a time. A partner sharing s of the agent's stations can be drawn at each of
  them, so the draw leans toward the partners that overlap most.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from typing import Any, Iterator, Mapping, Sequence

import numpy as np

from swarm.maps.world import MAX_AGENTS, MAX_SEED
from swarm.ports import PortError, whole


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
