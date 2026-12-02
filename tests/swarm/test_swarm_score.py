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
                                "errors": {"walks": 1, "routes": 0, "witnesses": -1}}


def test_the_summary_gives_each_counters_mean_absolute_error_bias_and_exact_share():
    rows = [{"step": ["S", "A"], "truth": 2, "errors": {"walks": 1, "routes": 0, "witnesses": -1}},
            {"step": ["A", "G"], "truth": 1, "errors": {"walks": 3, "routes": 0, "witnesses": 0}}]
    assert score.summarize(rows) == {
        "steps": 2,
        "walks": {"mean_abs": 2.0, "bias": 2.0, "exact": 0.0},
        "routes": {"mean_abs": 0.0, "bias": 0.0, "exact": 1.0},
        "witnesses": {"mean_abs": 0.5, "bias": -0.5, "exact": 0.5},
    }
    assert score.summarize([]) == {"steps": 0, "walks": None, "routes": None, "witnesses": None}


def test_the_counted_steps_and_the_truths_steps_must_be_the_same():
    walks = [walk(0, ["S", "A", "G"])]
    with pytest.raises(ports.PortError, match="not the steps"):
        score.count_errors(walks, [label(0)], [{"step": ["S", "A"], "walks": 1, "routes": 1, "witnesses": 1}])


@pytest.mark.parametrize("seed", range(4))
def test_on_planted_worlds_with_no_chance_and_all_copies_shown_the_witness_rule_is_exact(seed):
    table = world.graph_world(seed=seed, depth=5, width=5, branching=3, arrivals=2, round_trips=0.0)
    plan = {"agents": 40, "kinds": {"own": 1, "whole": 1}, "shown": 1, "segment": 2}
    walks, exposure, labels = agents.run_swarm(table, plan, seed=seed)
    rows = score.count_errors(walks, labels, count.count_steps(walks, exposure))
    assert any(r["errors"]["walks"] > 0 for r in rows)  # the control: copying happened and walks over-counts
    assert all(r["errors"]["witnesses"] == 0 for r in rows)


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
