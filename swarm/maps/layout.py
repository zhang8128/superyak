"""The maps laid out once as compressed rows, and arm N: an agent's candidates gathered and weighed from the layout
in numpy, with no Python loop over stations (spec docs/superpowers/specs/2026-12-06-maps-layout.md).

- `build`: the stations numbered in sorted order, and each agent's stations as a row of `code` (their numbers,
  increasing) and `pos` (their positions), agent a's row from ptr[a] to ptr[a + 1] (decision 1).
- `weigh`: arm N for agent a and its draw (decision 2). It gathers the positions V gathers, in V's order, and calls
  the same `np.add.reduceat` on them, so its (w, b) and its hand-backs are V's bit for bit.
- `checked`: a layout refused by name unless every array is what `build` makes (decision 4), for any caller that
  hands a layout to code that doesn't check it again.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np

from swarm.maps import partners as pa
from swarm.ports import PortError, show


class Layout:
    """The stations, sorted, and each agent's row: ptr (int64, one more than the agents), code (int64) and pos
    (complex128). `slot` is weigh's scratch row, one entry a station, -1 between calls."""

    __slots__ = ("stations", "ptr", "code", "pos", "slot")

    def __init__(self, stations: Sequence, ptr: Any, code: Any, pos: Any):
        self.stations, self.ptr, self.code, self.pos = stations, ptr, code, pos
        self.slot = np.full(len(stations), -1, dtype=np.int64)


def build(maps: Sequence[Mapping]) -> Layout:
    """The layout of maps that graph_capped has checked (st._checked_maps: every position, and the stations' order)."""
    stations = tuple(sorted(set().union(*maps)))
    number = {s: i for i, s in enumerate(stations)}
    ptr = np.zeros(len(maps) + 1, dtype=np.int64)
    np.cumsum([len(held) for held in maps], out=ptr[1:])
    code = np.empty(int(ptr[-1]), dtype=np.int64)
    pos = np.empty(int(ptr[-1]), dtype=np.complex128)
    for a, held in enumerate(maps):
        names = sorted(held)
        code[ptr[a]:ptr[a + 1]] = [number[s] for s in names]
        pos[ptr[a]:ptr[a + 1]] = [complex(held[s]) for s in names]  # complex(), as V reads a position
    return Layout(stations, ptr, code, pos)


def _array(name: str, x: Any, dtype: type) -> np.ndarray:
    if not isinstance(x, np.ndarray) or x.dtype != dtype or x.ndim != 1 or not x.flags.c_contiguous:
        raise PortError(f"{name} must be a one-dimensional C-contiguous {np.dtype(dtype).name} array, not {show(x)}")
    return x


def checked(lay: Layout) -> Layout:
    """The layout, if its arrays are as `build` makes them: ptr starting at 0, never decreasing and ending at the
    length of code; every station number in range and increasing along each row; pos as long as code."""
    ptr, code = _array("ptr", lay.ptr, np.int64), _array("code", lay.code, np.int64)
    pos = _array("pos", lay.pos, np.complex128)
    if len(ptr) == 0 or ptr[0] != 0 or (np.diff(ptr) < 0).any() or ptr[-1] != len(code):
        raise PortError(f"ptr must start at 0, never decrease and end at the length of code ({len(code)})")
    if len(code) and (code.min() < 0 or code.max() >= len(lay.stations)):
        raise PortError(f"code must number the {len(lay.stations)} stations from 0")
    row = np.repeat(np.arange(len(ptr) - 1), np.diff(ptr))
    if ((row[1:] == row[:-1]) & (np.diff(code) <= 0)).any():
        raise PortError("code must increase along each agent's row")
    if len(pos) != len(code):
        raise PortError(f"pos must hold a position for each of code's {len(code)} entries, not {len(pos)}")
    return lay


def _agent(a: Any, agents: int) -> None:
    if isinstance(a, bool) or not isinstance(a, (int, np.integer)) or not 0 <= a < agents:
        raise PortError(f"the agent must be an index from 0 to {agents - 1}, not {show(a)}")


def _agents(name: str, x: Any, agents: int) -> np.ndarray:
    d = np.asarray(x)
    if d.ndim != 1 or (d.size and d.dtype.kind not in "iu") or (d.size and (d.min() < 0 or d.max() >= agents)):
        raise PortError(f"{name} must hold agents' indices from 0 to {agents - 1}, not {show(x)}")
    return d.astype(np.int64, copy=False)


def weigh(lay: Layout, a: Any, drawn: Any) -> list[tuple[float, int]] | None:
    """Arm N: (w, b) for each b in `drawn` sharing 2 or more stations with agent a, in drawn's order, as V gives them;
    None where V hands the agent back to A. A's stations are marked in the scratch row, the candidates' rows gathered
    by index and kept where a holds the station and the candidate shares 2 or more: the same positions as V's, in
    V's order (drawn's, then each pair's stations sorted). Then V's arithmetic, line for line."""
    ptr, code, pos, slot = lay.ptr, lay.code, lay.pos, lay.slot
    agents = len(ptr) - 1
    _agent(a, agents)
    d = _agents("drawn", list(drawn), agents)
    mine_lo, mine_hi = ptr[a], ptr[a + 1]
    slot[code[mine_lo:mine_hi]] = np.arange(mine_lo, mine_hi)
    try:
        lengths = ptr[d + 1] - ptr[d]
        owner = np.repeat(np.arange(d.size), lengths)
        idx = np.repeat(ptr[d] - (np.cumsum(lengths) - lengths), lengths) + np.arange(int(lengths.sum()))
        at_a = slot[code[idx]]
    finally:
        slot[code[mine_lo:mine_hi]] = -1
    hit = at_a >= 0
    counts = np.bincount(owner[hit], minlength=d.size)
    weighs = counts >= 2
    if not weighs.any():
        return []
    keep = hit & weighs[owner]
    sizes = counts[weighs]
    starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))
    spreads = []
    with np.errstate(all="ignore"):  # as V: a spread out of the band sends the agent back to one by one
        for p in (pos[at_a[keep]], pos[idx[keep]]):
            spread = np.add.reduceat(np.abs(p - np.repeat(np.add.reduceat(p, starts) / sizes, sizes)) ** 2, starts)
            if not ((spread >= pa.SPREAD_LOW) & (spread <= pa.SPREAD_HIGH)
                    & (spread > pa.SPREAD_SHARE * np.add.reduceat(np.abs(p) ** 2, starts))).all():  # NaN fails too
                return None
            spreads.append(spread)
        w = 1 / (1 / spreads[0] + 1 / spreads[1])
    return [(float(x), int(b)) for x, b in zip(w, d[weighs])]
