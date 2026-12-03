"""The registered fits (pre-registration 2026-12-02-maps-glue, "The fits", and its check "Development reproduction").
These tests never use seeds 6000 to 6019."""
from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
import pytest

from swarm.ports import PortError
from swarm.maps import fits
from swarm.maps import stages as st
from swarm.maps import world as mw

SYNC_TXT = (Path(__file__).resolve().parents[2]
            / "docs/superpowers/results/2026-12-02-swarm-maps-ceiling/sync.txt")


def test_the_fits_are_the_registered_table():
    assert fits.FITS == {
        "chain": ("tree", "tree", "tree"),
        "sync": ("sheaf", "log", "global"),
        "A1": ("tree", "log", "global"),
        "A2": ("sheaf", "tree", "global"),
        "A4": ("sheaf", "log", "tree"),
    }
    assert fits.SECONDARY == {"A3": ("tree", "tree", "global")}
    assert fits.ADDED == {"sync_w": ("sheaf_w", "log_w", "global")}  # spec 2026-12-03-maps-weighted-fit.md


def test_the_anchor_has_the_most_two_station_partners_and_ties_go_to_the_lowest_index():
    point = {s: complex(s, s * s) for s in range(9)}
    maps = [{s: point[s] for s in held} for held in ({0, 1}, {0, 1, 2, 3}, {2, 3, 4, 5}, {4, 5}, {7, 8})]
    assert fits.anchor(maps) == 1  # agents 1 and 2 both have two partners
    maps[4] = {s: point[s] for s in (4, 5)}  # control: agent 4 now shares 4 and 5 with agent 2 only, its third
    assert fits.anchor(maps) == 2


@pytest.mark.parametrize("name", sorted(fits.FITS) + sorted(fits.SECONDARY) + sorted(fits.ADDED))
def test_every_fit_is_exact_without_noise(name):
    w = mw.nested(11, 50, 0.0)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, name)
    assert fits.error(w, g, z, off, g.agents) < 1e-9


def _glue_chain(maps, anchor):
    """glue.py's chain at febbeffb, quoted: pairwise least squares along a breadth-first tree."""
    def pair_sim(pa, pb):
        common = sorted(set(pa) & set(pb))
        A = np.array([[pb[s], 1] for s in common]); y = np.array([pa[s] for s in common])
        return np.linalg.lstsq(A, y, rcond=None)[0]
    frames = {anchor: (1 + 0j, 0j)}; todo = deque([anchor])
    while todo:
        a = todo.popleft()
        for b in range(len(maps)):
            if b not in frames and len(set(maps[a]) & set(maps[b])) >= 2:
                u, v = pair_sim(maps[a], maps[b]); za, wa = frames[a]
                frames[b] = (za * u, za * v + wa); todo.append(b)
    return frames


def test_the_chain_is_the_development_chain_to_rounding():
    w = mw.nested(11, 50, 1e-2)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, "chain")
    want = _glue_chain(w.maps, fits.anchor(w.maps))
    assert sorted(want) == list(g.agents)
    for i, a in enumerate(g.agents):
        assert abs(z[i] - want[a][0]) <= 1e-12 * abs(want[a][0])
        assert abs(off[i] - want[a][1]) <= 1e-12 * max(1.0, abs(want[a][1]))


def _sync_txt_rows():
    rows = []
    for line in SYNC_TXT.read_text().splitlines()[1:]:
        head, errors, _ = line.split(" | ")
        seed, noise = head.split()
        chain, _, _, sync = errors.split(", ")
        rows.append((int(seed), float(noise), chain, sync))
    return rows


def test_sync_txt_holds_the_rows_the_check_reads():
    rows = _sync_txt_rows()
    assert len(rows) == 25 and {r[0] for r in rows} == {3300, 3301, 3302, 3303, 3304}


@pytest.mark.parametrize("seed,noise,chain,sync", [r for r in _sync_txt_rows() if r[1] > 0])
def test_the_module_reproduces_the_development_errors_to_the_printed_digits(seed, noise, chain, sync):
    w = mw.development(seed, 50, noise)
    g = st.graph(w.maps, fits.anchor(w.maps))
    got = {name: fits.error(w, g, *fits.frames(g, name), g.agents) for name in ("chain", "sync")}
    assert (f"{got['chain']:.2e}", f"{got['sync']:.2e}") == (chain, sync)


@pytest.mark.parametrize("seed", [3300, 3301, 3302, 3303, 3304])
def test_without_noise_the_development_errors_are_rounding_both_there_and_here(seed):
    row = [r for r in _sync_txt_rows() if r[0] == seed and r[1] == 0]
    assert len(row) == 1 and float(row[0][2]) < 1e-11 and float(row[0][3]) < 1e-11
    w = mw.development(seed, 50, 0.0)
    g = st.graph(w.maps, fits.anchor(w.maps))
    for name in ("chain", "sync"):
        assert fits.error(w, g, *fits.frames(g, name), g.agents) < 1e-11


def test_the_error_is_blind_to_a_similarity_of_the_whole_map():
    w = mw.nested(11, 50, 1e-2)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, "sync")
    c, d = 0.3 - 1.1j, 2 + 5j
    assert abs(fits.error(w, g, c * z, c * off + d, g.agents) - fits.error(w, g, z, off, g.agents)) < 1e-12


def test_the_error_counts_only_the_evaluated_agents():
    w = mw.nested(11, 50, 1e-2)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, "chain")
    worst = max(g.agents, key=lambda a: fits.error(w, g, z, off, (a, g.agents[g.anchor])))
    rest = tuple(a for a in g.agents if a != worst)
    assert fits.error(w, g, z, off, rest) < fits.error(w, g, z, off, g.agents)


@pytest.mark.parametrize("name", ["", "SYNC", "A3x", None, 3])
def test_an_unknown_fit_is_refused(name):
    w = mw.nested(11, 20, 1e-3)
    g = st.graph(w.maps, fits.anchor(w.maps))
    with pytest.raises(PortError):
        fits.frames(g, name)


def test_the_secondary_fit_is_named_and_reachable():
    w = mw.nested(11, 20, 1e-3)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, "A3")
    assert z.shape == off.shape == (len(g.agents),)


@pytest.mark.parametrize("evaluated", [(), (999,), ("a",), None, (True,)])
def test_evaluated_agents_outside_the_placed_ones_are_refused(evaluated):
    w = mw.nested(11, 20, 1e-3)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, "chain")
    with pytest.raises(PortError):
        fits.error(w, g, z, off, evaluated)


def test_frames_of_the_wrong_shape_are_refused_by_the_error():
    w = mw.nested(11, 20, 1e-3)
    g = st.graph(w.maps, fits.anchor(w.maps))
    z, off = fits.frames(g, "chain")
    for bad_z, bad_w in ((np.append(z, 1), np.append(off, 0)), (z, off[:-1]), (z[:-1], off[:-1])):
        with pytest.raises(PortError):
            fits.error(w, g, bad_z, bad_w, g.agents)
