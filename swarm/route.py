"""The route module: from a start station to an arrival, over what the walks recorded (spec, step 3 and the route row).

The plain method, `shortest`: shortest paths by cost over every step of the walks that arrived, round trips included,
to whichever arrival is cheapest. A step recorded at two costs counts at the lower. Equal costs prefer fewer steps,
then the least station sequence, so the answer depends on the records and never on their order. The out-port holds
one record, {start, method, route, cost}; route and cost are None ("unsure") when the start is on no arrived walk,
since every station on an arrived walk reaches that walk's arrival by its own later steps.

Prediction (a) sets A* over cells against this method behind the same out-port; this module routes over records only
and never reads the world, so a route is only ever made of steps some walk took.
"""
from __future__ import annotations

import heapq
from typing import Any

from swarm.ports import PortError, _is_text, check_params, check_walks

PORTS = {"in": ("walks",), "out": ("route",)}


def _graph(walks: list[dict]) -> tuple[dict[str, dict[str, float]], set[str]]:
    """Each station's next stations at their lowest recorded cost, over arrived walks; and the arrivals."""
    steps: dict[str, dict[str, float]] = {}
    arrivals = set()
    for walk in walks:
        if walk["arrived"] is None:
            continue
        arrivals.add(walk["arrived"])
        stations = walk["stations"]
        for (here, there), cost in zip(zip(stations, stations[1:]), walk["costs"]):
            onward = steps.setdefault(here, {})
            onward[there] = min(cost, onward[there]) if there in onward else cost
    return steps, arrivals


def shortest(walks: list[dict], start: Any) -> dict:
    """The cheapest route from `start` to an arrival over the arrived walks' steps, or route None when unsure."""
    check_walks(walks)
    if not _is_text(start):
        raise PortError(f"start must be text of 1 to 256 characters, got {start!r}")
    steps, arrivals = _graph(walks)
    # Labels pop in (cost, steps, stations) order; each extension adds a step, so the first pop of a station is its
    # best label even across zero-cost steps, and the path it pops with is simple.
    frontier: list[tuple[float, int, tuple[str, ...]]] = [(0, 0, (start,))]
    done: set[str] = set()
    while frontier:
        cost, hops, path = heapq.heappop(frontier)
        here = path[-1]
        if here in done:
            continue
        done.add(here)
        if here in arrivals:
            return {"start": start, "method": "shortest", "route": list(path), "cost": cost}
        for there, step_cost in steps.get(here, {}).items():
            heapq.heappush(frontier, (cost + step_cost, hops + 1, path + (there,)))
    return {"start": start, "method": "shortest", "route": None, "cost": None}


def stage(inputs: dict, params: Any) -> dict:
    """The route stage: walks in, one route record out; params name the start."""
    check_params(params, ("start",))
    return {"route": [shortest(inputs["walks"], params["start"])]}
