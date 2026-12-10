"""The contract between swarm modules: the world table, and records as JSON lines.

A world is a static table, as test 4's worlds are ("Every world is a static table"): from each station, its options
(a name and a content digest) and, for each content, the step it takes (the next station, a verdict and a cost). The
world module writes one; the swarm reads one. Neither imports the other.

Every check refuses with a PortError that names what was wrong, never a crash (spec, rule 4).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Iterator, TypeGuard

WORLD_KIND = "swarm.world"
WORLD_VERSION = 1
MAX_BUDGET = 1_000_000
MAX_COST = 1_000_000_000
MAX_STATIONS = 100_000
MAX_OPTIONS = 1_000
MAX_TEXT = 256
MAX_SEED = 2**63 - 1  # a stage's seed: a whole number from 0 to this


class PortError(ValueError):
    """Input outside a port's range, with what was wrong."""


def _is_text(value: Any) -> bool:
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_TEXT:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


MAX_SHOWN = 100


def show(value: Any) -> str:
    """The value for a refusal's message: its repr, cut to MAX_SHOWN characters. A whole number too long for Python to
    print (over 4,300 digits) is described by its sign and its digits, so the refusal itself can't fail."""
    try:
        text = repr(value)
    except RecursionError:  # a Python caller's deep value; from JSON almost never (measured: json.loads and repr
        # give up at depths 9,999 and 9,998 on Python 3.13.5, 994 and 996 on 3.11.2; repr prints 20,000 on 3.14.8)
        return f"a {type(value).__name__} nested too deeply to show"
    except ValueError:
        if isinstance(value, int):
            sign = "a negative " if value < 0 else "a "
            return f"{sign}whole number of about {int(value.bit_length() * 0.30103) + 1} digits"
        return f"a {type(value).__name__} holding a number too long to show"
    return text if len(text) <= MAX_SHOWN else text[:MAX_SHOWN - 3] + "..."


def _is_whole(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def whole(name: str, value: Any, low: int, high: int) -> int:
    """Return `value` if it is a whole number (not a bool) from `low` to `high`; otherwise raise a PortError naming it."""
    if not _is_whole(value) or not low <= value <= high:
        raise PortError(f"{name} must be a whole number from {low} to {high}, got {show(value)}")
    return value


def _check_cost(cost: Any, where: str) -> None:
    if isinstance(cost, bool) or not isinstance(cost, (int, float)):
        raise PortError(f"{where}: cost must be a number, got {type(cost).__name__}")
    if not 0 <= cost <= MAX_COST:  # also refuses NaN and both infinities
        raise PortError(f"{where}: cost must be finite, from 0 to {MAX_COST}, got {show(cost)}")


def check_world(world: Any) -> dict:
    """Return `world` unchanged if it is a well-formed world table; otherwise raise PortError."""
    if not isinstance(world, dict):
        raise PortError(f"a world must be an object, got {type(world).__name__}")
    if world.get("kind") != WORLD_KIND:
        raise PortError(f"kind must be {show(WORLD_KIND)}, got {show(world.get('kind'))}")
    version = world.get("version")
    if not _is_whole(version) or version != WORLD_VERSION:
        raise PortError(f"version must be {WORLD_VERSION}, got {show(version)}")
    budget = world.get("budget")
    if not _is_whole(budget) or not 1 <= budget <= MAX_BUDGET:
        raise PortError(f"budget must be a whole number from 1 to {MAX_BUDGET}, got {show(budget)}")

    states = world.get("states")
    if not isinstance(states, dict) or not states:
        raise PortError("states must be a non-empty object")
    if len(states) > MAX_STATIONS:
        raise PortError(f"states: at most {MAX_STATIONS} stations, got {len(states)}")
    for station in states:
        if not _is_text(station):
            raise PortError(f"station names must be text of 1 to {MAX_TEXT} characters, got {show(station)}")

    start = world.get("start")
    if not isinstance(start, str) or start not in states:
        raise PortError(f"start must be a station the world holds, got {show(start)}")
    arrivals = world.get("arrivals")
    if not isinstance(arrivals, list) or not arrivals:
        raise PortError("arrivals must be a non-empty list of stations")
    for arrival in arrivals:
        if not isinstance(arrival, str) or arrival not in states:
            raise PortError(f"arrivals: {show(arrival)} is not a station the world holds")

    for station, entry in states.items():
        _check_station(station, entry, states)
    return world


def _check_station(station: str, entry: Any, states: dict) -> None:
    where = f"station {show(station)}"
    if not isinstance(entry, dict):
        raise PortError(f"{where}: must be an object with options and step")
    options, step = entry.get("options"), entry.get("step")
    if not isinstance(options, list) or not isinstance(step, dict):
        raise PortError(f"{where}: options must be a list and step an object")
    if len(options) > MAX_OPTIONS:
        raise PortError(f"{where}: at most {MAX_OPTIONS} options, got {len(options)}")
    contents = []
    for option in options:
        if (not isinstance(option, list) or len(option) != 2
                or not _is_text(option[0]) or not _is_text(option[1])):
            raise PortError(f"{where}: each option must be [name, content], text of 1 to {MAX_TEXT} characters")
        if option[1] in contents:
            raise PortError(f"{where}: two options share the content {show(option[1])}")
        contents.append(option[1])
    for content in contents:
        if content not in step:
            raise PortError(f"{where}: option content {show(content)} has no step")
    for content, outcome in step.items():
        if content not in contents:
            raise PortError(f"{where}: step {show(content)} has no option")
        if not isinstance(outcome, list) or len(outcome) != 3:
            raise PortError(f"{where}: step {show(content)} must be [next station, verdict, cost]")
        next_station, verdict, cost = outcome
        if not isinstance(next_station, str) or next_station not in states:
            raise PortError(f"{where}: step {show(content)} goes to {show(next_station)}, "
                            "a station the world does not hold")
        if not _is_text(verdict):
            raise PortError(f"{where}: step {show(content)} verdict must be text")
        _check_cost(cost, f"{where}, step {show(content)}")


def check_params(params: Any, names: tuple[str, ...], what: str = "params") -> dict:
    """Return `params` unchanged if it is an object with exactly the keys `names`; else raise PortError naming `what`."""
    if not isinstance(params, dict):
        raise PortError(f"{what} must be an object, got {type(params).__name__}")
    missing = [name for name in names if name not in params]
    if missing:
        raise PortError(f"{what}: missing {', '.join(missing)}")
    unknown = sorted(str(key) for key in params if key not in names)
    if unknown:
        raise PortError(f"{what}: unknown {', '.join(unknown)}")
    return params


def check_walks(walks: Any) -> list:
    """Return `walks` unchanged if each is a walk record, agents numbered 0, 1, ... in order; else raise PortError.

    A walk record: agent, stations (at least the start), one cost per step, and arrived (None or the last station).
    """
    if not isinstance(walks, list):
        raise PortError(f"walks must be a list, got {type(walks).__name__}")
    for index, walk in enumerate(walks):
        where = f"walk {index}"
        if not isinstance(walk, dict):
            raise PortError(f"{where} must be an object")
        if walk.get("agent") != index or not _is_whole(walk.get("agent")):
            raise PortError(f"{where}: agent must be {index}, got {show(walk.get('agent'))}")
        stations, costs = walk.get("stations"), walk.get("costs")
        if not isinstance(stations, list) or not stations or not all(_is_text(station) for station in stations):
            raise PortError(f"{where}: stations must be a non-empty list of station names")
        if not isinstance(costs, list) or len(costs) != len(stations) - 1:
            raise PortError(f"{where}: costs must hold one cost per step, {len(stations) - 1}")
        for cost in costs:
            _check_cost(cost, where)
        arrived = walk.get("arrived")
        if arrived is not None and arrived != stations[-1]:
            raise PortError(f"{where}: arrived must be None or its last station, got {show(arrived)}")
    return walks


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


KINDS = ("own", "ignores", "whole", "partial")


def check_labels(labels: Any, walks: list) -> list:
    """Return `labels` unchanged if they are one planted label per walk: kind, the walk copied from, the steps copied."""
    if not isinstance(labels, list):
        raise PortError("labels must be a list of labels")
    if len(labels) != len(walks):
        raise PortError(f"one label per walk: {len(labels)} labels for {len(walks)} walks")
    for index, label in enumerate(labels):
        where = f"label {index}"
        if not isinstance(label, dict):
            raise PortError(f"{where} must be an object")
        if not _is_whole(label.get("agent")) or label.get("agent") != index:
            raise PortError(f"{where}: agent must be {index}")
        if label.get("kind") not in KINDS:
            raise PortError(f"{where}: kind must be one of {', '.join(KINDS)}")
        source = label.get("source")
        if source is not None and (not _is_whole(source) or not 0 <= source < index):
            raise PortError(f"{where}: source must be None or an earlier agent")
        copied = label.get("copied_steps")
        if not isinstance(copied, list) or not all(
                isinstance(step, list) and len(step) == 2 and all(_is_text(station) for station in step)
                for step in copied):
            raise PortError(f"{where}: each copied step must be a pair of station names")
        if (source is None) != (copied == []):
            raise PortError(f"{where}: copied steps need a source, and a source needs copied steps")
        stations = walks[index]["stations"]
        taken = set(zip(stations, stations[1:]))
        for step in copied:
            if tuple(step) not in taken:
                raise PortError(f"{where}: copied step {step} is not a step of walk {index}")
    return labels


GROUPS = ("routed", "holdout")


def check_groups(groups: Any, walks: list) -> list:
    """Return `groups` unchanged if they are one per later walk: routed or holdout, and whether it followed a route."""
    if not isinstance(groups, list):
        raise PortError("groups must be a list of groups")
    if len(groups) != len(walks):
        raise PortError(f"one group per walk: {len(groups)} groups for {len(walks)} walks")
    for index, entry in enumerate(groups):
        where = f"group {index}"
        if not isinstance(entry, dict):
            raise PortError(f"{where} must be an object")
        if not _is_whole(entry.get("agent")) or entry.get("agent") != index:
            raise PortError(f"{where}: agent must be {index}")
        if entry.get("group") not in GROUPS:
            raise PortError(f"{where}: group must be routed or holdout")
        if not isinstance(entry.get("followed"), bool):
            raise PortError(f"{where}: followed must be true or false")
        if entry["group"] == "holdout" and entry["followed"]:
            raise PortError(f"{where}: a holdout agent never follows a route")
    return groups


def check_routes(routes: Any) -> list:
    """Return `routes` unchanged if each row has a route of stations, one cost per step and a certified flag."""
    if not isinstance(routes, list):
        raise PortError("routes must be a list of route rows")
    for index, row in enumerate(routes):
        where = f"route row {index}"
        if not isinstance(row, dict):
            raise PortError(f"{where} must be an object")
        stations = row.get("route")
        if not isinstance(stations, list) or not stations or not all(_is_text(station) for station in stations):
            raise PortError(f"{where}: route must be a non-empty list of station names")
        costs = row.get("costs")
        if not isinstance(costs, list) or len(costs) != len(stations) - 1:
            raise PortError(f"{where}: costs must hold one cost per step, {len(stations) - 1}")
        for cost in costs:
            _check_cost(cost, where)
        if not isinstance(row.get("certified"), bool):
            raise PortError(f"{where}: certified must be true or false")
    return routes


def check_exposure(exposure: Any, walks: list) -> list:
    """Return `exposure` unchanged if it holds, for each walk in order, the distinct earlier walks it was shown."""
    if not isinstance(exposure, list) or len(exposure) != len(walks):
        raise PortError(f"exposure must be a list with one record per walk, {len(walks)}")
    for index, record in enumerate(exposure):
        where = f"exposure {index}"
        if not isinstance(record, dict) or record.get("agent") != index or not _is_whole(record.get("agent")):
            raise PortError(f"{where} must be an object for agent {index}")
        shown = record.get("shown")
        if not isinstance(shown, list):
            raise PortError(f"{where}: shown must be a list of distinct agents")
        for earlier in shown:  # each member first: set() of an unhashable member would crash, not refuse
            if not _is_whole(earlier) or not 0 <= earlier < index:
                raise PortError(f"{where}: shown {show(earlier)} is not an earlier agent")
        if len(set(shown)) != len(shown):
            raise PortError(f"{where}: shown must be a list of distinct agents")
    return exposure


def draw(seed: int, *key: object) -> int:
    """The swarm's one random draw: eight bytes of the sha256 of the seed and a key. The world and the swarm both
    draw with it, so a run is the same on any machine and any Python version."""
    text = ":".join(str(part) for part in (seed, *key))
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _refuse_constant(name: str) -> None:
    raise ValueError(f"{name} is not a finite number")


def read_jsonl(path: str | Path) -> Iterator[dict]:
    """Yield each line of a JSON-lines file as an object. Blank lines are skipped; NaN and Infinity are refused."""
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line, parse_constant=_refuse_constant)
            except ValueError as error:
                raise PortError(f"{path}: line {number}: {error}") from None
            except RecursionError:
                raise PortError(f"{path}: line {number}: JSON nested too deeply to read") from None
            if not isinstance(record, dict):
                raise PortError(f"{path}: line {number}: each line must be an object")
            yield record


def write_jsonl(path: str | Path, records: Iterable[dict]) -> None:
    """Write each record as one line of JSON. A non-finite number is refused, and nothing partial is left."""
    try:
        lines = [json.dumps(record, allow_nan=False, ensure_ascii=False) for record in records]
    except (TypeError, ValueError) as error:
        raise PortError(f"{path}: {error}") from None
    Path(path).write_text("".join(line + "\n" for line in lines), encoding="utf-8")
