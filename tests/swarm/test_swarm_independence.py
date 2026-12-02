"""Prediction (b)'s analysis, as registered (docs/superpowers/specs/2026-12-02-swarm-preregistration.md, 3897289c):
settings held to the registered text, the bootstrap exactly as written, and verdicts on synthetic rows whose answers
are worked out by hand before the code runs.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

import pytest

from swarm import independence as ind
from swarm import ports, run

DOC = Path(__file__).resolve().parents[2] / "docs/superpowers/specs/2026-12-02-swarm-preregistration.md"
SETTINGS = ind.load_settings()
FAST = {**SETTINGS, "bootstrap": {**SETTINGS["bootstrap"], "resamples": 200}}  # grid logic only, not intervals


def registered_text():
    return re.sub(r"\s+", " ", DOC.read_text(encoding="utf-8"))


def listed(values):
    return ", ".join(map(str, values[:-1])) + f" or {values[-1]}"


# --- the settings are the registered grid ---------------------------------------------------------------------------

def test_the_settings_are_the_registered_grid():
    doc = registered_text()
    w, s, boot = SETTINGS["world"], SETTINGS["swarm"], SETTINGS["bootstrap"]
    count, runs = len(SETTINGS["branching"]) * len(SETTINGS["copy_rates"]), SETTINGS["runs"]
    for phrase in [
        f"{count} cells, {runs} runs each, {count * runs} runs:",
        f"World: `{w['form']}`, depth {w['depth']}, width {w['width']}, arrivals {w['arrivals']}, "
        f"round_trips {w['round_trips']}, back_steps {w['back_steps']}; branching {listed(SETTINGS['branching'])}.",
        f"Swarm: {s['agents']:,} agents, shown {s['shown']}, segment {s['segment']}; "
        f"copy rate c of {listed(SETTINGS['copy_rates'])}, as kinds own (1 - c)/2, ignores (1 - c)/2, whole c/2, "
        "partial c/2.",
        f"for run s = 0 to {runs - 1} of a cell, world seed s and swarm seed {SETTINGS['swarm_seed_offset']} + s.",
        f"each run under the watchdog at {SETTINGS['watchdog']['limit_mb'] // 1024} GB and "
        f"{SETTINGS['watchdog']['timeout_seconds']} s.",
        f"`random.Random({boot['seed']})` is made once and draws {boot['resamples']:,} resamples",
        f"95% interval is p = {boot['alpha'] / 2} and p = {1 - boot['alpha'] / 2}.",
        f"coverage 1 - {boot['alpha']}/{boot['intervals']}, over all {boot['intervals']} intervals",
        "which are the entries at indexes 7 and 9992",
    ]:
        assert phrase in doc, phrase
    assert boot["intervals"] == len(ind.COUNTERS) * count
    assert SETTINGS["registered"] == "3897289c"


def test_cells_come_in_the_tables_order_with_kinds_from_the_copy_rate():
    cells = ind.cells(SETTINGS)
    assert len(cells) == 16 and cells[:2] == [(1, 0), (1, 0.25)] and cells[-1] == (5, 0.75)
    assert ind.kinds(0.5) == {"own": 0.25, "ignores": 0.25, "whole": 0.25, "partial": 0.25}
    assert ind.kinds(0) == {"own": 0.5, "ignores": 0.5, "whole": 0, "partial": 0}


def test_a_runs_pipeline_is_the_registered_run_and_the_runner_accepts_it():
    pipeline = ind.pipeline(SETTINGS, 3, 0.75, 7)
    stages = run.check_pipeline(pipeline)
    assert [stage["module"] for stage in stages] == ["world", "swarm", "count", "score"]
    assert stages[0]["params"] == {"form": "graph", "seed": 7, "depth": 6, "width": 10, "branching": 3,
                                   "arrivals": 2, "round_trips": 0.2, "back_steps": 0}
    assert stages[1]["params"] == {"seed": 1007, "plan": {"agents": 1000, "kinds": ind.kinds(0.75), "shown": 3,
                                                          "segment": 2}}


# --- the bootstrap, exactly as written ------------------------------------------------------------------------------

def test_quantiles_are_the_registered_entries():
    values = list(range(10_000))
    assert [ind.quantile(values, p) for p in (0.025, 0.975, 0.05 / 64, 1 - 0.05 / 64)] == [250, 9750, 7, 9992]
    assert (ind.quantile(values, 0.0), ind.quantile(values, 1.0)) == (0, 9999)


def test_the_bootstrap_is_the_registered_procedure():
    d = {"walks": [0.1 * i for i in range(20)], "routes": [0.3 - 0.05 * i for i in range(20)]}
    rng, want = random.Random(0), {"walks": [], "routes": []}
    for _ in range(500):
        picks = rng.choices(range(20), k=20)
        for name, means in want.items():
            means.append(sum(d[name][i] for i in picks) / 20)
    assert ind.resample_means(d, 500, 0) == {name: sorted(means) for name, means in want.items()}


def rows_for(d_of, excluded=()):
    """Every run of every cell; D_walks and D_routes from d_of(branching, c, run); excluded {(b, c, run): reason}."""
    rows = []
    for branching, rate in ind.cells(SETTINGS):
        for number in range(SETTINGS["runs"]):
            reason = dict(excluded).get((branching, rate, number))
            if reason:
                rows.append({"branching": branching, "copy_rate": rate, "run": number, "excluded": reason, "mae": None})
                continue
            d_walks, d_routes = d_of(branching, rate, number)
            rows.append({"branching": branching, "copy_rate": rate, "run": number, "excluded": None,
                         "mae": {"walks": 1 + d_walks, "routes": 1 + d_routes, "witnesses": 1.0}})
    return rows


def test_both_counters_share_each_draw_and_each_cell_starts_its_own_generator():
    report = ind.analyze(rows_for(lambda b, c, s: (s % 7 / 8, s % 7 / 8)), FAST)
    first = report["cells"][0]["counters"]["walks"]
    for cell in report["cells"]:
        assert cell["counters"]["walks"] == cell["counters"]["routes"] == first


# --- verdicts with known answers -------------------------------------------------------------------------------------

def test_closer_than_both_counters_holds():
    cell = ind.analyze_cell({"walks": [1.0 + i / 64 for i in range(20)], "routes": [0.5] * 20}, SETTINGS)
    assert cell["verdict"] == "holds"
    assert cell["counters"]["routes"] == {"mean_d": 0.5, "ci95": [0.5, 0.5], "ci_corrected": [0.5, 0.5]}


@pytest.mark.parametrize("routes", [[(-1) ** i * 0.5 for i in range(20)], [0.0] * 20])
def test_closer_than_one_counter_while_the_other_straddles_or_touches_zero_is_undecided(routes):
    assert ind.analyze_cell({"walks": [1.0] * 20, "routes": routes}, SETTINGS)["verdict"] == "undecided"


def test_a_plain_counter_clearly_closer_fails():
    assert ind.analyze_cell({"walks": [1.0] * 20, "routes": [-0.5] * 20}, SETTINGS)["verdict"] == "fails"


def test_a_failure_at_95_percent_only_is_reported_as_such():
    # 19 runs at -1 and one at +5: a resample's mean is above 0 only when it draws the +5 run 4 times or more, which
    # happens with P(Bin(20, 1/20) >= 4) = 0.016: under 0.025, so the 95% interval lies below 0; over 0.05/64, so the
    # corrected interval does not.
    cell = ind.analyze_cell({"walks": [-1.0] * 19 + [5.0], "routes": [1.0] * 20}, SETTINGS)
    walks = cell["counters"]["walks"]
    assert walks["ci95"][1] < 0 <= walks["ci_corrected"][1] and walks["mean_d"] == -0.7
    assert cell["verdict"] == "fails at 95%, not after correction"


def test_mean_d_is_the_plain_counters_error_less_the_rules():
    rows = rows_for(lambda b, c, s: (0.75, -0.25))
    report = ind.analyze(rows, FAST)
    assert report["cells"][5]["counters"]["walks"]["mean_d"] == 0.75
    assert report["cells"][5]["counters"]["routes"]["mean_d"] == -0.25


# --- the headline and the two tested claims --------------------------------------------------------------------------

def test_the_predicted_pattern_holds_wherever_copying_is_planted_and_names_the_c0_failures():
    report = ind.analyze(rows_for(lambda b, c, s: (0.5, 0.25) if c else (-0.5, 0.25)), FAST)
    assert report["headline"] == {"holds": 12, "complete_copying": 12, "copying": 12}
    assert report["claims"] == {"holds_wherever_copying": True, "fails_in": [[b, 0] for b in (1, 2, 3, 5)]}


def test_an_excluded_run_makes_its_cell_incomplete_out_of_the_headline_and_blocks_the_conjunction():
    report = ind.analyze(rows_for(lambda b, c, s: (0.5, 0.25), {(3, 0.5, 4): "killed for memory"}), FAST)
    cell = next(x for x in report["cells"] if (x["branching"], x["copy_rate"]) == (3, 0.5))
    assert (cell["n"], cell["incomplete"], cell["verdict"]) == (19, True, "holds")
    assert cell["excluded"] == [{"run": 4, "reason": "killed for memory"}]
    assert report["headline"] == {"holds": 11, "complete_copying": 11, "copying": 12}
    assert report["claims"]["holds_wherever_copying"] is False


def test_an_incomplete_cell_enters_no_failure_claim():
    report = ind.analyze(rows_for(lambda b, c, s: (-0.5, 0.25), {(1, 0, 0): "no scored steps"}), FAST)
    assert report["cells"][0]["verdict"] == "fails" and report["cells"][0]["incomplete"]
    assert [1, 0] not in report["claims"]["fails_in"] and [2, 0] in report["claims"]["fails_in"]


def test_a_cell_with_every_run_excluded_has_no_intervals():
    gone = {(5, 0.75, s): "a stage refused" for s in range(20)}
    cell = ind.analyze(rows_for(lambda b, c, s: (0.5, 0.25), gone), FAST)["cells"][-1]
    assert (cell["n"], cell["counters"], cell["verdict"], cell["incomplete"]) == (0, None, "no runs", True)


# --- rows that are not the registered grid are refused ---------------------------------------------------------------

def good():
    return rows_for(lambda b, c, s: (0.5, 0.25))


def changed(index, **fields):
    rows = good()
    rows[index] = {**rows[index], **fields}
    return rows


def without(index, key):
    rows = good()
    rows[index] = {k: v for k, v in rows[index].items() if k != key}
    return rows


@pytest.mark.parametrize("rows, message", [
    ("rows", "rows must be a list"),
    (good()[1:], "cell branching 1, copy_rate 0: run 0 is missing"),
    (good() + good()[:1], "has run 0 twice"),
    ([3] + good(), "row 0 must be an object"),
    (changed(0, branching=4), "row 0: branching 4 and copy_rate 0 are not a cell of the grid"),
    (changed(0, branching=True), "not a cell of the grid"),
    (changed(0, branching=1.0), "not a cell of the grid"),
    (changed(0, copy_rate="0"), "not a cell of the grid"),
    (changed(0, copy_rate=False), "not a cell of the grid"),
    (changed(0, run=20), "row 0: run must be a whole number from 0 to 19"),
    (changed(0, run=-1), "run must be a whole number"),
    (changed(0, run=True), "run must be a whole number"),
    (changed(0, excluded=""), "row 0: excluded must be None or a reason"),
    (changed(0, excluded=chr(0xD800)), "excluded must be None or a reason"),
    (changed(0, excluded="killed"), "row 0: an excluded run carries no mae"),
    (changed(0, mae=None), "row 0: mae must be an object of walks, routes and witnesses"),
    (changed(0, mae={"walks": 1.0, "routes": 1.0}), "mae must be an object of walks, routes and witnesses"),
    (changed(0, mae={"walks": 1.0, "routes": 1.0, "witnesses": 1.0, "x": 1}), "mae must be an object"),
    (changed(0, mae={"walks": float("nan"), "routes": 1.0, "witnesses": 1.0}), "row 0: mae walks must be a finite"),
    (changed(0, mae={"walks": 1.0, "routes": float("inf"), "witnesses": 1.0}), "mae routes must be a finite"),
    (changed(0, mae={"walks": 1.0, "routes": 1.0, "witnesses": -0.5}), "mae witnesses must be a finite number from 0"),
    (changed(0, mae={"walks": 1e308, "routes": 1.0, "witnesses": 1.0}),
     "mae walks must be a finite number from 0 to 1000"),
    (changed(0, mae={"walks": 1000.5, "routes": 1.0, "witnesses": 1.0}),
     "mae walks must be a finite number from 0 to 1000"),
    (changed(0, mae={"walks": True, "routes": 1.0, "witnesses": 1.0}), "mae walks must be a finite"),
    (changed(0, mae={"walks": "1", "routes": 1.0, "witnesses": 1.0}), "mae walks must be a finite"),
    (changed(0, extra=1), "row 0: unknown extra"),
    (without(0, "excluded"), "row 0: missing excluded"),
])
def test_rows_that_are_not_the_registered_grid_are_refused(rows, message):
    # An error of a count of agents is at most the number of agents, so a larger MAE is no run of this grid
    with pytest.raises(ports.PortError, match=message):
        ind.analyze(rows, FAST)


def test_an_mae_at_either_end_of_its_range_is_accepted():
    rows = changed(0, mae={"walks": 1000, "routes": 0, "witnesses": 0.0})
    assert ind.analyze(rows, FAST)["cells"][0]["n"] == 20


# --- the report and the command line --------------------------------------------------------------------------------

def test_the_command_reads_rows_and_prints_the_whole_report(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(ind, "load_settings", lambda: FAST)
    path = tmp_path / "rows.jsonl"
    rows = rows_for(lambda b, c, s: (0.5, 0.25) if c else (-0.5, 0.25), {(2, 0.25, 3): "killed for memory"})
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    assert ind.main(["analyze", str(path), "--json", str(tmp_path / "report.json")]) == 0
    out = capsys.readouterr().out
    assert "registered at 3897289c" in out
    assert "(b) holds in 11 of the 11 complete copying cells (12 planted)" in out
    assert "Holds wherever copying is planted: no" in out
    assert "Fails, after correction, in: branching 1 c 0; branching 2 c 0; branching 3 c 0; branching 5 c 0" in out
    assert "branching 2 c 0.25 run 3: killed for memory" in out
    assert len([line for line in out.splitlines() if "incomplete" in line]) == 1
    assert json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["headline"]["holds"] == 11


def test_the_command_refuses_rows_off_the_grid_with_the_reason(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(ind, "load_settings", lambda: FAST)
    path = tmp_path / "rows.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in good()[1:]), encoding="utf-8")
    with pytest.raises(SystemExit):
        ind.main(["analyze", str(path)])
    assert "run 0 is missing" in capsys.readouterr().err
