"""The score module's count half: each counter's error per step against the planted truth (spec, prediction (b)).

The truth follows the same population as the count module: a step on the loop-erased route of a walk that arrived.
Each arrived taker's copy of the step is followed back, source by source, to the walk that took it on its own; the
truth is how many such finders there are.
"""
from __future__ import annotations

import signal

import pytest

from swarm import agents, count, ports, score, world


def walk(agent, stations, arrived=True):
    return {"agent": agent, "stations": stations, "costs": [1] * (len(stations) - 1),
            "arrived": stations[-1] if arrived else None}


def label(agent, kind="own", source=None, copied=()):
    return {"agent": agent, "kind": kind, "source": source, "copied_steps": [list(step) for step in copied]}


def truth(walks, labels):
    return {tuple(row["step"]): row["truth"] for row in score.planted_witnesses(walks, labels)}


def test_two_finders_on_their_own_are_two():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"])]
    assert truth(walks, [label(0), label(1, "ignores")])[("S", "A")] == 2


def test_a_copier_and_its_source_are_one():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"])]
    labels = [label(0), label(1, "whole", 0, [("S", "A"), ("A", "G")])]
    assert truth(walks, labels) == {("S", "A"): 1, ("A", "G"): 1}


def test_copies_are_followed_back_through_a_copier_to_the_finder():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"])]
    labels = [label(0), label(1, "whole", 0, [("S", "A"), ("A", "G")]), label(2, "whole", 1, [("S", "A"), ("A", "G")])]
    assert truth(walks, labels)[("S", "A")] == 1


def test_a_finder_that_never_arrived_is_still_one_finder_for_its_copiers():
    walks = [walk(0, ["S", "A", "B"], arrived=False), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "G"])]
    labels = [label(0), label(1, "partial", 0, [("S", "A")]), label(2, "partial", 0, [("S", "A")])]
    rows = truth(walks, labels)
    assert rows[("S", "A")] == 1 and rows[("A", "G")] == 2


def test_a_partial_copier_finds_the_steps_it_did_not_copy():
    walks = [walk(0, ["S", "A", "B", "G"]), walk(1, ["S", "A", "B", "H"])]
    labels = [label(0), label(1, "partial", 0, [("A", "B")])]
    assert truth(walks, labels) == {("S", "A"): 2, ("A", "B"): 1, ("B", "G"): 1, ("B", "H"): 1}


def test_only_steps_on_an_arrived_walks_loop_erased_route_are_rows():
    walks = [walk(0, ["S", "A", "R", "A", "G"]), walk(1, ["S", "B", "D"], arrived=False)]
    assert set(truth(walks, [label(0), label(1)])) == {("S", "A"), ("A", "G")}


def test_the_errors_are_each_counter_less_the_truth():
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"]), walk(2, ["S", "A", "H"])]
    exposure = [{"agent": 0, "shown": []}, {"agent": 1, "shown": [0]}, {"agent": 2, "shown": [0]}]
    labels = [label(0), label(1, "whole", 0, [("S", "A"), ("A", "G")]), label(2, "ignores")]  # 2: a chance match
    rows = {tuple(r["step"]): r for r in score.count_errors(walks, labels, count.count_steps(walks, exposure))}
    assert rows[("S", "A")] == {"step": ["S", "A"], "truth": 2,
                                "errors": {"walks": 1, "routes": 0, "witnesses": -1, "forced": -1}}


def test_the_summary_gives_each_counters_mean_absolute_error_bias_and_exact_share():
    rows = [{"step": ["S", "A"], "truth": 2, "errors": {"walks": 1, "routes": 0, "witnesses": -1, "forced": 0}},
            {"step": ["A", "G"], "truth": 1, "errors": {"walks": 3, "routes": 0, "witnesses": 0, "forced": 2}}]
    assert score.summarize(rows) == {
        "steps": 2,
        "walks": {"mean_abs": 2.0, "bias": 2.0, "exact": 0.0},
        "routes": {"mean_abs": 0.0, "bias": 0.0, "exact": 1.0},
        "witnesses": {"mean_abs": 0.5, "bias": -0.5, "exact": 0.5},
        "forced": {"mean_abs": 1.0, "bias": 1.0, "exact": 0.5},
    }
    assert score.summarize([]) == {"steps": 0, "walks": None, "routes": None, "witnesses": None, "forced": None}


def test_the_counted_steps_and_the_truths_steps_must_be_the_same():
    walks = [walk(0, ["S", "A", "G"])]
    with pytest.raises(ports.PortError, match="not the steps"):
        score.count_errors(walks, [label(0)], [{"step": ["S", "A"], "walks": 1, "routes": 1, "witnesses": 1,
                                                "forced": 1}])


@pytest.mark.parametrize("seed", range(4))
def test_on_planted_worlds_with_no_chance_and_all_copies_shown_the_witness_rule_is_exact(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.0)
    plan = {"agents": 40, "kinds": {"own": 1, "whole": 1}, "shown": 1, "segment": 2}
    walks, exposure, labels = agents.run_swarm(table, plan, seed=seed)
    rows = score.count_errors(walks, labels, count.count_steps(walks, exposure))
    assert any(r["errors"]["walks"] > 0 for r in rows)  # the control: copying happened and walks over-counts
    assert all(r["errors"]["witnesses"] == 0 for r in rows)
    assert all(r["errors"]["forced"] == 0 for r in rows)


@pytest.mark.parametrize("seed", range(4))
def test_where_every_copy_shows_forced_never_counts_more_finders_than_the_truth(seed):
    # No round trips: a walk never revisits a station, so loop erasure removes nothing and every copied step shows.
    table = world.graph_world(seed=seed, depth=5, width=5, branching=2, arrivals=2, round_trips=0.0)
    plan = {"agents": 100, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    walks, exposure, labels = agents.run_swarm(table, plan, seed=seed)
    assert all(ports.loop_erase(w["stations"]) == w["stations"] for w in walks)  # the premise, checked
    counted = count.count_steps(walks, exposure)
    rows = score.count_errors(walks, labels, counted)
    assert any(c["forced"] > c["witnesses"] for c in counted)  # the control: the floor differs from the rule here
    assert all(r["errors"]["forced"] <= 0 for r in rows)


@pytest.mark.parametrize("seed", range(4))
def test_on_planted_worlds_with_every_kind_the_truth_is_never_above_the_walk_count(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.4)
    plan = {"agents": 60, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    walks, exposure, labels = agents.run_swarm(table, plan, seed=seed)
    rows = score.count_errors(walks, labels, count.count_steps(walks, exposure))
    assert rows and all(1 <= r["truth"] and r["errors"]["walks"] >= 0 for r in rows)


# --- the stage and the ports ----------------------------------------------------------------------------------------

def test_the_stage_reads_walks_labels_and_steps_and_writes_errors_and_a_summary():
    walks = [walk(0, ["S", "A", "G"])]
    steps = count.count_steps(walks, [{"agent": 0, "shown": []}])
    out = score.stage({"walks": walks, "labels": [label(0)], "steps": steps}, {})
    assert set(out) == set(score.PORTS["out"]) == {"errors", "summary"}
    assert score.PORTS["in"] == ("walks", "labels", "steps")
    assert out["summary"] == [score.summarize(out["errors"])] and len(out["errors"]) == 2


def test_the_stage_takes_no_params():
    with pytest.raises(ports.PortError, match="x"):
        score.stage({"walks": [], "labels": [], "steps": []}, {"x": 1})


@pytest.mark.parametrize("bad, message", [
    ("labels", "labels must be a list"),
    ([3], "label 0 must be an object"),
    ([{"agent": 1, "kind": "own", "source": None, "copied_steps": []}], "label 0: agent must be 0"),
    ([{"agent": 0, "kind": "flies", "source": None, "copied_steps": []}], "label 0: kind must be one of"),
    ([{"agent": 0, "kind": "whole", "source": 0, "copied_steps": [["S", "A"]]}], "label 0: source must be"),
    ([{"agent": 0, "kind": "whole", "source": True, "copied_steps": [["S", "A"]]}], "label 0: source must be"),
    ([{"agent": 0, "kind": "own", "source": None, "copied_steps": [["S"]]}], "label 0: each copied step"),
    ([{"agent": 0, "kind": "own", "source": None, "copied_steps": [["S", chr(0xD800)]]}], "label 0: each copied step"),
    ([{"agent": 0, "kind": "own", "source": None, "copied_steps": [["S", "A"]]}], "label 0: copied steps need a source"),
    ([{"agent": 0, "kind": "own", "source": None, "copied_steps": [["A", "G"]]}], "label 0: copied steps need a source"),
])
def test_malformed_labels_are_refused_by_the_port(bad, message):
    def hung(signum, frame):
        raise AssertionError("still following copies after 5 s: a label's source is not an earlier agent")

    previous = signal.signal(signal.SIGALRM, hung)
    signal.setitimer(signal.ITIMER_REAL, 5)
    try:
        with pytest.raises(ports.PortError, match=message):
            score.planted_witnesses([walk(0, ["S", "A", "G"])], bad)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


@pytest.mark.parametrize("second, message", [
    ({"agent": 1, "kind": "whole", "source": 0.5, "copied_steps": [["S", "A"]]}, "label 1: source must be"),
    ({"agent": 1, "kind": "whole", "source": True, "copied_steps": [["S", "A"]]}, "label 1: source must be"),
    ({"agent": 1, "kind": "whole", "source": 0, "copied_steps": None}, "label 1: each copied step"),
    ({"agent": 1, "kind": "whole", "source": 0, "copied_steps": []}, "label 1: .* a source needs copied steps"),
    ({"agent": 1, "kind": "whole", "source": 0, "copied_steps": [["A", "Z"]]}, "label 1: copied step .* is not a step"),
])
def test_a_later_labels_source_and_copied_steps_must_agree_with_its_walk(second, message):
    walks = [walk(0, ["S", "A", "G"]), walk(1, ["S", "A", "G"])]
    with pytest.raises(ports.PortError, match=message):
        score.planted_witnesses(walks, [label(0), second])


@pytest.mark.parametrize("bad, message", [
    ("steps", "steps must be a list"),
    ([3], "counted step 0 must be an object"),
    ([{"step": ["S"], "walks": 1, "routes": 1, "witnesses": 1}], "counted step 0 must be an object with a step"),
    ([{"step": "SA", "walks": 1, "routes": 1, "witnesses": 1}], "counted step 0 must be an object with a step"),
    ([{"step": ["S", chr(0xD800)], "walks": 1, "routes": 1, "witnesses": 1}], "counted step 0 must be an object"),
    ([{"step": ["S", "A"], "walks": 1, "routes": 1}], "counted step 0: witnesses must be a whole number"),
    ([{"step": ["S", "A"], "walks": -1, "routes": 1, "witnesses": 1}], "counted step 0: walks must be a whole number"),
    ([{"step": ["S", "A"], "walks": 1.5, "routes": 1, "witnesses": 1}], "counted step 0: walks must be a whole number"),
    ([{"step": ["S", "A"], "walks": True, "routes": 1, "witnesses": 1}], "counted step 0: walks must be a whole number"),
    ([{"step": ["S", "A"], "walks": 1, "routes": 1, "witnesses": 1}], "counted step 0: forced must be a whole number"),
    ([{"step": ["S", "A"], "walks": 1, "routes": 1, "witnesses": 1, "forced": -1}], "forced must be a whole number"),
    ([{"step": ["S", "A"], "walks": 1, "routes": 1, "witnesses": 1, "forced": True}], "forced must be a whole number"),
])
def test_malformed_counted_steps_are_refused_by_the_port(bad, message):
    with pytest.raises(ports.PortError, match=message):
        score.count_errors([walk(0, ["S", "A", "G"])], [label(0)], bad)


def test_one_label_per_walk():
    with pytest.raises(ports.PortError, match="one label per walk"):
        score.planted_witnesses([walk(0, ["S", "G"]), walk(1, ["S", "G"])], [label(0)])


def test_loop_erasure_is_shared_through_the_ports_module():
    assert count.loop_erase is ports.loop_erase
    assert ports.loop_erase(["S", "A", "R", "A", "G"]) == ["S", "A", "G"]


# --- the route half: later agents' outcomes by group (prediction (a)'s instrument) ---------------------------------

def later_walk(agent, stations, arrived=True, costs=None):
    return {"agent": agent, "stations": stations, "costs": costs or [1] * (len(stations) - 1),
            "arrived": stations[-1] if arrived else None}


def group(agent, name="routed", followed=True):
    return {"agent": agent, "group": name, "followed": followed}


def test_outcomes_give_both_groups_routed_first_with_counts_and_means():
    later = [later_walk(0, ["S", "A", "G"], costs=[1, 2]), later_walk(1, ["S", "A", "G"], costs=[1, 2]),
             later_walk(2, ["S", "B", "C", "G"], costs=[2, 2, 2]), later_walk(3, ["S", "B", "D"], arrived=False)]
    groups = [group(0), group(1), group(2, "holdout", False), group(3, "holdout", False)]
    assert score.route_outcomes(later, groups) == [
        {"group": "routed", "agents": 2, "followed": 2, "arrived": 2,
         "steps_arrived": 2.0, "cost_arrived": 3.0, "steps_all": 2.0},
        {"group": "holdout", "agents": 2, "followed": 0, "arrived": 1,
         "steps_arrived": 3.0, "cost_arrived": 6.0, "steps_all": 2.5},
    ]


def test_a_group_with_no_arrivals_has_no_means_over_arrivals_and_an_empty_group_has_none_at_all():
    later = [later_walk(0, ["S", "B", "D"], arrived=False)]
    routed, holdout = score.route_outcomes(later, [group(0, followed=False)])
    assert routed == {"group": "routed", "agents": 1, "followed": 0, "arrived": 0,
                      "steps_arrived": None, "cost_arrived": None, "steps_all": 2.0}
    assert holdout == {"group": "holdout", "agents": 0, "followed": 0, "arrived": 0,
                       "steps_arrived": None, "cost_arrived": None, "steps_all": None}


@pytest.mark.parametrize("seed", range(3))
def test_on_planted_worlds_routed_agents_that_followed_arrive_at_the_routes_cost(seed):
    from swarm import route
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.4)
    plan = {"agents": 40, "kinds": {"own": 1, "ignores": 1, "whole": 1, "partial": 1}, "shown": 3, "segment": 2}
    found = route.shortest(agents.run_swarm(table, plan, seed=seed)[0], table["start"])
    assert found["route"] is not None  # the control
    later, groups = agents.run_later(table, found, {"agents": 20, "holdout": 5}, seed=seed + 100)
    routed, holdout = score.route_outcomes(later, groups)
    assert routed["agents"] == routed["followed"] == routed["arrived"] == 15 and holdout["agents"] == 5
    assert routed["cost_arrived"] == found["cost"] and routed["steps_arrived"] == len(found["route"]) - 1


def test_the_routes_stage_reads_later_walks_and_groups_and_writes_outcomes():
    later = [later_walk(0, ["S", "A", "G"])]
    out = score.ROUTES.stage({"later": later, "groups": [group(0)]}, {})
    assert out == {"outcomes": score.route_outcomes(later, [group(0)])}
    assert score.ROUTES.PORTS == {"in": ("later", "groups"), "out": ("outcomes",)}
    with pytest.raises(ports.PortError, match="params: unknown x"):
        score.ROUTES.stage({"later": later, "groups": [group(0)]}, {"x": 1})


@pytest.mark.parametrize("groups, message", [
    ("groups", "groups must be a list"),
    ([], "one group per walk"),
    ([3], "group 0 must be an object"),
    ([{"agent": 1, "group": "routed", "followed": True}], "group 0: agent must be 0"),
    ([{"agent": 0, "group": "lost", "followed": False}], "group 0: group must be routed or holdout"),
    ([{"agent": 0, "group": "routed", "followed": 1}], "group 0: followed must be true or false"),
    ([{"agent": 0, "group": "holdout", "followed": True}], "group 0: a holdout agent never follows"),
])
def test_malformed_groups_are_refused_by_the_port(groups, message):
    with pytest.raises(ports.PortError, match=message):
        score.route_outcomes([later_walk(0, ["S", "G"])], groups)


def test_malformed_later_walks_are_refused_by_the_port():
    bad = [{"agent": 0, "stations": [], "costs": [], "arrived": None}]  # one walk for one group, so only the walk is bad
    with pytest.raises(ports.PortError, match="stations must be a non-empty list"):
        score.route_outcomes(bad, [group(0)])


def test_a_copied_step_that_survives_loop_erasure_twice_over_is_refused_not_guessed():
    # X -> Y taken, a back step to X, X -> Y again: one occurrence copied, which one survived is unknown from a set
    walks = [walk(0, ["S", "X", "Y", "G"]), walk(1, ["S", "X", "Y", "X", "Y", "G"])]
    labels = [label(0), label(1, "partial", 0, [("X", "Y")])]
    with pytest.raises(ports.PortError, match="label 1: copied step X -> Y occurs 2 times in walk 1"):
        score.planted_witnesses(walks, labels)


def test_a_copied_step_repeated_only_inside_an_erased_round_trip_is_fine():
    walks = [walk(0, ["S", "R", "S", "G"]), walk(1, ["S", "R", "S", "R", "S", "G"])]
    labels = [label(0), label(1, "partial", 0, [("S", "R")])]
    assert truth(walks, labels) == {("S", "G"): 2}  # S -> R is erased, so its occurrences never reach a count


@pytest.mark.parametrize("seed", range(4))
def test_the_registered_grids_worlds_never_meet_the_ambiguity(seed):
    for branching in (1, 5):
        table = world.graph_world(seed=100 + seed, depth=6, width=10, branching=branching, arrivals=2,
                                  round_trips=0.2)  # world seeds outside the registered 0 to 19
        kinds = {"own": 0.125, "ignores": 0.125, "whole": 0.375, "partial": 0.375}
        walks, _exposure, labels = agents.run_swarm(table, {"agents": 100, "kinds": kinds, "shown": 3, "segment": 2},
                                                    seed=2000 + seed)
        assert score.planted_witnesses(walks, labels)  # refuses if any counted copied step is ambiguous
