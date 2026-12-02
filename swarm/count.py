"""The count module: three plain counters per step, from walks and the exposure record only (spec, step 5).

The unit is a step, one station to the next, on the loop-erased route of a walk that arrived. For each such step:
- `walks`: how many arrived walks take it;
- `routes`: how many distinct loop-erased routes among those walks;
- `witnesses`: independent witnesses by the rule fixed in the spec. Every walk whose loop-erased route takes the step
  is a node, arrived or not; each node is joined to every walk it was shown that took the step too; a component counts
  when it holds an arrived walk. So two walks that copied one source are one witness even if the source never arrived.

The rule errs in two named ways: a chance match after exposure counts as a copy, and copying the record doesn't show
is missed. A count of 1 is one finder or many copiers, which is why `walks` travels with it. The planted labels are
never read here.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from swarm.ports import check_exposure, check_params, check_walks

PORTS = {"in": ("walks", "exposure"), "out": ("steps",)}


def loop_erase(stations: list[str]) -> list[str]:
    """Chronological loop erasure: when a station comes again, drop the loop since it was last on the route."""
    route: list[str] = []
    at: dict[str, int] = {}
    for station in stations:
        if station in at:
            cut = at[station]
            for gone in route[cut + 1:]:
                del at[gone]
            del route[cut + 1:]
        else:
            at[station] = len(route)
            route.append(station)
    return route


def _find(parent: dict[int, int], node: int) -> int:
    while parent[node] != node:
        parent[node] = parent[parent[node]]
        node = parent[node]
    return node


def count_steps(walks: list[dict], exposure: list[dict]) -> list[dict]:
    """One row per step on an arrived walk's loop-erased route: step, walks, routes, witnesses; sorted by step."""
    check_walks(walks)
    check_exposure(exposure, walks)
    routes = [loop_erase(walk["stations"]) for walk in walks]
    steps = [set(zip(route, route[1:])) for route in routes]
    takers: dict[tuple[str, str], list[int]] = defaultdict(list)
    for agent, agent_steps in enumerate(steps):
        for step in agent_steps:
            takers[step].append(agent)

    rows = []
    for step in sorted(takers):
        arrived = [agent for agent in takers[step] if walks[agent]["arrived"] is not None]
        if not arrived:
            continue
        parent = {agent: agent for agent in takers[step]}
        for agent in takers[step]:
            for earlier in exposure[agent]["shown"]:
                if step in steps[earlier]:
                    parent[_find(parent, agent)] = _find(parent, earlier)
        witnesses = len({_find(parent, agent) for agent in arrived})
        rows.append({"step": list(step), "walks": len(arrived),
                     "routes": len({tuple(routes[agent]) for agent in arrived}), "witnesses": witnesses})
    return rows


def stage(inputs: dict, params: Any) -> dict:
    """The count stage: walks and exposure in, one row per step out; it takes no params."""
    check_params(params, ())
    return {"steps": count_steps(inputs["walks"], inputs["exposure"])}
