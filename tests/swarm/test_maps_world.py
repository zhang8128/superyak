"""The maps world (pre-registration 2026-12-02-maps-glue, "The world"; its check "Nesting" and the development world
kept for "Development reproduction"). These tests never use seeds 6000 to 6019, which the grid holds."""
from __future__ import annotations

import ast
import math
from pathlib import Path

import numpy as np
import pytest

from swarm.ports import PortError
from swarm.maps import world as mw

GLUE = (Path(__file__).resolve().parents[2]
        / "docs/superpowers/results/2026-12-02-swarm-maps-ceiling/glue.py")

# Known answers from glue.py's world() at febbeffb: (seed, agents, noise) -> (stations summed over maps, z[0], w[0]).
# w[0] and the totals come straight from the generator. z[0] also goes through np.exp, so it is a known answer only
# where it has been seen: the Mac (arm64), the Pi (aarch64, Rio Grande) and x86 (CI's check-swarm on ubuntu-26.04
# passed at 50de261d and b3db8302). A machine where it differs gets a tolerance, not a new answer (c0d21b8a).
# The maps themselves divide complex numbers, which rounds differently from one machine to another (d7eb9067), so they
# are checked against the script on the machine running the tests. Recorded on the Mac only (arm64, Python 3.13.5,
# numpy 2.4.3), never compared, a sha256 over every map value by repr: 726d955a...f2b (3300, 50, 0),
# df2e0e7e...9ca (3300, 50, 1e-2), e46cc7b3...322 (3304, 50, 1e-3).
DEVELOPMENT = {
    (3300, 50, 0.0): (907, -0.44847957006467176 - 0.3871582265555713j, 0.20155184775785095 + 0.642655155234151j),
    (3300, 50, 1e-2): (907, -0.44847957006467176 - 0.3871582265555713j, 0.20155184775785095 + 0.642655155234151j),
    (3304, 50, 1e-3): (903, -0.7767173567706964 + 0.48774775748920435j, 0.450511546802585 + 0.5447038268653728j),
}


def scripts_world():
    """glue.py's world(), and only it: parsed out of the script, so its sheaf_core import never runs."""
    tree = ast.parse(GLUE.read_text(encoding="utf-8"))
    [found] = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "world"]
    namespace = {"np": np}
    exec(compile(ast.Module([found], type_ignores=[]), str(GLUE), "exec"), namespace)
    return namespace["world"]


@pytest.mark.parametrize("key", sorted(DEVELOPMENT))
def test_the_development_world_is_the_scripts_world_value_for_value_on_this_machine(key):
    seed, agents, noise = key
    maps, z, w = scripts_world()(agents, 0.13, noise, seed)
    got = mw.development(seed, agents, noise)
    assert [sorted(m) for m in got.maps] == [sorted(m) for m in maps]
    assert all(mine[s] == theirs[s] for mine, theirs in zip(got.maps, maps) for s in theirs)  # exact, same machine
    assert np.array_equal(got.z, z) and np.array_equal(got.w, w)
    total, z0, w0 = DEVELOPMENT[key]
    assert sum(len(m) for m in got.maps) == total
    assert complex(got.z[0]) == z0 and complex(got.w[0]) == w0


def test_the_comparison_sees_one_changed_value():
    maps, _, _ = scripts_world()(50, 0.13, 0.0, 3300)
    got = mw.development(3300, 50, 0.0)
    station = min(maps[0])
    assert got.maps[0][station] == maps[0][station]
    assert got.maps[0][station] != maps[0][station] + 1e-15


def test_a_smaller_nested_world_is_the_first_agents_of_a_larger_one():
    small, large = mw.nested(11, 50, 1e-3), mw.nested(11, 150, 1e-3)
    assert np.array_equal(small.stations, large.stations)
    assert small.maps == large.maps[:50]
    assert np.array_equal(small.z, large.z[:50]) and np.array_equal(small.w, large.w[:50])
    assert np.array_equal(small.centres, large.centres[:50])


def test_agent_i_draws_from_its_own_generator_in_the_registered_order():
    got = mw.nested(11, 20, 1e-3)
    for i in (0, 7, 19):
        rng = np.random.default_rng([11, i])
        centre = rng.random(2)
        scale, turn = 0.5 + rng.random(), rng.random()
        offset = complex(rng.random(), rng.random())
        assert got.centres[i] == complex(centre[0], centre[1])
        assert got.z[i] == scale * np.exp(2j * np.pi * turn) and got.w[i] == offset


def test_another_seed_is_another_world():
    a, b = mw.nested(11, 50, 1e-3), mw.nested(12, 50, 1e-3)
    assert not np.array_equal(a.stations, b.stations)
    assert a.maps != b.maps


@pytest.mark.parametrize("make", [mw.nested, mw.development])
def test_a_map_holds_exactly_the_stations_within_the_radius_in_its_own_frame(make):
    got = make(11, 30, 0.0, radius=0.2)
    assert len(got.maps) == 30
    for a, held in enumerate(got.maps):
        within = {s for s in range(len(got.stations)) if abs(got.stations[s] - got.centres[a]) <= 0.2}
        assert set(held) == within
        for s, p in held.items():
            assert abs(got.z[a] * p + got.w[a] - got.stations[s]) < 1e-12


@pytest.mark.parametrize("make", [mw.nested, mw.development])
def test_frames_and_centres_lie_in_their_registered_ranges(make):
    got = make(11, 200, 0.0)
    assert np.all((0.5 <= np.abs(got.z)) & (np.abs(got.z) <= 1.5))
    for values in (got.w, got.centres, got.stations):
        assert np.all((0 <= values.real) & (values.real < 1) & (0 <= values.imag) & (values.imag < 1))
    angles = np.angle(got.z)
    assert angles.min() < -2 and angles.max() > 2  # rotations cover the circle, not one half


def test_noise_has_the_registered_size_per_coordinate():
    got = mw.nested(11, 200, 1e-2)
    noise = np.array([p - (got.stations[s] - got.w[a]) / got.z[a]
                      for a, held in enumerate(got.maps) for s, p in held.items()])
    assert noise.size > 1000
    for part in (noise.real, noise.imag):
        assert abs(part.std() - 1e-2) < 1e-3 and abs(part.mean()) < 1e-3


def test_noise_levels_share_one_draw_so_cells_are_paired():
    low, high = mw.nested(11, 20, 1e-4), mw.nested(11, 20, 1e-3)
    for a in range(20):
        for s, p in low.maps[a].items():
            exact = (low.stations[s] - low.w[a]) / low.z[a]
            assert abs((high.maps[a][s] - exact) - 10 * (p - exact)) < 1e-12


def test_returned_arrays_are_read_only():
    got = mw.nested(11, 5, 0.0)
    for values in (got.stations, got.z, got.w, got.centres):
        with pytest.raises(ValueError):
            values[0] = 0


HOSTILE = [
    dict(seed=True), dict(seed=-1), dict(seed=2**32), dict(seed=1.0), dict(seed="1"), dict(seed=None),
    dict(agents=0), dict(agents=-1), dict(agents=True), dict(agents=2.5), dict(agents=100_001), dict(agents="5"),
    dict(noise=-1e-3), dict(noise=math.nan), dict(noise=math.inf), dict(noise=1.5), dict(noise="0"),
    dict(noise=True), dict(noise=None), dict(noise=10**400),
    dict(stations=0), dict(stations=1_000_001), dict(stations=4.0),
    dict(radius=0), dict(radius=-0.1), dict(radius=math.nan), dict(radius=2.5), dict(radius="0.1"),
    dict(radius=-math.inf),
]


@pytest.mark.parametrize("make", [mw.nested, mw.development])
@pytest.mark.parametrize("bad", HOSTILE, ids=repr)
def test_hostile_settings_are_refused_with_a_port_error(make, bad):
    args = dict(seed=11, agents=5, noise=0.0, stations=400, radius=0.13) | bad
    with pytest.raises(PortError):
        make(args.pop("seed"), args.pop("agents"), args.pop("noise"), **args)


def test_the_edges_of_each_range_are_accepted():
    assert len(mw.nested(0, 1, 0, stations=1, radius=2).maps) == 1
    assert len(mw.nested(2**32 - 1, 1, 1.0, radius=1e-9).maps) == 1
