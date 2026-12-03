"""Every stage of every port refuses a graph it can't use, with PortError and without a warning (modules spec, rule 4;
stage contracts, decision 1). graph() never builds these: it refuses a position that isn't a finite number before any
pair is made (since the pairs-per-agent spec's step 5: before it, a NaN gave LinAlgError). A Graph built any other
way could, and on 6c3229de five stages answered one without a word: the dense sheaf and the sparse one gave rotation
1 for a pair whose u was infinite or 0, scales_log gave NaN scales, and both global offsets gave NaN offsets for a
NaN position and a KeyError for a shared station that a map doesn't hold. Each stage is held only to the input it
reads.
"""
from __future__ import annotations

import re
from fractions import Fraction
import warnings
from dataclasses import replace

import numpy as np
import pytest

from swarm.maps import fits
from swarm.maps import stages as st
from swarm.ports import PortError

ROTATIONS = {**fits.ROTATIONS, "sheaf_sparse": st.rotations_sheaf_sparse}
OFFSETS = {"tree": st.offsets_tree, "tree_refit": st.offsets_tree_refit, "global": st.offsets_global,
           "global_pairs": st.offsets_global_pairs}
READ_MAPS = sorted(set(OFFSETS) - {"tree"})  # offsets_tree reads only the tree edges' own translations
READ_SHARED = ["global", "global_pairs"]  # tree_refit finds an edge's shared stations from the maps themselves


class TooDeep:
    """Stands for a value nested past repr's limit, as test_swarm_hostile_values.TooDeepToShow does: its repr raises."""

    def __repr__(self) -> str:
        raise RecursionError("maximum recursion depth exceeded while getting the repr of an object")


WRONG_TYPES = {"string": "1", "none": None, "list": [1, 2], "array": np.array([1.0, 2.0]),  # "1" parses as 1
               "too deep": TooDeep(), "huge": 10 ** 400, "huge negative": -10 ** 400}  # past float's range, both ends
with np.errstate(over="ignore"):  # where long double is double, as on the Mac's arm64, this is inf
    LONG_PAST_FLOAT = np.longdouble(10) ** 4000  # on the Pi's aarch64 a finite quad, whose cast to complex overflows
NOT_RATIOS = {"nan": complex("nan"), "inf": complex("inf"), "zero": 0j, "nan_imag": complex(1, float("nan")),
              "huge modulus": complex(1.7e308, 1.7e308), "tiny modulus": complex(5e-324, 5e-324),  # Rio Grande's
              "long double past float": LONG_PAST_FLOAT, **WRONG_TYPES}  # Rio Grande, 38f271c2
NOT_POSITIONS = {"nan": complex("nan"), "inf": complex(0, float("inf")), **WRONG_TYPES}
NAMES_IT = {"global": r"station 1 in agent 0's map is at", "global_pairs": r"station 1 in agent 0's map is at",
            "tree_refit": r"tree edge \(0, 1\)"}  # the refusal names where the bad position is, not another cause


def path(u):
    """5 agents on a path, every edge's u 1 except edge (1, 2), whose u is `u` both as a pair and as a tree edge;
    one more pair, (0, 2). Every agent holds stations 0, 1 and 2 at the same places, so any pair shares all three."""
    edges = [(0, 1, 1 + 0j, 0j), (1, 2, u, 0j), (2, 3, 1 + 0j, 0j), (3, 4, 1 + 0j, 0j)]
    pairs = edges + [(0, 2, 1 + 0j, 0j)]
    maps = tuple({0: 0j, 1: 1 + 0j, 2: 1j} for _ in range(5))
    shared = tuple((a, b, (0, 1, 2)) for a, b, _, _ in pairs)
    return st.Graph(maps=maps, agents=tuple(range(5)), anchor=0, pairs=tuple(pairs), tree=tuple(edges), shared=shared)


def quietly(call):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return call()


@pytest.mark.parametrize("u", sorted(NOT_RATIOS))
@pytest.mark.parametrize("name", sorted(ROTATIONS))
def test_rotations_refuse_a_pair_whose_u_is_not_a_frame_ratio(name, u):
    with pytest.raises(PortError, match="not a frame ratio"):
        quietly(lambda: ROTATIONS[name](path(NOT_RATIOS[u])))
    assert np.allclose(quietly(lambda: ROTATIONS[name](path(1 + 0j))), 1)  # control: the same graph with u 1


@pytest.mark.parametrize("u", sorted(NOT_RATIOS))
@pytest.mark.parametrize("name", sorted(fits.SCALES))
def test_scales_refuse_a_pair_whose_u_is_not_a_frame_ratio(name, u):
    with pytest.raises(PortError, match="not a frame ratio"):
        quietly(lambda: fits.SCALES[name](path(NOT_RATIOS[u])))
    assert np.allclose(quietly(lambda: fits.SCALES[name](path(1 + 0j))), 1)  # control


def with_position(p):
    g = path(1 + 0j)
    return replace(g, maps=({0: 0j, 1: p, 2: 1j},) + g.maps[1:])


@pytest.mark.parametrize("p", sorted(NOT_POSITIONS))
@pytest.mark.parametrize("name", READ_MAPS)
def test_offsets_refuse_a_position_that_is_not_a_finite_number(name, p):
    z = np.ones(5, dtype=complex)
    with pytest.raises(PortError, match="not a finite position") as refused:
        quietly(lambda: OFFSETS[name](with_position(NOT_POSITIONS[p]), z))
    assert re.search(NAMES_IT[name], str(refused.value)), str(refused.value)
    assert np.allclose(quietly(lambda: OFFSETS[name](path(1 + 0j), z)), 0)  # control: every offset 0


@pytest.mark.parametrize("station", [7, TooDeep()], ids=["7", "too deep"])
@pytest.mark.parametrize("name", READ_SHARED)
def test_offsets_refuse_a_shared_station_that_a_map_does_not_hold(name, station):
    g = path(1 + 0j)
    g = replace(g, shared=((0, 1, (0, 1, station)),) + g.shared[1:])
    with pytest.raises(PortError, match="does not hold"):
        quietly(lambda: OFFSETS[name](g, np.ones(5, dtype=complex)))


def test_refit_tree_offsets_refuse_a_tree_edge_whose_agents_share_no_station():
    g = path(1 + 0j)
    g = replace(g, maps=g.maps[:2] + ({5: 0j, 6: 1 + 0j},) + g.maps[3:])  # agent 2 now shares nothing with 1 or 3
    with pytest.raises(PortError, match="share no station"):
        quietly(lambda: st.offsets_tree_refit(g, np.ones(5, dtype=complex)))


@pytest.mark.parametrize("v", sorted(NOT_POSITIONS))
@pytest.mark.parametrize("name", ["tree", "unchecked"])
def test_tree_offsets_refuse_an_edge_whose_translation_is_not_finite(name, v):
    stage = st.offsets_tree_unchecked if name == "unchecked" else st.offsets_tree
    g = path(1 + 0j)
    g = replace(g, tree=g.tree[:1] + ((1, 2, 1 + 0j, NOT_POSITIONS[v]),) + g.tree[2:])
    with pytest.raises(PortError, match="not a finite translation"):
        quietly(lambda: stage(g, np.ones(5, dtype=complex)))
    for honest in (np.complex64(0), np.int64(0), 0, np.False_, Fraction(0)):  # control: numbers, if not Python's
        h = replace(g, tree=g.tree[:1] + ((1, 2, 1 + 0j, honest),) + g.tree[2:])
        assert np.allclose(quietly(lambda: stage(h, np.ones(5, dtype=complex))), 0)
    big = replace(g, tree=g.tree[:1] + ((1, 2, 1 + 0j, 10 ** 20),) + g.tree[2:])  # past int64, well inside float
    assert np.all(np.isfinite(quietly(lambda: stage(big, np.ones(5, dtype=complex)))))  # np.isfinite(10**20) raises


HELD = tuple({0: 0j, 1: 1 + 0j, 2: 1j} for _ in range(3))  # every agent holds 3 stations, so any pair is weighable


def all_shared(pairs):
    """Every pair sharing all 3 stations, as graph() lists it: the weighted stages read g.shared, and a graph
    without it is refused before u is read, which would hide the refusal these tests look for."""
    return tuple((a, b, (0, 1, 2)) for a, b, _, _ in pairs)


def triangle(u):
    """3 agents, every pair and every tree edge carrying u: so when u is a sequence, numpy stacks them all into one
    array of 2 dimensions instead of refusing a mix (test_rotations_..._not_a_frame_ratio's lists meet the mix)."""
    pairs = ((0, 1, u, 0j), (0, 2, u, 0j), (1, 2, u, 0j))
    return st.Graph(maps=HELD, agents=(0, 1, 2), anchor=0, pairs=pairs, tree=pairs[:2], shared=all_shared(pairs))


U_STAGES = {**{f"rotations_{k}": f for k, f in ROTATIONS.items()}, **{f"scales_{k}": f for k, f in fits.SCALES.items()}}


@pytest.mark.parametrize("u", ["list", "array"])
@pytest.mark.parametrize("name", sorted(U_STAGES))
def test_a_graph_whose_every_u_is_a_sequence_is_refused(name, u):
    with pytest.raises(PortError, match="not a frame ratio"):
        quietly(lambda: U_STAGES[name](triangle(WRONG_TYPES[u])))
    for honest in (1 + 0j, 1, True, np.float32(1)):  # control: every u 1, of any type Python counts as a number
        assert np.allclose(quietly(lambda: U_STAGES[name](triangle(honest))), 1), honest


def chain(u):
    """3 agents in a line, every pair and both tree edges carrying u. Each u alone is a fine ratio, but they
    compound: the tree's scale at agent 2 is |u|^2, and the log scales' least squares puts it at |u|^(4/3)."""
    pairs = ((0, 1, u, 0j), (1, 2, u, 0j), (0, 2, u, 0j))
    return st.Graph(maps=HELD, agents=(0, 1, 2), anchor=0, pairs=pairs, tree=pairs[:2], shared=all_shared(pairs))


@pytest.mark.parametrize("u", [1e300, 1e-300])  # e^(+-921) and beyond: past float's e^709 and its smallest e^-745
@pytest.mark.parametrize("name", sorted(fits.SCALES))
def test_scales_that_leave_floating_point_range_are_refused(name, u):
    with pytest.raises(PortError, match="floating point range"):  # not inf, and not a scale of 0 without a word
        quietly(lambda: fits.SCALES[name](chain(u + 0j)))
    assert np.all(np.isfinite(quietly(lambda: fits.SCALES[name](chain(1e100 + 0j)))))  # control: e^307 still fits


@pytest.mark.parametrize("p", [1e308 + 1e308j, -1e308])  # finite alone; agent 0's two pairs sum past float's range
@pytest.mark.parametrize("name", READ_SHARED)
def test_offsets_whose_sums_overflow_are_refused(name, p):
    with pytest.raises(PortError, match="overflow"):
        quietly(lambda: OFFSETS[name](with_position(p), np.ones(5, dtype=complex)))
    assert np.all(np.isfinite(quietly(lambda: OFFSETS[name](with_position(1e300), np.ones(5, dtype=complex)))))


@pytest.mark.parametrize("u", [np.finfo(float).tiny, 1e-300, 1e308, complex(1e308, -1e308) / 2],
                         ids=["tiny", "1e-300", "1e308", "1e308 at an angle"])
@pytest.mark.parametrize("name", sorted(U_STAGES))
def test_a_u_whose_modulus_is_inside_float_range_is_honest(name, u):
    """Rio Grande's rule refuses |u| past float's range or below its smallest normal; the ends just inside stay."""
    assert np.all(np.isfinite(quietly(lambda: U_STAGES[name](path(u + 0j)))))


@pytest.mark.parametrize("name", ["tree", "unchecked"])
def test_tree_offsets_refuse_a_translation_or_a_sum_past_float_range(name):
    """Rio Grande: with every v 1.7e308 the carried sum overflowed, and with z = v = 1e200 the product z v did; both
    gave inf with numpy's warning. A translation is taken when z_parent v is a finite number, as a position is."""
    stage = st.offsets_tree_unchecked if name == "unchecked" else st.offsets_tree
    g = path(1 + 0j)
    every = replace(g, tree=tuple((p, c, u, 1.7e308 + 0j) for p, c, u, _ in g.tree))
    with pytest.raises(PortError, match="floating point range"):
        quietly(lambda: stage(every, np.ones(5, dtype=complex)))
    big = replace(g, tree=tuple((p, c, u, 1e200 + 0j) for p, c, u, _ in g.tree))
    with pytest.raises(PortError, match="not a finite translation"):
        quietly(lambda: stage(big, np.full(5, 1e200, dtype=complex)))
    assert np.all(np.isfinite(quietly(lambda: stage(big, np.ones(5, dtype=complex)))))  # control: 1e200 alone fits


@pytest.mark.parametrize("p, frame", [(1.7e308 + 0j, 10), (np.float32(1e10), 1e300)], ids=["1.7e308", "float32"])
def test_refit_says_overflow_when_the_positions_are_finite_but_their_sum_is_not(p, frame):
    """Rio Grande (d67ae6cb): a position of 1.7e308 with frames of 10 overflowed the refit's sum, and the refusal said
    the position wasn't finite. A numpy float32 position is a finite number too."""
    with pytest.raises(PortError, match=r"tree edge \(0, 1\).*positions are finite.*overflow"):
        quietly(lambda: st.offsets_tree_refit(with_position(p), np.full(5, frame, dtype=complex)))
    assert np.all(np.isfinite(quietly(lambda: st.offsets_tree_refit(with_position(p), np.ones(5, dtype=complex)))))


CHAIN = ((0, 1, (1, 2)), (1, 2, (3, 4)), (2, 3, (5, 6)))  # agent, agent, the two stations they share


def _chain(kept, anchor):
    """Agents 0 to 3, each sharing two stations with the next, every map in one frame; the tree joins all four from
    the anchor, and the pairs and shared edges are the CHAIN links numbered in `kept`."""
    at = {1: 0j, 2: 1 + 0j, 3: 5 + 0j, 4: 6 + 0j, 5: 9 + 0j, 6: 10 + 0j}
    maps = tuple({s: at[s] for s in held} for held in ((1, 2), (1, 2, 3, 4), (3, 4, 5, 6), (5, 6)))
    links = [CHAIN[k] for k in kept]
    tree = [(a, b) for a, b, _ in CHAIN] if anchor == 0 else [(b, a) for a, b, _ in reversed(CHAIN)]
    return st.Graph(maps, (0, 1, 2, 3), anchor, tuple((a, b, 1 + 0j, 0j) for a, b, _ in links),
                    tuple((a, b, 1 + 0j, 0j) for a, b in tree), tuple(links))


# links kept, the anchor, how many agents lie apart from it
ISLANDS = {"two islands": ((0, 2), 0, 2), "the last agent alone": ((0, 1), 0, 1), "the anchor alone": ((0, 1), 3, 3)}

def _off_the_tree():
    """Every stage that reads the pairs or the shared edges rather than the tree, as a call on a graph."""
    calls = {f"rotations {n}": s for n, s in ROTATIONS.items() if n != "tree"}
    calls |= {f"scales {n}": s for n, s in fits.SCALES.items() if n != "tree"}
    for n in READ_SHARED:
        calls[f"offsets {n}"] = (lambda s: lambda g: s(g, np.ones(len(g.agents), dtype=complex)))(OFFSETS[n])
    return calls


OFF_THE_TREE = _off_the_tree()


@pytest.mark.parametrize("case", sorted(ISLANDS))
@pytest.mark.parametrize("name", sorted(OFF_THE_TREE))
def test_pairs_or_shared_edges_that_fall_into_islands_are_refused_by_name(name, case):
    """Nothing ties an agent apart from the anchor to the anchor's frame. Found in the pairs-per-agent spec's step 4:
    both global offsets gave NaN with only a MatrixRankWarning, scales_log blamed floating point range, the sheaf a
    repeated top eigenvalue."""
    assert len(OFF_THE_TREE) == 7  # rotations sheaf, sheaf_sparse, sheaf_w; scales log, log_w; offsets global, pairs
    kept, anchor, apart = ISLANDS[case]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        refused = rf"don't join every placed agent to the anchor: {apart} of the 4 lie apart"
        with pytest.raises(PortError, match=refused):
            OFF_THE_TREE[name](_chain(kept, anchor))
        OFF_THE_TREE[name](_chain((0, 1, 2), anchor))  # control: every link kept, the same graph is taken


GRAPH_MAPS = ({1: 0j, 2: 1 + 0j, 3: 2 + 1j}, {1: 0j, 2: 1 + 0j, 3: 2 + 1j}, {2: 0j, 3: 1 + 1j})  # 3 pairs, 2+ stations


@pytest.mark.parametrize("p", sorted(NOT_POSITIONS))
def test_graph_refuses_a_position_that_is_not_a_finite_number_before_any_pair_is_made(p):
    """Found in the pairs-per-agent spec's step 5: graph() handed positions straight to numpy's least squares, so a
    string, None or 10**400 gave UFuncTypeError, and a NaN LinAlgError with LAPACK's "illegal value" lines on stderr."""
    maps = [dict(m) for m in GRAPH_MAPS]
    maps[1][2] = NOT_POSITIONS[p]
    with pytest.raises(PortError, match=r"station 2 in agent 1's map is at .*, not a finite position"):
        quietly(lambda: st.graph(maps, 0))
    assert len(quietly(lambda: st.graph(GRAPH_MAPS, 0)).pairs) == 3  # control: the same maps, honest, are taken


@pytest.mark.parametrize("key", ["a", "\ud800", (1, 2), None], ids=["str", "lone surrogate", "tuple", "none"])
def test_graph_refuses_stations_that_cannot_be_put_in_order(key):
    """A pair's shared stations are kept sorted, so stations of kinds that don't compare have no order to keep."""
    maps = [dict(m) for m in GRAPH_MAPS]
    for m in maps[:2]:
        m[key] = 5 + 0j
    with pytest.raises(PortError, match=r"the maps' stations can't be put in order \((\w+) and (\w+)\)") as refused:
        quietly(lambda: st.graph(maps, 0))
    assert set(re.search(r"\((\w+) and (\w+)\)", str(refused.value)).groups()) == {"int", type(key).__name__}
