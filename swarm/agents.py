"""The swarm module: stand-in agents walk a world table, one after another.

Each agent has a kind, planted by the plan's shares:
- `own` is shown nothing and walks by its own frame;
- `ignores` is shown earlier walks and still walks by its own frame (exposure without copying);
- `whole` replays the first shown walk that arrived, every step;
- `partial` walks by its own frame until it stands on a station of a shown walk that arrived (other than the start),
  then follows that walk for at most `segment` steps, once, then walks by its own frame again.

A frame is a preference: at a station, an agent takes the option with the least draw of its seed, the station and
how many times it has stood there, so a round trip is taken sometimes and then left.

Three outputs, kept apart (spec, step 5): the walks; the exposure record, which earlier walks each agent was shown,
arrived ones first, sampled by draws; and the planted labels, which steps each agent took by copying and from which walk. Detection reads the first two;
only the score module reads the labels.
"""
from __future__ import annotations

import collections
import hashlib
from typing import Any

from swarm.ports import KINDS, PortError, check_params, check_world, whole

PORTS = {"in": ("world",), "out": ("walks", "exposure", "labels")}
MAX_SEED = 2**63 - 1
MAX_AGENTS = 10_000
MAX_SEGMENT = 1_000


def _draw(seed: int, *key: object) -> int:
    text = ":".join(str(part) for part in (seed, *key))
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _check_plan(plan: Any) -> tuple[int, dict, int, int]:
    if not isinstance(plan, dict):
        raise PortError(f"a plan must be an object, got {type(plan).__name__}")
    count = whole("agents", plan.get("agents"), 1, MAX_AGENTS)
    kinds = plan.get("kinds")
    if not isinstance(kinds, dict):
        raise PortError("kinds must be an object of shares")
    for kind, share in kinds.items():
        if kind not in KINDS:
            raise PortError(f"kinds: {kind!r} is not one of {', '.join(KINDS)}")
        if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 <= share <= 1e9:
            raise PortError(f"kinds: the share of {kind!r} must be a number from 0 to 1e9, got {share!r}")
    if sum(kinds.values()) <= 0:
        raise PortError("kinds: the shares add up to nothing")
    shown = whole("shown", plan.get("shown"), 0, MAX_AGENTS)
    segment = whole("segment", plan.get("segment"), 1, MAX_SEGMENT)
    return count, kinds, shown, segment


def _kind(seed: int, agent: int, kinds: dict) -> str:
    total = sum(kinds.values())
    point = _draw(seed, "kind", agent) / 2**64 * total
    for kind in KINDS:
        share = kinds.get(kind, 0)
        if point < share:
            return kind
        point -= share
    return max(kinds, key=lambda kind: kinds[kind])  # only by rounding at the very top


def _sample(seed: int, agent: int, pool: list[int], count: int, tag: str) -> list[int]:
    """`count` distinct members of `pool` by draws, in draw order; the whole pool if it holds no more than that."""
    if count >= len(pool):
        return list(pool)
    chosen: list[int] = []
    attempt = 0
    while len(chosen) < count:
        pick = pool[_draw(seed, "shown", agent, tag, attempt) % len(pool)]
        attempt += 1
        if pick not in chosen:
            chosen.append(pick)
    return chosen


def _option_to(entry: dict, target: str) -> str:
    for _name, content in entry["options"]:
        if entry["step"][content][0] == target:
            return content
    raise AssertionError(f"no option leads to {target!r}")  # a shown walk took this step, so one exists


def _walk(world: dict, seed: int, agent: int, kind: str, sources: list[dict],
          segment: int) -> tuple[dict, list, int | None]:
    states, arrivals = world["states"], set(world["arrivals"])
    station = world["start"]
    stations, costs, copied = [station], [], []
    visits = collections.Counter({station: 1})
    follow: list[str] = list(sources[0]["stations"][1:]) if kind == "whole" and sources else []
    chosen = sources[0]["agent"] if follow else None
    segment_used = False
    while station not in arrivals and len(costs) < world["budget"]:
        entry = states[station]
        if not entry["options"]:
            break
        if kind == "partial" and not segment_used and station != world["start"]:
            for source in sources:
                if station in source["stations"]:
                    at = source["stations"].index(station)
                    follow = list(source["stations"][at + 1:at + 1 + segment])
                    segment_used = bool(follow)
                    if segment_used:
                        chosen = source["agent"]
                        break
        if follow:
            target = follow.pop(0)
            content = _option_to(entry, target)
            copied.append([station, target])
        else:
            content = min(entry["options"],
                          key=lambda option: _draw(seed, "frame", agent, station, visits[station], option[1]))[1]
        station, _verdict, cost = entry["step"][content]
        stations.append(station)
        costs.append(cost)
        visits[station] += 1
    walk = {"agent": agent, "stations": stations, "costs": costs,
            "arrived": station if station in arrivals else None}
    return walk, copied, chosen  # chosen only with a route to follow, whose first step is copied at once


def run_swarm(world: dict, plan: dict, *, seed: int) -> tuple[list[dict], list[dict], list[dict]]:
    """Walk `plan["agents"]` stand-in agents over `world`; return (walks, exposure, labels), each one record per agent."""
    check_world(world)
    whole("seed", seed, 0, MAX_SEED)
    count, kinds, shown_count, segment = _check_plan(plan)
    walks: list[dict] = []
    exposure: list[dict] = []
    labels: list[dict] = []
    arrived: list[int] = []
    not_arrived: list[int] = []
    for agent in range(count):
        kind = _kind(seed, agent, kinds)
        shown: list[int] = []
        if kind != "own":
            shown = _sample(seed, agent, arrived, shown_count, "arrived")
            shown += _sample(seed, agent, not_arrived, shown_count - len(shown), "other")
        sources = [walks[earlier] for earlier in shown if walks[earlier]["arrived"] is not None]
        walk, copied, source = _walk(world, seed, agent, kind, sources, segment)
        (arrived if walk["arrived"] is not None else not_arrived).append(agent)
        walks.append(walk)
        exposure.append({"agent": agent, "shown": shown})
        labels.append({"agent": agent, "kind": kind, "source": source, "copied_steps": copied})
    return walks, exposure, labels


def stage(inputs: dict, params: Any) -> dict:
    """The swarm stage: one world in; walks, exposure and labels out; params are the plan and the seed."""
    check_params(params, ("plan", "seed"))
    tables = inputs["world"]
    if len(tables) != 1:
        raise PortError(f"world: the in-port takes one world, got {len(tables)}")
    walks, exposure, labels = run_swarm(tables[0], params["plan"], seed=params["seed"])
    return {"walks": walks, "exposure": exposure, "labels": labels}
