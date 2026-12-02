"""The cells module: each arrived walk's route, its round trips removed by whiskered 2-cells in ncat's kernel (spec,
step 6). Loop erasure gives the same route by definition, so this is a conformance check between two implementations,
not a prediction; the kernel has no measured role here beyond its cost.

Construction. Chronological loop erasure, replayed: each time a station comes again, the current path is A; C; B with
C a cycle at that station. The kernel refuses a 2-generator with an identity boundary, so the spec's "C => identity" is
built anchored: e; C => e on e, the last step of A, or C; g => g on g, the first step of B, when A is only the start.
Each is whiskered by the rest of A and B, and the whiskered 2-cells are composed vertically. The kernel must agree that
the composite runs from the walk to the erased route. A cycle with no step on either side (a walk that ends where it
began) would need a 2-cell into an identity, so that walk is returned uncertified, with the reason.

A route's key is its 1-cell's `Cell.key()`. Every station and step of the walks is declared up front, in sorted order,
so within one output equal routes have equal keys whatever the order of the walks; keys are not compared across outputs.
Costs are kept beside the route: what the walk spent, and what its erased route costs.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

from swarm.ports import PortError, check_params, check_walks

PORTS = {"in": ("walks",), "out": ("routes",)}
NCAT = Path(__file__).resolve().parents[1] / "engram" / "ncat.py"
BUDGET_BYTES = 1 << 30
_loaded: Any = None


def _ncat() -> Any:
    """ncat.py over ncat_kernel.c, unchanged, loaded from where it lives (it builds the kernel on first use)."""
    global _loaded
    if _loaded is None:
        if not NCAT.is_file():
            raise PortError(f"ncat is not at {NCAT}")
        spec = importlib.util.spec_from_file_location("_swarm_ncat", NCAT)
        assert spec is not None and spec.loader is not None  # a .py file that exists always gets a loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _loaded = module
    return _loaded


def _erasures(stations: list[str]) -> tuple[list[str], list[tuple[list[str], list[str], list[str]]]]:
    """The loop-erased route, and each erasure as (A, C, B): the path A;C;B becomes A;B."""
    route: list[str] = []
    at: dict[str, int] = {}
    erasures = []
    for index, station in enumerate(stations):
        if station in at:
            cut = at[station]
            erasures.append((route[:cut + 1], route[cut:] + [station], stations[index:]))
            for gone in route[cut + 1:]:
                del at[gone]
            del route[cut + 1:]
        else:
            at[station] = len(route)
            route.append(station)
    return route, erasures


class _Uncertifiable(Exception):
    pass


class _Category:
    def __init__(self, walks: list[dict]):
        ncat = _ncat()
        self.refused = ncat.NCatError
        self.cat = ncat.NCat(budget_bytes=BUDGET_BYTES)
        names = sorted({station for walk in walks for station in walk["stations"]})
        self.objects = {name: self.cat.object() for name in names}
        pairs = sorted({pair for walk in walks for pair in zip(walk["stations"], walk["stations"][1:])})
        self.steps = {pair: self.cat.generator(self.objects[pair[0]], self.objects[pair[1]]) for pair in pairs}
        self.anchored: dict[tuple, Any] = {}

    def path(self, stations: list[str]) -> Any:
        if len(stations) == 1:
            return self.objects[stations[0]].identity()
        cell = self.steps[(stations[0], stations[1])]
        for pair in zip(stations[1:], stations[2:]):
            cell = cell.then(self.steps[pair], 0)
        return cell

    def _two_cell(self, source: list[str], target: list[str]) -> Any:
        key = (tuple(source), tuple(target))
        if key not in self.anchored:
            self.anchored[key] = self.cat.generator(self.path(source), self.path(target))
        return self.anchored[key]

    def _whiskered(self, left: list[str], alpha: Any, right: list[str]) -> Any:
        if len(left) >= 2:
            alpha = self.path(left).then(alpha, 0)
        if len(right) >= 2:
            alpha = alpha.then(self.path(right), 0)
        return alpha

    def certify(self, stations: list[str]) -> tuple[list[str], Any]:
        """The erased route and its 1-cell, once the kernel agrees the composite 2-cell runs walk => route."""
        route, erasures = _erasures(stations)
        total = None
        for before, cycle, after in erasures:
            if len(before) >= 2:  # anchored on the step into the cycle's station
                alpha = self._two_cell(before[-2:] + cycle[1:], before[-2:])
                step = self._whiskered(before[:-1], alpha, after)
            elif len(after) >= 2:  # the cycle is at the start: anchored on the step out
                alpha = self._two_cell(cycle + after[1:2], after[:2])
                step = self._whiskered([], alpha, after[1:])
            else:
                raise _Uncertifiable("a cycle with no step on either side needs a 2-cell into an identity, which "
                                     "the kernel refuses")
            total = step if total is None else total.then(step, 1)
        target = self.path(route)
        if total is not None and (total.source() != self.path(stations) or total.target() != target):
            raise _Uncertifiable("the kernel's composite does not run from the walk to the erased route")
        return route, target


def route_cells(walks: list[dict]) -> list[dict]:
    """One row per arrived walk: agent, route, key, costs (one per route step), walk_cost, route_cost, certified (and
    refusal when it isn't)."""
    check_walks(walks)
    arrived = [walk for walk in walks if walk["arrived"] is not None]
    if not arrived:
        return []
    try:
        category = _Category(arrived)
    except _ncat().NCatError as reason:  # declaring the stations and steps, before any walk: no row can be made
        raise PortError(f"the kernel refused the walks' stations and steps: {reason}") from None
    rows = []
    for walk in arrived:
        stations = walk["stations"]
        cost_of: dict[tuple[str, str], float] = {}
        for pair, cost in zip(zip(stations, stations[1:]), walk["costs"]):
            cost_of.setdefault(pair, cost)
        row = {"agent": walk["agent"]}
        try:
            route, cell = category.certify(stations)
            row.update(route=route, key=cell.key(), certified=True)
        except (_Uncertifiable, category.refused) as reason:
            route, _erased = _erasures(stations)
            row.update(route=route, key=category.path(route).key(), certified=False, refusal=str(reason))
        row["costs"] = [cost_of[pair] for pair in zip(route, route[1:])]
        row["walk_cost"] = sum(walk["costs"])
        row["route_cost"] = sum(row["costs"])
        rows.append(row)
    return rows


def stage(inputs: dict, params: Any) -> dict:
    """The cells stage: walks in, one route row per arrived walk out; it takes no params."""
    check_params(params, ())
    return {"routes": route_cells(inputs["walks"])}
