"""The world module: a planted graph world, written as a `swarm.ports` world table.

Test 4's worlds are chains (600 of 800 have one route to arrival), so they can't test routing or independence. This
world has many routes: a start station S fans out to every station of layer 1, each station steps to at least
`branching` stations of the next layer, and every station from layer 2 on has at least two ways in, so every arrival
has at least two routes. `branching` is a floor, not the count: the ways-in rule adds steps, so the mean step count to
the next layer is at least 2 (measured at depth 6, width 8, seeds 0-19: 2.07, 2.50, 3.16 and 5.00 for branching 1, 2,
3 and 5). Steps cost 1 to 9. A share `round_trips` of stations get a side station that only leads back.

Every draw is a sha256 of the seed and a key, so a world is the same on any machine and any Python version.
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
from typing import Any, Iterator

from swarm.ports import WORLD_KIND, WORLD_VERSION, PortError, check_params, show, whole

PORTS = {"in": (), "out": ("world",)}
GRAPH_PARAMS = ("seed", "depth", "width", "branching", "arrivals", "round_trips", "back_steps")

MAX_SEED = 2**63 - 1
MAX_DEPTH = 1_000
MAX_WIDTH = 1_000
MAX_LAYER_STATIONS = 50_000
COSTS = range(1, 10)


def _draw(seed: int, *key: object) -> int:
    text = ":".join(str(part) for part in (seed, *key))
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _station(layer: int, index: int) -> str:
    return f"L{layer}-{index}"


def graph_world(*, seed: int, depth: int, width: int, branching: int, arrivals: int, round_trips: float,
                back_steps: float = 0.0) -> dict:
    """Build a planted graph world table; refuse any parameter outside its range with a PortError naming it.

    `back_steps` is the share of stations in layers 1 to depth - 1 that also get one step back to a drawn station of
    the layer before (S before layer 1). A round trip's only exit is its own station, so round trips alone make dead
    ends; a back step makes a cycle through stations other routes use, the case where a loop-erased graph can lose a
    step the walks' full graph keeps. At 0, the default, the world and its name are what they were without it.
    """
    whole("seed", seed, 0, MAX_SEED)
    whole("depth", depth, 2, MAX_DEPTH)
    whole("width", width, 2, MAX_WIDTH)
    whole("branching", branching, 1, width)
    whole("arrivals", arrivals, 1, width)
    for name, share in (("round_trips", round_trips), ("back_steps", back_steps)):
        if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 <= share <= 1:
            raise PortError(f"{name} must be a share from 0 to 1, got {show(share)}")
    if depth * width > MAX_LAYER_STATIONS:
        raise PortError(f"depth x width is {depth * width} stations, over the cap of {MAX_LAYER_STATIONS}")

    edges: dict[str, set[str]] = {"S": {_station(1, i) for i in range(width)}}
    for layer in range(1, depth):
        sources = [_station(layer, i) for i in range(width)]
        targets = [_station(layer + 1, i) for i in range(width)]
        for source in sources:
            ranked = sorted(targets, key=lambda target: _draw(seed, "edge", source, target))
            edges[source] = set(ranked[:branching])
        for target in targets:
            ways_in = [source for source in sources if target in edges[source]]
            ranked = sorted(sources, key=lambda source: _draw(seed, "way-in", target, source))
            for source in ranked:
                if len(ways_in) >= 2:
                    break
                if source not in ways_in:
                    edges[source].add(target)
                    ways_in.append(source)
    for index in range(width):
        edges[_station(depth, index)] = set()

    for layer in range(1, depth):
        before = ["S"] if layer == 1 else [_station(layer - 1, i) for i in range(width)]
        for index in range(width):
            station = _station(layer, index)
            if _draw(seed, "back-step", station) < back_steps * 2**64:
                edges[station].add(min(before, key=lambda target: _draw(seed, "back-to", station, target)))

    for station in [name for name in edges if not name.startswith(f"L{depth}-")]:
        if _draw(seed, "round-trip", station) < round_trips * 2**64:
            side = f"R-{station}"
            edges[station].add(side)
            edges[side] = {station}

    states = {}
    for station, nexts in edges.items():
        options, step = [], {}
        for next_station in sorted(nexts):
            content = hashlib.sha256(f"{seed}:{station}:{next_station}".encode("utf-8")).hexdigest()[:16]
            cost = COSTS[_draw(seed, "cost", station, next_station) % len(COSTS)]
            options.append([f"to-{next_station}", content])
            step[content] = [next_station, "pass", cost]
        states[station] = {"options": options, "step": step}

    last = [_station(depth, i) for i in range(width)]
    chosen = sorted(last, key=lambda station: _draw(seed, "arrival", station))[:arrivals]
    return {
        "kind": WORLD_KIND,
        "version": WORLD_VERSION,
        "name": f"graph-s{seed}-d{depth}-w{width}-b{branching}-a{arrivals}-r{round_trips}"
                + (f"-k{back_steps}" if back_steps else ""),
        "start": "S",
        "budget": 3 * (depth + 1),
        "arrivals": sorted(chosen),
        "states": states,
    }


TEST4_WORLDS = Path(__file__).resolve().parents[1] / "engram" / "experiments" / "northstar" / "test4_worlds.py"


def test4_worlds() -> Iterator[dict]:
    """Test 4's 800 worlds as world tables, the control: start L0, arrive at G, every step costs 1.

    Test 4's own builder makes them (it draws with numpy), in its fingerprint's order. A station a step reaches that
    the builder lists no options for, such as G, comes through as a station with none.
    """
    if not TEST4_WORLDS.is_file():
        raise PortError(f"test 4's worlds are not at {TEST4_WORLDS}")
    spec = importlib.util.spec_from_file_location("_swarm_test4_worlds", TEST4_WORLDS)
    assert spec is not None and spec.loader is not None  # a .py file that exists always gets a loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for source in module.all_worlds_as_dicts():
        states = {}
        for station, entry in source["states"].items():
            step = {content: [outcome[0], outcome[1], 1] for content, outcome in entry["step"].items()}
            states[station] = {"options": [list(option) for option in entry["options"]], "step": step}
        reached = {outcome[0] for entry in states.values() for outcome in entry["step"].values()}
        for station in sorted(reached - states.keys()):
            states[station] = {"options": [], "step": {}}
        flag = module.TRAP_FLAGS[source["trap"]]
        yield {
            "kind": WORLD_KIND,
            "version": WORLD_VERSION,
            "name": f"test4-{flag}-D{source['D']}-k{source['k']}-w{source['w']}-{source['form']}",
            "start": "L0",
            "budget": source["budget"],
            "arrivals": ["G"],
            "states": states,
        }


def stage(inputs: dict, params: Any) -> dict:
    """The world stage: params name a form, `graph` (with graph_world's parameters) or `test4` (with a world's name)."""
    if not isinstance(params, dict):
        raise PortError(f"params must be an object, got {type(params).__name__}")
    form = params.get("form")
    if form == "graph":
        check_params(params, ("form", *GRAPH_PARAMS))
        return {"world": [graph_world(**{name: params[name] for name in GRAPH_PARAMS})]}
    if form == "test4":
        check_params(params, ("form", "name"))
        for table in test4_worlds():
            if table["name"] == params["name"]:
                return {"world": [table]}
        raise PortError(f"no test 4 world is named {show(params['name'])}")
    raise PortError(f"params: form must be graph or test4, got {show(form)}")
