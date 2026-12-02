"""The score module: the instruments of predictions (a) and (b). Neither is the measurement; phase 3 pre-registers it.

The route half (stage `score-routes`, prediction (a)): later agents' outcomes by group, routed first, then holdout.
Per group: agents, how many followed a route (routed agents minus followers had no route: "unsure"), how many arrived,
and three means: steps and cost over the arrived agents only, and steps over every agent (a non-arrival counts the
steps it walked). The first two flatter a group that arrives less often; which mean is (a)'s primary is phase 3's.

The count half (stage `score`, prediction (b)): each counter's error per step against the planted truth.

The only module that reads the planted labels. The truth follows the count module's population: a step on the
loop-erased route of a walk that arrived. Each arrived taker's step is followed back through the labels, source by
source, while the step was copied, to the walk that took it on its own (arrived or not, as the count module also
counts a copied source that never arrived once). The truth is how many such finders there are; each counter's error
is its count less the truth. The witness rule's two named errors show up here: a chance match after exposure counts
low, and copying the record doesn't show counts high. `forced` is a floor every explanation meets, so where every
copy shows in the record it never counts more finders than the truth.

A label lists copied steps as a set, without their places in the walk. So a copied step that a walk took more than once
is refused when the truth follows it: which occurrence was copied is not recorded, and the truth would be a guess. In
graph worlds without back steps it never happens (a station is revisited only through its own dead-end round trip,
whose steps loop erasure always removes); with back steps it can, and the refusal says so rather than miscount.
"""
from __future__ import annotations

from collections import defaultdict
from types import SimpleNamespace
from typing import Any

from swarm.ports import (GROUPS, PortError, _is_text, _is_whole, check_groups, check_labels, check_params,
                         check_walks, loop_erase)

PORTS = {"in": ("walks", "labels", "steps"), "out": ("errors", "summary")}
COUNTERS = ("walks", "routes", "witnesses", "forced")


def planted_witnesses(walks: list[dict], labels: list[dict]) -> list[dict]:
    """One row per step on an arrived walk's loop-erased route: step and truth, the number of finders; by step."""
    check_walks(walks)
    check_labels(labels, walks)
    copied = [{tuple(step) for step in label["copied_steps"]} for label in labels]
    takers: dict[tuple[str, str], list[int]] = defaultdict(list)
    for agent, walk in enumerate(walks):
        route = loop_erase(walk["stations"])
        for step in set(zip(route, route[1:])):
            takers[step].append(agent)
    rows = []
    for step in sorted(takers):
        arrived = [agent for agent in takers[step] if walks[agent]["arrived"] is not None]
        if arrived:
            rows.append({"step": list(step),
                         "truth": len({_finder(step, agent, walks, labels, copied) for agent in arrived})})
    return rows


def _finder(step: tuple[str, str], agent: int, walks: list[dict], labels: list[dict], copied: list[set]) -> int:
    while step in copied[agent]:  # sources are earlier agents (check_labels), so this ends
        stations = walks[agent]["stations"]
        taken = sum(pair == step for pair in zip(stations, stations[1:]))
        if taken > 1:
            raise PortError(f"label {agent}: copied step {step[0]} -> {step[1]} occurs {taken} times in walk {agent}; "
                            "which one was copied is not recorded, so the truth would be a guess")
        agent = labels[agent]["source"]
    return agent


def _check_steps(steps: Any) -> list:
    if not isinstance(steps, list):
        raise PortError("steps must be a list of counted steps")
    for index, row in enumerate(steps):
        if not isinstance(row, dict) or not isinstance(row.get("step"), list) or len(row["step"]) != 2 or not all(
                _is_text(station) for station in row["step"]):
            raise PortError(f"counted step {index} must be an object with a step of two station names")
        for counter in COUNTERS:
            if not _is_whole(row.get(counter)) or row[counter] < 0:
                raise PortError(f"counted step {index}: {counter} must be a whole number of 0 or more")
    return steps


def count_errors(walks: list[dict], labels: list[dict], steps: list[dict]) -> list[dict]:
    """One row per step: step, truth, and each counter's error (its count less the truth)."""
    truth = planted_witnesses(walks, labels)
    _check_steps(steps)
    if [row["step"] for row in steps] != [row["step"] for row in truth]:
        raise PortError("the counted steps are not the steps the truth covers: count and score saw different walks")
    return [{"step": known["step"], "truth": known["truth"],
             "errors": {counter: counted[counter] - known["truth"] for counter in COUNTERS}}
            for counted, known in zip(steps, truth)]


def summarize(rows: list[dict]) -> dict:
    """Per counter over the steps: mean absolute error, bias (mean signed error) and the share of exact steps."""
    if not rows:
        return {"steps": 0, **{counter: None for counter in COUNTERS}}
    summary: dict[str, Any] = {"steps": len(rows)}
    for counter in COUNTERS:
        errors = [row["errors"][counter] for row in rows]
        summary[counter] = {"mean_abs": sum(abs(error) for error in errors) / len(errors),
                            "bias": sum(errors) / len(errors),
                            "exact": sum(error == 0 for error in errors) / len(errors)}
    return summary


def stage(inputs: dict, params: Any) -> dict:
    """The score stage (count half): walks, labels and counted steps in; per-step errors and one summary out."""
    check_params(params, ())
    errors = count_errors(inputs["walks"], inputs["labels"], inputs["steps"])
    return {"errors": errors, "summary": [summarize(errors)]}


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def route_outcomes(later: list[dict], groups: list[dict]) -> list[dict]:
    """One record per group, routed then holdout: agents, followed, arrived, steps_arrived, cost_arrived, steps_all."""
    check_walks(later)
    check_groups(groups, later)
    outcomes = []
    for name in GROUPS:
        members = [walk for walk, entry in zip(later, groups) if entry["group"] == name]
        arrived = [walk for walk in members if walk["arrived"] is not None]
        outcomes.append({"group": name, "agents": len(members),
                         "followed": sum(entry["followed"] for entry in groups if entry["group"] == name),
                         "arrived": len(arrived),
                         "steps_arrived": _mean([len(walk["costs"]) for walk in arrived]),
                         "cost_arrived": _mean([sum(walk["costs"]) for walk in arrived]),
                         "steps_all": _mean([len(walk["costs"]) for walk in members])})
    return outcomes


def _routes_stage(inputs: dict, params: Any) -> dict:
    check_params(params, ())
    return {"outcomes": route_outcomes(inputs["later"], inputs["groups"])}


ROUTES = SimpleNamespace(PORTS={"in": ("later", "groups"), "out": ("outcomes",)}, stage=_routes_stage)
