"""The route module: from a start station to an arrival, over what the walks recorded (spec, step 3 and the route row).

Two implementations behind one out-port, each a record {start, method, route, cost}; route and cost are None
("unsure") when the start is on no path in the graph searched, since every station on a path reaches that path's
arrival by the path's own later steps.

- `shortest`, the plain method (stage `route`, in: walks): Dijkstra by cost over every step of the walks that arrived,
  round trips included.
- `over_cells` (stage `route-cells`, in: routes): the same search over the steps of the cells module's certified
  routes, loop-erased, so a step that lived only inside a round trip is not there. Prediction (a) asks whether later
  agents routed this way arrive in fewer steps; the graph is what differs, never the search.

The spec named A* for the cells side. An estimate of fewest steps to an arrival times the least step cost (consistent,
so the same answers) was built and measured on the bench world at N=1,000 (Mac, in process, every start): it pops 38%
fewer stations, yet per call it costs 3.2 to 3.5 times Dijkstra's search, since the estimate is a backward search of
the whole graph; it gains (0.72x CPU) only when one estimate serves many starts, and the search is under 3% of a call
either way. No gain where the stage runs it, so it was removed (commit history keeps it); the door stays open if a
stage ever routes many starts over one graph.

Both search the same way. A step recorded at two costs counts at the lower. Labels pop in (cost, steps, stations)
order, so equal costs prefer fewer steps, then the least station sequence, and the answer never depends on
the order of the records. Neither reads the world, so a route is only ever made of steps some walk took.
"""
from __future__ import annotations

import heapq
from types import SimpleNamespace
from typing import Any, Iterable

from swarm.ports import PortError, _is_text, show, check_params, check_routes, check_walks

PORTS = {"in": ("walks",), "out": ("route",)}


def _graph(paths: Iterable[tuple[list[str], list[float]]]) -> tuple[dict[str, dict[str, float]], set[str]]:
    """Each station's next stations at their lowest recorded cost; and each path's last station, its arrival."""
    steps: dict[str, dict[str, float]] = {}
    arrivals = set()
    for stations, costs in paths:
        arrivals.add(stations[-1])
        for (here, there), cost in zip(zip(stations, stations[1:]), costs):
            onward = steps.setdefault(here, {})
            onward[there] = min(cost, onward[there]) if there in onward else cost
    return steps, arrivals


def _search(steps: dict[str, dict[str, float]], arrivals: set[str], start: str, method: str) -> dict:
    # A label is (cost, steps, stations). Each extension adds a step, so the first pop of a station is its best label
    # even across zero-cost steps, and the path it pops with is simple.
    frontier: list[tuple[float, int, tuple[str, ...]]] = [(0, 0, (start,))]
    done: set[str] = set()
    while frontier:
        cost, hops, path = heapq.heappop(frontier)
        here = path[-1]
        if here in done:
            continue
        done.add(here)
        if here in arrivals:
            return {"start": start, "method": method, "route": list(path), "cost": cost}
        for there, step_cost in steps.get(here, {}).items():
            heapq.heappush(frontier, (cost + step_cost, hops + 1, path + (there,)))
    return {"start": start, "method": method, "route": None, "cost": None}


def _check_start(start: Any) -> None:
    if not _is_text(start):
        raise PortError(f"start must be text of 1 to 256 characters, got {show(start)}")


def shortest(walks: list[dict], start: Any) -> dict:
    """The plain method: the cheapest route from `start` over the arrived walks' steps, or route None when unsure."""
    check_walks(walks)
    _check_start(start)
    steps, arrivals = _graph((walk["stations"], walk["costs"]) for walk in walks if walk["arrived"] is not None)
    return _search(steps, arrivals, start, "shortest")


def over_cells(routes: list[dict], start: Any) -> dict:
    """The cheapest route from `start` over the certified routes' steps, or route None when unsure."""
    check_routes(routes)
    _check_start(start)
    steps, arrivals = _graph((row["route"], row["costs"]) for row in routes if row["certified"])
    return _search(steps, arrivals, start, "cells")


def stage(inputs: dict, params: Any) -> dict:
    """The route stage: walks in, one route record out; params name the start."""
    check_params(params, ("start",))
    return {"route": [shortest(inputs["walks"], params["start"])]}


def _cells_stage(inputs: dict, params: Any) -> dict:
    check_params(params, ("start",))
    return {"route": [over_cells(inputs["routes"], params["start"])]}


CELLS = SimpleNamespace(PORTS={"in": ("routes",), "out": ("route",)}, stage=_cells_stage)
