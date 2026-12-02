"""The count module: four plain counters per step, from walks and the exposure record only (spec, step 5).

The unit is a step, one station to the next, on the loop-erased route of a walk that arrived. For each such step:
- `walks`: how many arrived walks take it;
- `routes`: how many distinct loop-erased routes among those walks;
- `witnesses`: independent witnesses by the rule fixed in the spec. Every walk whose loop-erased route takes the step
  is a node, arrived or not; each node is joined to every walk it was shown that took the step too; a component counts
  when it holds an arrived walk. So two walks that copied one source are one witness even if the source never arrived.
- `forced`: per component that counts, its arrived walks that were shown no walk taking the step, or 1 if it has none;
  summed. Such a walk can't have copied the step, so it found it: every explanation in which walks copy only steps
  they were shown has at least this many finders. The witness rule can merge two of them (both shown nobody, a third
  shown both), so `forced` is never below `witnesses`, nor above `walks` (glue design, 2026-12-02).

`forced` is the module's answer for a step's independent finders: in a registered grid it was closer to the planted
truth than the witness rule in all 12 copying cells, and in the 4 no-copying cells by construction (results
2026-12-02-swarm-forced; spec amendment of 2026-12-02). The others stay as baselines the score module scores.

"Took the step" means the step is on that walk's loop-erased route, here and in `forced`. The rule errs in three named
ways: a chance match after exposure counts as a copy; copying the record doesn't show is missed; and a step a shown
walk took only inside a loop it later closed is off that walk's route, so a walk that copied it and kept it counts as
having found it (Rio Grande's follow-up 3). The third needs a loop with a way out, so not round trips alone: measured
on the forced grid's settings at copy rate 0.5, 0 of 32,494 kept copied steps with no back steps, 8 of 33,550 at back
steps 0.1, 28 of 36,682 at 0.3 (results 2026-12-02-witness-closed-loops). A count of 1 is one finder or many copiers,
which is why `walks` travels with it. The planted labels are never read here.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from swarm.ports import check_exposure, check_params, check_walks, loop_erase

PORTS = {"in": ("walks", "exposure"), "out": ("steps",)}


def _find(parent: dict[int, int], node: int) -> int:
    while parent[node] != node:
        parent[node] = parent[parent[node]]
        node = parent[node]
    return node


def count_steps(walks: list[dict], exposure: list[dict]) -> list[dict]:
    """One row per step on an arrived walk's loop-erased route: step, walks, routes, witnesses, forced; by step."""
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
        shown_a_taker = set()
        for agent in takers[step]:
            for earlier in exposure[agent]["shown"]:
                if step in steps[earlier]:
                    parent[_find(parent, agent)] = _find(parent, earlier)
                    shown_a_taker.add(agent)
        components = {_find(parent, agent) for agent in arrived}
        forced = defaultdict(int)
        for agent in arrived:
            if agent not in shown_a_taker:
                forced[_find(parent, agent)] += 1
        rows.append({"step": list(step), "walks": len(arrived),
                     "routes": len({tuple(routes[agent]) for agent in arrived}), "witnesses": len(components),
                     "forced": sum(max(1, forced[root]) for root in components)})
    return rows


def stage(inputs: dict, params: Any) -> dict:
    """The count stage: walks and exposure in, one row per step out; it takes no params."""
    check_params(params, ())
    return {"steps": count_steps(inputs["walks"], inputs["exposure"])}
