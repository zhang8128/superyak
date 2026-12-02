"""The secondary measures (pre-registration 2026-12-02-maps-glue, "Secondary, reported and not decided on"): A3's
error, sync's scale ratios at 1 hop and at 3 or more hops as in shrink.py, and per run the count of pairs sharing 2 or
more stations and of shared-station constraints. Seeds 9100 and 9101: neither reserved (6000-6019) nor spent
(3000-3304).
"""
from __future__ import annotations

import json
from collections import deque

import numpy as np
import pytest

from swarm.maps import drive, fits, secondary
from swarm.maps import stages as st
from swarm.maps.world import nested
from swarm.ports import PortError


def oracle_hops(maps, anchor):  # shrink.py's hops(), as written there: breadth-first over pairs sharing >= 2
    dist = {anchor: 0}
    todo = deque([anchor])
    while todo:
        a = todo.popleft()
        for b in range(len(maps)):
            if b not in dist and len(set(maps[a]) & set(maps[b])) >= 2:
                dist[b] = dist[a] + 1
                todo.append(b)
    return dist


def oracle_ratios(world, g, z, w):  # shrink.py's ratios() and gmean(), over every placed agent
    est, tru = [], []
    for i, a in enumerate(g.agents):
        for s, p in g.maps[i].items():
            est.append(z[i] * p + w[i]); tru.append(world.stations[s])
    est, tru = np.array(est), np.array(tru)
    c = np.linalg.lstsq(np.column_stack([est, np.ones_like(est)]), tru, rcond=None)[0][0]
    ratio = {a: abs(c * z[i]) / abs(world.z[a]) for i, a in enumerate(g.agents)}
    dist = oracle_hops(world.maps, g.agents[g.anchor])
    def gmean(xs):
        return float(np.exp(np.mean(np.log(xs)))) if xs else None
    return (gmean([r for a, r in ratio.items() if dist[a] == 1]), gmean([r for a, r in ratio.items() if dist[a] >= 3]))


def test_at_zero_noise_the_scale_ratios_are_one_and_A3_is_exact():
    m = secondary.measure(9100, 150, 0.0)
    assert m["sync_scale"]["agents_3_or_more"] > 0 and m["sync_scale"]["agents_1"] > 0  # both bands are measured
    assert abs(m["sync_scale"]["hop_1"] - 1) < 1e-9 and abs(m["sync_scale"]["hop_3_or_more"] - 1) < 1e-9
    assert m["A3"]["error"] < 1e-9


def test_the_scale_ratios_follow_shrink_py_under_noise():
    world, g, _ = drive.setup(9101, 150, 1e-2)
    z, w = fits.frames(g, "sync")
    hop_1, far = oracle_ratios(world, g, z, w)
    m = secondary.measure(9101, 150, 1e-2)["sync_scale"]
    assert m["hop_1"] == pytest.approx(hop_1, rel=1e-12) and m["hop_3_or_more"] == pytest.approx(far, rel=1e-12)
    dist = oracle_hops(world.maps, g.agents[g.anchor])
    assert (m["agents_1"], m["agents_3_or_more"]) == (sum(d == 1 for d in dist.values()),
                                                      sum(d >= 3 for d in dist.values()))
    assert abs(m["hop_1"] - 1) > 1e-6  # control: under noise the ratio moves, so the comparison can fail


def test_A3_is_the_tree_tree_global_fit_measured_like_the_registered_ones():
    world, g, evaluated = drive.setup(9100, 150, 1e-2)
    z, w = fits.frames(g, "A3")
    assert secondary.measure(9100, 150, 1e-2)["A3"] == {"error": fits.error(world, g, z, w, evaluated)}
    assert fits.SECONDARY["A3"] == ("tree", "tree", "global")


def test_pairs_and_constraints_count_the_placed_agents_shared_stations():
    world, g, _ = drive.setup(9100, 150, 1e-3)
    placed = set(g.agents)
    counts = {k: v for k, v in st.shared_counts(world.maps).items() if k[0] in placed and k[1] in placed}
    m = secondary.measure(9100, 150, 1e-3)
    assert m["pairs"] == sum(v >= 2 for v in counts.values()) > 0
    assert m["constraints"] == sum(counts.values()) > m["pairs"]


def test_an_empty_band_is_none_not_nan():
    world = nested(9100, 20, 1e-3, radius=2.0)  # every agent sees every station: all are 1 hop from the anchor
    g = st.graph(world.maps, fits.anchor(world.maps))
    z, w = fits.frames(g, "sync")
    ratios = secondary.scale_ratios(world, g, z, w)
    assert ratios["agents_1"] == len(g.agents) - 1 and ratios["agents_3_or_more"] == 0
    assert ratios["hop_3_or_more"] is None and ratios["hop_1"] is not None


def test_a_fit_that_raises_is_recorded_and_the_rest_still_measured(monkeypatch):
    real = fits.frames

    def frames(g, name):
        if name == "A3":
            raise PortError("the tree has no scale")
        return real(g, name)

    monkeypatch.setattr(secondary.fits, "frames", frames)
    m = secondary.measure(9100, 50, 1e-3)
    assert m["A3"] == {"raised": "PortError: the tree has no scale"} and m["sync_scale"]["hop_1"] is not None
    assert m["pairs"] > 0


def test_a_memory_error_is_never_recorded(monkeypatch):
    def short(g, name):
        raise MemoryError("Unable to allocate 9.00 GiB")

    monkeypatch.setattr(secondary.fits, "frames", short)
    with pytest.raises(MemoryError):
        secondary.measure(9100, 50, 1e-3)


def test_too_few_agents_are_refused_as_the_driver_refuses_them():
    with pytest.raises(PortError, match="at least 50"):
        secondary.measure(9100, 49, 1e-3)


def test_a_measure_is_strict_json_with_its_settings():
    m = secondary.measure(9100, 50, 1e-3)
    assert json.loads(json.dumps(m, allow_nan=False)) == m
    assert list(m) == ["seed", "agents", "noise", "pairs", "constraints", "A3", "sync_scale"]
    assert (m["seed"], m["agents"], m["noise"]) == (9100, 50, 1e-3)


def test_a_long_reason_is_cut_as_a_row_s_is(monkeypatch):
    from swarm.ports import MAX_TEXT

    def frames(g, name):
        raise PortError("x" * 100_000)

    monkeypatch.setattr(secondary.fits, "frames", frames)
    m = secondary.measure(9100, 50, 1e-3)
    assert m["A3"]["raised"] == ("PortError: " + "x" * 100_000)[:MAX_TEXT]
    assert len(m["sync_scale"]["raised"]) == MAX_TEXT
