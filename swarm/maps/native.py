"""Arm R: the layout weighed in Rust, once an agent, as arm N is in numpy (spec docs/superpowers/specs/2026-12-06-
maps-layout.md, decisions 2, 4 and 9). The crate is swarm/native/weigh, built by `make build-weigh`.

- `library`: the built library, loaded once a path; a missing one is refused by name with how to build it, and one
  that speaks another ABI is refused, with no quiet fallback to N or V.
- `weigh`: arm R for agent a and its draw, answering as `layout.weigh` does, the layout checked first.
- `_weigh`: the same for a layout already checked, as graph_capped calls it once an agent.

Python allocates every output and checks every input by name before the call; the crate checks the bounds again.
"""
from __future__ import annotations

import ctypes
import functools
import pathlib
import sys
from typing import Any

import numpy as np

from swarm.maps import layout as lo
from swarm.maps import partners as pa
from swarm.ports import PortError, show

ABI = 1  # the crate's weigh_abi()
CRATE = pathlib.Path(__file__).resolve().parents[1] / "native" / "weigh"
LIBRARY = CRATE / "target" / "release" / ("libweigh.dylib" if sys.platform == "darwin" else "libweigh.so")

_I64, _F64, _I32 = ctypes.c_int64, ctypes.c_double, ctypes.c_int32
_I64P, _F64P, _I32P = ctypes.POINTER(_I64), ctypes.POINTER(_F64), ctypes.POINTER(_I32)


def _load(path: pathlib.Path) -> ctypes.CDLL:
    if not path.is_file():
        raise PortError(f"the weighing library {path} isn't built: run make build-weigh (cargo build --offline "
                        f"--release in {CRATE})")
    lib = ctypes.CDLL(str(path))
    lib.weigh_abi.argtypes, lib.weigh_abi.restype = [], _I32
    if lib.weigh_abi() != ABI:
        raise PortError(f"the weighing library {path} speaks ABI {lib.weigh_abi()} and swarm.maps.native speaks "
                        f"{ABI}: run make build-weigh")
    lib.weigh_agent.argtypes = [_I64P, _I64, _I64P, _F64P, _I64, _I64, _I64P, _I64, _I64P, _I64, _F64, _F64, _F64,
                                _F64P, _I64P, _I64, _I64P, _I32P]
    lib.weigh_agent.restype = _I32
    return lib


@functools.cache
def _loaded(path: pathlib.Path) -> ctypes.CDLL:
    return _load(path)


def library(path: Any = None) -> ctypes.CDLL:
    """The weighing library at `path` (the repository's build, LIBRARY, by default), loaded once."""
    return _loaded(pathlib.Path(LIBRARY if path is None else path).resolve())


def _slot(lay: lo.Layout) -> np.ndarray:
    s = lay.slot
    if (not isinstance(s, np.ndarray) or s.dtype != np.int64 or s.ndim != 1 or not s.flags.c_contiguous
            or not s.flags.writeable or len(s) != len(lay.stations)):
        raise PortError(f"slot must be a writable one-dimensional C-contiguous int64 array of one entry for each of "
                        f"the {len(lay.stations)} stations, not {show(s)}")
    return s


def weigh(lay: lo.Layout, a: Any, drawn: Any) -> list[tuple[float, int]] | None:
    """Arm R: (w, b) for each b in `drawn` sharing 2 or more stations with agent a, in drawn's order, each w within
    1e-6 relative of V's (decision 3); None where a side's spread is out of V's band, for A to weigh again."""
    return _weigh(lo.checked(lay), a, drawn)


def _weigh(lay: lo.Layout, a: Any, drawn: Any) -> list[tuple[float, int]] | None:
    """`weigh` for a layout `lo.checked` has passed."""
    lib = library()
    agents = len(lay.ptr) - 1
    lo._agent(a, agents)
    d = lo._agents("drawn", list(drawn), agents)
    slot, n = _slot(lay), len(d)
    w, b = np.empty(max(n, 1), dtype=np.float64), np.empty(max(n, 1), dtype=np.int64)
    count, handed_back = _I64(0), _I32(0)
    code = lib.weigh_agent(lay.ptr.ctypes.data_as(_I64P), agents, lay.code.ctypes.data_as(_I64P),
                           lay.pos.ctypes.data_as(_F64P), len(lay.code), len(slot), slot.ctypes.data_as(_I64P),
                           int(a), d.ctypes.data_as(_I64P), n, pa.SPREAD_LOW, pa.SPREAD_HIGH, pa.SPREAD_SHARE,
                           w.ctypes.data_as(_F64P), b.ctypes.data_as(_I64P), n, ctypes.byref(count),
                           ctypes.byref(handed_back))
    if code < 0:  # every input was checked above, so this is the crate's bug or a layout changed since its check
        raise PortError(f"the weighing library refused agent {show(a)}'s call with code {code}")
    if handed_back.value:
        return None
    k = count.value
    return [(float(x), int(y)) for x, y in zip(w[:k], b[:k])]
