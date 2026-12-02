"""The maps world: stations in the unit square, and agents who each map the stations near them in their own frame.

A station's true position is a complex number. Agent a's frame is (z, w): a local point p is truly at z * p + w. Its
map holds every station within `radius` of its centre, at (true - w) / z plus complex Gaussian noise of standard
deviation `noise` per coordinate.

- `nested`: the registered world. Stations come from default_rng(seed) and agent i from default_rng([seed, i]), so a
  world of n agents is the first n agents of every larger world of the same seed, and every noise level of a seed
  scales one draw of noise.
- `development`: the world the development scripts drew (`glue.py`'s world()), one generator for everything. It is
  kept only for the pre-registration's "Development reproduction" check.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

import numpy as np

from swarm.ports import PortError, whole

MAX_SEED = 2**32 - 1
MAX_AGENTS = 100_000
MAX_STATIONS = 1_000_000


@dataclass(frozen=True)
class World:
    stations: np.ndarray            # true positions, complex, one per station
    centres: np.ndarray             # each agent's centre, complex
    z: np.ndarray                   # each agent's frame: true = z * local + w
    w: np.ndarray
    maps: tuple[dict[int, complex], ...]   # each agent's stations, in its own frame


def _real(name: str, value: Any, low: float, high: float, *, open_low: bool) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PortError(f"{name} must be a number, got {value!r}")
    try:
        number = float(value)
    except OverflowError:  # a whole number too large for a float
        number = math.inf
    if not math.isfinite(number):
        raise PortError(f"{name} must be a finite number, got {value!r}")
    if number > high or number < low or (open_low and number == low):
        side = "above" if open_low else "from"
        raise PortError(f"{name} must be {side} {low} up to {high}, got {value!r}")
    return number


def _settings(seed: Any, agents: Any, noise: Any, stations: Any, radius: Any) -> tuple[int, int, float, int, float]:
    return (whole("seed", seed, 0, MAX_SEED), whole("agents", agents, 1, MAX_AGENTS),
            _real("noise", noise, 0.0, 1.0, open_low=False), whole("stations", stations, 1, MAX_STATIONS),
            _real("radius", radius, 0.0, 2.0, open_low=True))


def _frozen(values: Iterable[complex]) -> np.ndarray:
    array = np.array(list(values), dtype=complex)
    array.setflags(write=False)
    return array


def nested(seed: Any, agents: Any, noise: Any, *, stations: Any = 400, radius: Any = 0.13) -> World:
    """The registered world: stations from default_rng(seed); agent i's centre, frame and noise from
    default_rng([seed, i]), drawn in that order (centre, scale, rotation, offset, then noise per station held)."""
    seed, agents, noise, stations, radius = _settings(seed, agents, noise, stations, radius)
    points = np.random.default_rng(seed).random((stations, 2))
    truth = points[:, 0] + 1j * points[:, 1]
    centres, zs, ws, maps = [], [], [], []
    for i in range(agents):
        rng = np.random.default_rng([seed, i])
        centre = rng.random(2)
        z = (0.5 + rng.random()) * np.exp(2j * np.pi * rng.random())
        w = rng.random() + 1j * rng.random()
        seen = np.flatnonzero(np.hypot(*(points - centre).T) <= radius)
        maps.append({int(s): (truth[s] - w) / z + noise * (rng.normal() + 1j * rng.normal()) for s in seen})
        centres.append(complex(centre[0], centre[1])); zs.append(z); ws.append(w)
    return World(_frozen(truth), _frozen(centres), _frozen(zs), _frozen(ws), tuple(maps))


def development(seed: Any, agents: Any, noise: Any, *, stations: Any = 400, radius: Any = 0.13) -> World:
    """The development scripts' world (`glue.py`'s world()), draw for draw: one generator for stations, then all
    centres, scales, rotations and offsets, then each agent's noise in turn."""
    seed, agents, noise, stations, radius = _settings(seed, agents, noise, stations, radius)
    rng = np.random.default_rng(seed)
    points = rng.random((stations, 2))
    truth = points[:, 0] + 1j * points[:, 1]
    centres = rng.random((agents, 2))
    z = (0.5 + rng.random(agents)) * np.exp(2j * np.pi * rng.random(agents))
    w = rng.random(agents) + 1j * rng.random(agents)
    maps = []
    for a, centre in enumerate(centres):
        seen = np.flatnonzero(np.hypot(*(points - centre).T) <= radius)
        maps.append({int(s): (truth[s] - w[a]) / z[a] + noise * (rng.normal() + 1j * rng.normal()) for s in seen})
    return World(_frozen(truth), _frozen(centres[:, 0] + 1j * centres[:, 1]), _frozen(z), _frozen(w), tuple(maps))


def fingerprint(maps: Iterable[Mapping[int, complex]]) -> str:
    """sha256 over every agent's stations in order, each value written exactly (repr round-trips a float)."""
    digest = hashlib.sha256()
    for a, held in enumerate(maps):
        for s in sorted(held):
            value = complex(held[s])
            digest.update(f"{a} {s} {value.real!r} {value.imag!r}\n".encode())
    return digest.hexdigest()
