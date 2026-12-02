"""The count module: three plain counters per step (spec: the mechanism, step 5; the modules, count row).

For each step on the loop-erased route of a walk that arrived:
- walks: how many arrived walks take it;
- routes: how many distinct loop-erased routes among them;
- witnesses: the components of a union-find joining each walk that took it to every shown walk that took it too,
  counting only components that hold an arrived walk;
- forced: per such component, its arrived walks that were shown no walk taking the step (each must have found it on
  its own), or 1 if it has none; summed. A floor every explanation meets, never below witnesses or above walks.
"""
from __future__ import annotations

import pytest

from swarm import agents, count, ports, world


def walk(agent, stations, arrived=True):
    return {"agent": agent, "stations": stations, "costs": [1] * (len(stations) - 1),
            "arrived": stations[-1] if arrived else None}


def shown(agent, earlier=()):
    return {"agent": agent, "shown": list(earlier)}


def by_step(rows):
    return {tuple(row["step"]): row for row in rows}


# --- loop erasure -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("stations, erased", [
    (["S", "A", "G"], ["S", "A", "G"]),
    (["S", "A", "R", "A", "G"], ["S", "A", "G"]),
    (["S", "A", "B", "S", "C", "G"], ["S", "C", "G"]),
    (["S", "A", "B", "A", "B", "G"], ["S", "A", "B", "G"]),
    (["S"], ["S"]),
])
def test_loop_erasure_removes_each_loop_in_the_order_it_closes(stations, erased):
    assert count.loop_erase(stations) == erased


# --- the three counters on hand-built cases -------------------------------------------------------------------------

def test_a_walk_that_copied_a_step_it_was_shown_is_one_witness_with_its_source():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"])]
    exposure = [shown(0), shown(1, [0]), shown(2)]
    rows = by_step(count.count_steps(walks, exposure))
    assert rows[("S", "A")] == {"step": ["S", "A"], "walks": 3, "routes": 1, "witnesses": 2, "forced": 2}


def test_distinct_routes_count_loop_erased_station_sequences():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "R", "A", "G"]), walk(2, ["S", "B", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1), shown(2)]))
    assert rows[("A", "G")]["walks"] == 3
    assert rows[("A", "G")]["routes"] == 2  # the round trip erases to S A G, the same route as walk 0
    assert rows[("A", "G")]["witnesses"] == 3


def test_a_step_inside_an_erased_loop_is_not_counted():
    rows = by_step(count.count_steps([walk(0, ["S", "A", "R", "A", "G"])], [shown(0)]))
    assert ("A", "R") not in rows and ("R", "A") not in rows
    assert set(rows) == {("S", "A"), ("A", "G")}


def test_a_step_its_source_took_only_inside_a_closed_loop_counts_as_found_by_each_copier():
    """Rio Grande's follow-up 3 (f19dafa4), run by hand there: "took the step" means on the loop-erased route. The
    source went A to R and back, so A to R is off its route; two walks shown it keep A to R and are two witnesses, and
    both are forced finders. This is the rule's third named error, pinned so a change to it is a decision."""
    walks = [walk(0, ["S", "A", "R", "A", "G"]), walk(1, ["S", "A", "R", "G"]), walk(2, ["S", "A", "R", "G"])]
    exposure = [shown(0), shown(1, [0]), shown(2, [0])]
    rows = by_step(count.count_steps(walks, exposure))
    assert rows[("A", "R")]["walks"] == 2
    assert rows[("A", "R")]["witnesses"] == 2 and rows[("A", "R")]["forced"] == 2
    assert rows[("S", "A")]["witnesses"] == 1  # control: a step on the source's route joins its copiers to it


def test_walks_that_did_not_arrive_give_no_counts_of_their_own():
    walks = [walk(0, ["S", "A", "D"], arrived=False), walk(1, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1)]))
    assert ("A", "D") not in rows
    assert rows[("S", "A")]["walks"] == 1


def test_two_walks_that_copied_one_walk_which_never_arrived_are_one_witness():
    walks = [walk(0, ["S", "A", "D"], arrived=False), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"])]
    exposure = [shown(0), shown(1, [0]), shown(2, [0])]
    rows = by_step(count.count_steps(walks, exposure))
    assert rows[("S", "A")]["walks"] == 2
    assert rows[("S", "A")]["witnesses"] == 1
    assert rows[("A", "G")]["witnesses"] == 2  # the source never took A to G, so these two found it apart


def test_a_chance_match_after_exposure_counts_as_a_copy_the_rules_named_error():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1, [0])]))
    assert rows[("S", "A")]["witnesses"] == 1  # the record can't tell an ignorer's coincidence from a copy


def test_being_shown_a_walk_that_took_another_step_does_not_join():
    walks = [walk(0, ["S", "B", "G"]), walk(1, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1, [0])]))
    assert rows[("B", "G")]["witnesses"] == rows[("A", "G")]["witnesses"] == 1
    assert rows[("S", "A")]["witnesses"] == 1 and rows[("S", "B")]["witnesses"] == 1


def test_a_chain_of_copies_is_one_witness():
    walks = [walk(i, ["S", "A", "G"]) for i in range(4)]
    exposure = [shown(0), shown(1, [0]), shown(2, [1]), shown(3, [2])]
    assert by_step(count.count_steps(walks, exposure))[("S", "A")]["witnesses"] == 1


# --- forced finders: a floor every explanation meets --------------------------------------------------------------

def test_two_takers_shown_nobody_are_two_finders_even_when_a_third_was_shown_both():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1), shown(2, [0, 1])]))
    assert rows[("S", "A")]["witnesses"] == 1  # the rule joins all three through the walk shown both
    assert rows[("S", "A")]["forced"] == 2  # but 0 and 1 saw nobody take it, so each found it on its own


def test_a_taker_shown_only_walks_that_took_other_steps_is_forced():
    walks = [walk(0, ["S", "B", "G"]), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"]), walk(3, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1, [0]), shown(2), shown(3, [1, 2])]))
    assert rows[("S", "A")]["witnesses"] == 1
    assert rows[("S", "A")]["forced"] == 2  # 1 was shown only 0, which took S -> B; 2 was shown nothing


def test_a_forced_taker_that_did_not_arrive_is_not_counted():
    walks = [walk(0, ["S", "A", "D"], arrived=False), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"]),
             walk(3, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1, [0]), shown(2), shown(3, [0, 2])]))
    assert rows[("S", "A")]["witnesses"] == 1
    assert rows[("S", "A")]["forced"] == 1  # only 2 is forced and arrived; 0 saw nobody but never arrived


def test_a_component_whose_arrived_takers_were_all_shown_a_taker_counts_one():
    walks = [walk(0, ["S", "A", "D"], arrived=False), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"])]
    rows = by_step(count.count_steps(walks, [shown(0), shown(1, [0]), shown(2, [0])]))
    assert rows[("S", "A")]["forced"] == 1  # 1 and 2 may both have it from 0, which didn't arrive


def test_rows_come_sorted_by_step_and_hold_only_the_five_fields():
    walks = [walk(0, ["S", "B", "G"]), walk(1, ["S", "A", "G"])]
    rows = count.count_steps(walks, [shown(0), shown(1)])
    assert [row["step"] for row in rows] == sorted(row["step"] for row in rows)
    assert all(set(row) == {"step", "walks", "routes", "witnesses", "forced"} for row in rows)


def test_no_arrival_gives_no_rows():
    assert count.count_steps([walk(0, ["S", "A"], arrived=False)], [shown(0)]) == []


# --- properties on swarms -------------------------------------------------------------------------------------------

WORLD = world.graph_world(seed=21, depth=5, width=6, branching=3, arrivals=2, round_trips=0.3)
PLAN = {"agents": 80, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}


@pytest.mark.parametrize("seed", range(5))
def test_witnesses_and_routes_never_exceed_walks_and_each_is_at_least_one(seed):
    walks, exposure, _labels = agents.run_swarm(WORLD, PLAN, seed=seed)
    rows = count.count_steps(walks, exposure)
    assert rows
    for row in rows:
        assert 1 <= row["witnesses"] <= row["forced"] <= row["walks"]
        assert 1 <= row["routes"] <= row["walks"]


def test_with_nobody_shown_anything_every_walk_is_its_own_witness():
    walks, exposure, _labels = agents.run_swarm(WORLD, {**PLAN, "kinds": {"own": 1}}, seed=3)
    assert all(row["witnesses"] == row["forced"] == row["walks"] for row in count.count_steps(walks, exposure))


def test_whole_copiers_lower_the_witness_count_below_the_walk_count():
    walks, exposure, _labels = agents.run_swarm(WORLD, {**PLAN, "kinds": {"own": 1, "whole": 3}}, seed=3)
    rows = count.count_steps(walks, exposure)
    assert sum(row["witnesses"] for row in rows) < sum(row["walks"] for row in rows)


def test_on_test_4s_one_route_worlds_every_step_has_one_route():
    pytest.importorskip("numpy")
    for table in world.test4_worlds():
        if not table["name"].startswith("test4-repeat-D4-k3-w0"):
            continue
        walks, exposure, _labels = agents.run_swarm(table, {**PLAN, "agents": 30}, seed=1)
        rows = count.count_steps(walks, exposure)
        assert rows and all(row["routes"] == 1 for row in rows)


# --- the ports: walks and exposure are checked before counting ------------------------------------------------------

@pytest.mark.parametrize("bad", [
    [{"agent": 0, "stations": [], "costs": [], "arrived": None}],
    [{"agent": 0, "stations": ["S", "A"], "costs": [1], "arrived": "S"}],
    [{"agent": 0, "stations": ["S", "A"], "costs": [], "arrived": None}],
    [{"agent": True, "stations": ["S"], "costs": [], "arrived": None}],
    [{"agent": 1, "stations": ["S"], "costs": [], "arrived": None}],
    [{"agent": 0, "stations": ["S", 5], "costs": [1], "arrived": None}],
    [{"agent": 0, "stations": ["S", chr(0xD800)], "costs": [1], "arrived": None}],
    [{"agent": 0, "stations": ["S", "A"], "costs": [float("nan")], "arrived": None}],
    [{"agent": 0, "stations": "SA", "costs": [], "arrived": None}],
    [{"agent": 0, "stations": ["S"], "arrived": None}],
    ["walk"],
    "walks",
])
def test_malformed_walks_are_refused(bad):
    with pytest.raises(ports.PortError, match="walk"):
        count.count_steps(bad, [shown(0)])


@pytest.mark.parametrize("bad", [
    [shown(0), shown(1, [1])],
    [shown(0), shown(1, [2])],
    [shown(0), shown(1, [0, 0])],
    [shown(0), shown(1, [-1])],
    [shown(0), shown(1, [True])],
    [shown(0)],
    [shown(0), shown(0)],
    [shown(0), {"agent": 1, "shown": "0"}],
    [shown(0), {"agent": 1}],
    "exposure",
])
def test_malformed_exposure_is_refused(bad):
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"])]
    with pytest.raises(ports.PortError, match="exposure"):
        count.count_steps(walks, bad)


def test_each_shadowed_walk_check_refuses_with_its_own_reason():
    def refused(walks, reason):
        with pytest.raises(ports.PortError, match=reason):
            ports.check_walks(walks)

    refused(None, "walks must be a list")
    refused({"agent": 0}, "walks must be a list")
    refused([walk(0, ["S", "A", "G"]), {**walk(1, ["S", "A", "G"]), "agent": True}], "agent must be 1")
    refused([{"agent": 0, "stations": "SA", "costs": [1], "arrived": None}], "stations must be")
    refused([{"agent": 0, "stations": [], "costs": [], "arrived": None}], "stations must be")


def test_each_shadowed_exposure_check_refuses_with_its_own_reason():
    walks = [walk(i, ["S", "A", "G"]) for i in range(3)]

    def refused(exposure, reason):
        with pytest.raises(ports.PortError, match=reason):
            ports.check_exposure(exposure, walks)

    refused(None, "one record per walk")
    refused([shown(0), "agent 1", shown(2)], "exposure 1 must be an object")
    refused([shown(0), {"agent": True, "shown": []}, shown(2)], "exposure 1 must be an object")
    refused([shown(0), shown(1), shown(2, [True])], "not an earlier agent")


@pytest.mark.parametrize("member", [{}, [0], None, "0", 0.0, float("nan"), 10**30, -10**30])
def test_a_shown_member_of_any_hostile_type_is_refused_by_the_port_not_a_crash(member):
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"])]
    with pytest.raises(ports.PortError, match="exposure 1"):
        ports.check_exposure([shown(0), {"agent": 1, "shown": [member]}], walks)


@pytest.mark.parametrize("field, value", [
    ("stations", [["S"]]), ("stations", [{}]), ("stations", ["S", "x" * 10_000]), ("costs", [[1]]),
    ("costs", [10**30]), ("costs", [-10**30]), ("arrived", ["G"]), ("arrived", {}), ("agent", 10**30),
])
def test_a_walk_field_of_any_hostile_type_is_refused_by_the_port_not_a_crash(field, value):
    record = {**walk(0, ["S", "G"]), field: value}
    with pytest.raises(ports.PortError, match="walk 0"):
        ports.check_walks([record])
