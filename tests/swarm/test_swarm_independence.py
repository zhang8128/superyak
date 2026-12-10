"""The registered independence analyses: prediction (b) (docs/superpowers/specs/2026-12-02-swarm-preregistration.md,
3897289c) and forced finders (2026-12-02-swarm-forced-preregistration.md, 763c9457). Each one's settings are held to
its registered text; the bootstrap is exactly as written; verdicts are checked on synthetic rows whose answers are
worked out by hand before the code runs; and (b)'s committed rows still give its committed report, byte for byte.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

import pytest

from swarm import independence as ind
from swarm import ports, run, watchdog

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/superpowers/specs/2026-12-02-swarm-preregistration.md"
FORCED_DOC = ROOT / "docs/superpowers/specs/2026-12-02-swarm-forced-preregistration.md"
B_RESULTS = ROOT / "docs/superpowers/results/2026-12-02-swarm-b"
SETTINGS = ind.load_settings("b")
FORCED = ind.load_settings("forced")
FAST = {**SETTINGS, "bootstrap": {**SETTINGS["bootstrap"], "resamples": 200}}  # grid logic only, not intervals


def registered_text(doc=DOC):
    return re.sub(r"\s+", " ", doc.read_text(encoding="utf-8"))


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
    assert boot["intervals"] == len(SETTINGS["counters"]) * count
    assert SETTINGS["registered"] == "3897289c"
    assert SETTINGS["rule"] == "witnesses" and SETTINGS["counters"] == ["walks", "routes"]
    assert SETTINGS["world_seed_offset"] == 0
    assert ind.load_settings() == SETTINGS  # the default is (b), which the glue ceiling script reads
    assert "D_X = MAE(X) - MAE(witnesses)" in doc and "for each plain counter X (walks, routes)" in doc


def test_the_forced_settings_are_its_registered_grid():
    doc = registered_text(FORCED_DOC)
    w, s, boot = FORCED["world"], FORCED["swarm"], FORCED["bootstrap"]
    count, runs = len(FORCED["branching"]) * len(FORCED["copy_rates"]), FORCED["runs"]
    for phrase in [
        f"{count} cells, {runs} runs each, {count * runs} runs:",
        f"`{w['form']}`, depth {w['depth']}, width {w['width']}, arrivals {w['arrivals']}, "
        f"round_trips {w['round_trips']}, back_steps {w['back_steps']}; branching {listed(FORCED['branching'])}.",
        f"{s['agents']:,} agents, shown {s['shown']}, segment {s['segment']}; "
        f"copy rate c of {listed(FORCED['copy_rates'])}, split into kinds as in (b).",
        f"for run s = 0 to {runs - 1} of a cell, world seed {FORCED['world_seed_offset']} + s and swarm seed "
        f"{FORCED['swarm_seed_offset']} + s.",
        f"each run under the watchdog at {FORCED['watchdog']['limit_mb'] // 1024} GB and "
        f"{FORCED['watchdog']['timeout_seconds']} s",
        f"a fresh `random.Random({boot['seed']})`;",
        f"{boot['resamples']:,} resamples of the cell's n run indices",
        f"coverage 1 - {boot['alpha']}/{boot['intervals']}, over all {boot['intervals']} intervals: entries 7 and 9992",
        f"for each comparison counter X (`{FORCED['counters'][0]}`, `{FORCED['counters'][1]}`), "
        f"D_X = MAE(X) - MAE({FORCED['rule']})",
    ]:
        assert phrase in doc, phrase
    assert f"All 12 copying cells' D_{FORCED['claim_against'][0]} intervals lie above 0 at 95%." in doc
    assert FORCED["claim_against"] == ["witnesses"] and SETTINGS["claim_against"] == SETTINGS["counters"]
    assert boot == SETTINGS["bootstrap"]  # "The bootstrap is (b)'s exactly"
    assert boot["intervals"] == len(FORCED["counters"]) * count
    assert FORCED["registered"] == "763c9457" and FORCED["prediction"] == "forced"
    assert {key: FORCED[key] for key in ("world", "branching", "copy_rates", "runs", "swarm", "watchdog")} == {
        key: SETTINGS[key] for key in ("world", "branching", "copy_rates", "runs", "swarm", "watchdog")}


def test_b_reanalyzed_from_its_own_settings_gives_its_committed_report_exactly():
    rows = list(ports.read_jsonl(B_RESULTS / "rows.jsonl"))
    committed = json.loads((B_RESULTS / "report.json").read_text(encoding="utf-8"))
    assert ind.analyze(rows, SETTINGS) == committed


def test_a_forced_runs_pipeline_uses_the_fresh_seeds():
    stages = run.check_pipeline(ind.pipeline(FORCED, 3, 0.75, 7))
    assert stages[0]["params"]["seed"] == 407 and stages[1]["params"]["seed"] == 1407
    assert ind.pipeline(FORCED, 3, 0.75, 7)["name"] == "forced-branching3-c0.75-run7"


def test_under_the_forced_settings_d_is_each_comparison_counters_error_less_forced():
    rows = [{"branching": b, "copy_rate": c, "run": r, "excluded": None,
             "mae": {"witnesses": 2.0, "routes": 1.0 + r % 2, "forced": 0.5}}
            for b, c in ind.cells(FORCED) for r in range(FORCED["runs"])]
    report = ind.analyze(rows, {**FORCED, "bootstrap": {**FORCED["bootstrap"], "resamples": 200}})
    first = report["cells"][0]["counters"]
    assert first["witnesses"]["mean_d"] == 1.5 and first["routes"]["mean_d"] == 1.0
    assert report["headline"]["holds"] == 12 and report["claims"]["holds_wherever_copying"]
    walks_row = {**rows[0], "mae": {"walks": 0.0, "witnesses": 2.0, "routes": 1.0, "forced": 0.5}}
    with pytest.raises(ports.PortError, match="mae must be an object of witnesses, routes and forced"):
        ind.analyze([walks_row, *rows[1:]], FORCED)


def test_forceds_claim_1_is_against_the_witness_rule_alone():
    # Every cell: forced beats witnesses clearly (D 1.5). One copying cell: routes beats forced clearly (D -1).
    rows = [{"branching": b, "copy_rate": c, "run": r, "excluded": None,
             "mae": {"witnesses": 3.0 + r % 2, "routes": (0.5 if (b, c) == (3, 0.5) else 2.5) + r % 2,
                     "forced": 1.5 + r % 2}}
            for b, c in ind.cells(FORCED) for r in range(FORCED["runs"])]
    report = ind.analyze(rows, {**FORCED, "bootstrap": {**FORCED["bootstrap"], "resamples": 200}})
    assert report["headline"]["holds"] == 11  # the headline is against both counters, as registered
    assert report["claims"]["holds_wherever_copying"] is True  # Claim 1 is against witnesses only
    assert report["claims"]["fails_in"] == [[3, 0.5]]
    text = ind.format_report(report, FORCED)
    assert "Holds wherever copying is planted, against witnesses: yes." in text
    as_b = ind.analyze(rows, {**FORCED, "claim_against": ["witnesses", "routes"],
                              "bootstrap": {**FORCED["bootstrap"], "resamples": 200}})
    assert as_b["claims"]["holds_wherever_copying"] is False  # the control: (b)'s shape of claim fails here


def test_forceds_claim_1_fails_when_one_copying_cells_witnesses_interval_touches_zero():
    rows = [{"branching": b, "copy_rate": c, "run": r, "excluded": None,
             "mae": {"witnesses": (1.5 if (b, c) == (2, 0.25) else 3.0) + r % 2, "routes": 2.5 + r % 2,
                     "forced": 1.5 + r % 2}}
            for b, c in ind.cells(FORCED) for r in range(FORCED["runs"])]
    report = ind.analyze(rows, {**FORCED, "bootstrap": {**FORCED["bootstrap"], "resamples": 200}})
    touching = next(cell for cell in report["cells"] if (cell["branching"], cell["copy_rate"]) == (2, 0.25))
    assert touching["counters"]["witnesses"]["ci95"] == [0.0, 0.0]  # D is 0 in every run there
    assert report["claims"]["holds_wherever_copying"] is False


def test_a_forced_runs_row_carries_the_rule_and_the_comparison_counters():
    summary = {"steps": 9, **{name: {"mean_abs": float(i), "bias": 0.0, "exact": 1.0}
                              for i, name in enumerate(("walks", "routes", "witnesses", "forced"))}}
    assert ind.row_from_summary(FORCED, (1, 0.5), 2, summary)["mae"] == {"witnesses": 2.0, "routes": 1.0,
                                                                          "forced": 3.0}
    with pytest.raises(ports.PortError, match="the score summary has no forced"):
        ind.row_from_summary(FORCED, (1, 0.5), 2, {k: v for k, v in summary.items() if k != "forced"})


@pytest.mark.parametrize("name, message", [("c", "no registered settings named 'c'"),
                                           ("B", "no registered settings named 'B'"),
                                           ("b.json", "no registered settings named 'b.json'"),
                                           ("../preregistered/b", "no registered settings named '../preregistered/b'"),
                                           ("", "no registered settings named ''"),
                                           ("\ud800", "no registered settings named '\\ud800'"),
                                           (5, "no registered settings named 5"),
                                           (["b"], "no registered settings named ['b']")])
def test_only_registered_settings_load(name, message):
    with pytest.raises(ports.PortError, match=re.escape(message)):
        ind.load_settings(name)


def test_only_json_files_there_are_settings(tmp_path, monkeypatch):
    (tmp_path / "notes.txt").write_text("not settings\n", encoding="utf-8")
    (tmp_path / "good.json").write_text(json.dumps({**FORCED, "prediction": "good"}), encoding="utf-8")
    monkeypatch.setattr(ind, "PREREGISTERED", tmp_path)
    with pytest.raises(ports.PortError, match="no registered settings named 'notes'"):
        ind.load_settings("notes")
    assert ind.load_settings("good")["prediction"] == "good"  # the control: the same folder's settings load


def test_settings_must_declare_the_name_they_are_filed_under(tmp_path, monkeypatch):
    (tmp_path / "copy.json").write_text(json.dumps(FORCED), encoding="utf-8")
    monkeypatch.setattr(ind, "PREREGISTERED", tmp_path)
    with pytest.raises(ports.PortError, match="copy.json declares prediction 'forced', not 'copy'"):
        ind.load_settings("copy")


def test_settings_whose_rule_is_also_a_comparison_counter_are_refused(tmp_path, monkeypatch):
    bad = {**FORCED, "prediction": "bad", "counters": ["forced", "routes"], "claim_against": ["routes"]}
    (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    monkeypatch.setattr(ind, "PREREGISTERED", tmp_path)
    with pytest.raises(ports.PortError, match="the rule forced can't also be a comparison counter"):
        ind.load_settings("bad")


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
    monkeypatch.setattr(ind, "load_settings", lambda prediction="b": FAST)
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


def test_the_command_analyzes_the_forced_grid_from_its_own_settings(tmp_path, capsys):
    path = tmp_path / "rows.jsonl"
    rows = [{"branching": b, "copy_rate": c, "run": r, "excluded": None,
             "mae": {"witnesses": 2.0 + r % 3, "routes": 1.0 + r % 2, "forced": 0.5}}
            for b, c in ind.cells(FORCED) for r in range(FORCED["runs"])]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    assert ind.main(["analyze", str(path), "--prediction", "forced"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("Prediction (forced), registered at 763c9457. D = MAE(counter) - MAE(forced); above 0, "
                          "forced was closer.")
    assert "(forced) holds in 12 of the 12 complete copying cells (12 planted)." in out
    assert "branching 1 c 0 (n 20): witnesses +2.4500" in out and "; routes +1.0000" in out


def test_the_command_by_default_prints_bs_committed_report_byte_for_byte(capsys):
    assert ind.main(["analyze", str(B_RESULTS / "rows.jsonl")]) == 0
    assert capsys.readouterr().out == (B_RESULTS / "report.txt").read_text(encoding="utf-8")


def test_the_command_refuses_an_unregistered_prediction(tmp_path, capsys):
    with pytest.raises(SystemExit):
        ind.main(["analyze", str(tmp_path / "rows.jsonl"), "--prediction", "c"])
    assert "no registered settings named 'c'" in capsys.readouterr().err


def test_the_command_refuses_rows_off_the_grid_with_the_reason(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(ind, "load_settings", lambda prediction="b": FAST)
    path = tmp_path / "rows.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in good()[1:]), encoding="utf-8")
    with pytest.raises(SystemExit):
        ind.main(["analyze", str(path)])
    assert "run 0 is missing" in capsys.readouterr().err


# --- the run driver: each run's pipeline under the watchdog, one row per run, resumable -------------------------------

import shutil  # noqa: E402

TINY = {**SETTINGS, "branching": [2], "copy_rates": [0, 0.5], "runs": 1,
        "swarm": {**SETTINGS["swarm"], "agents": 12}, "watchdog": {"limit_mb": 2048, "timeout_seconds": 120}}


def in_process_summary(settings, cell, number, tmp_path):
    path = tmp_path / f"check-{cell[0]}-{cell[1]}-{number}.json"
    path.write_text(json.dumps(ind.pipeline(settings, *cell, number)), encoding="utf-8")
    run.run_pipeline(path, tmp_path / f"check-{cell[0]}-{cell[1]}-{number}")
    return next(ports.read_jsonl(tmp_path / f"check-{cell[0]}-{cell[1]}-{number}" / "summary.jsonl"))


def test_the_grid_runs_each_run_once_under_the_watchdog_and_its_rows_are_the_pipelines_own_numbers(tmp_path):
    rows = ind.run_grid(TINY, tmp_path / "grid")
    assert [(r["branching"], r["copy_rate"], r["run"]) for r in rows] == [(2, 0, 0), (2, 0.5, 0)]
    assert list(ports.read_jsonl(tmp_path / "grid" / "rows.jsonl")) == rows
    for row in rows:
        summary = in_process_summary(TINY, (row["branching"], row["copy_rate"]), row["run"], tmp_path)
        assert row["excluded"] is None and summary["steps"] > 0
        assert row["mae"] == {name: summary[name]["mean_abs"] for name in ("walks", "routes", "witnesses")}
    assert ind.analyze(rows, {**TINY, "bootstrap": FAST["bootstrap"]})["cells"][1]["n"] == 1
    kept = tmp_path / "grid" / "runs" / "b2-c0.5-run0"
    assert sorted(p.name for p in kept.iterdir()) == ["out", "pipeline.json", "run.log"]
    assert sorted(p.name for p in (kept / "out").iterdir()) == ["errors.jsonl", "summary.jsonl"]
    stamp = json.loads((tmp_path / "grid" / "run.json").read_text(encoding="utf-8"))
    assert stamp["settings"] == TINY and stamp["registered"] == "3897289c"
    import subprocess
    here = str(Path(ind.__file__).parent)
    head = subprocess.run(["git", "-C", here, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    changed = subprocess.run(["git", "-C", here, "status", "--porcelain", "--", "."], capture_output=True, text=True)
    assert re.fullmatch(r"[0-9a-f]{40}", head)  # the control: this test runs inside git
    assert (stamp["commit"], stamp["dirty"]) == (head, bool(changed.stdout.strip()))


def test_a_forced_grid_runs_on_its_fresh_seeds_and_resumes_with_its_own_counters(tmp_path, monkeypatch):
    tiny = {**FORCED, **{key: TINY[key] for key in ("branching", "copy_rates", "runs", "swarm", "watchdog")}}
    rows = ind.run_grid(tiny, tmp_path / "grid")
    for row in rows:
        summary = in_process_summary(tiny, (row["branching"], row["copy_rate"]), row["run"], tmp_path)
        assert row["excluded"] is None and summary["steps"] > 0
        assert row["mae"] == {name: summary[name]["mean_abs"] for name in ("witnesses", "routes", "forced")}
    pipeline = json.loads((tmp_path / "grid" / "runs" / "b2-c0.5-run0" / "pipeline.json").read_text("utf-8"))
    assert pipeline["name"] == "forced-branching2-c0.5-run0"  # the folder's b is branching; the name says which grid
    assert [stage["params"]["seed"] for stage in pipeline["stages"][:2]] == [400, 1400]
    calls = []
    monkeypatch.setattr(ind, "run_watched", lambda *a, **k: calls.append(a))
    assert ind.run_grid(tiny, tmp_path / "grid") == rows and calls == []  # resumed: every row read back, none rerun


MALFORMED = ("the rule and its words must be names, and the counters a list of distinct names that holds "
             "every counter the claim is against")


@pytest.mark.parametrize("change, message", [
    ({"rule": 5}, MALFORMED),
    ({"rule_words": ""}, MALFORMED),
    ({"counters": "routes"}, MALFORMED),
    ({"counters": []}, MALFORMED),
    ({"counters": ["routes", 3]}, MALFORMED),
    ({"counters": ["routes", "routes"]}, MALFORMED),
    ({"claim_against": []}, MALFORMED),
    ({"claim_against": "witnesses"}, MALFORMED),
    ({"claim_against": ["walks"]}, MALFORMED),
    ({"claim_against": {"witnesses": 1}}, MALFORMED),
])
def test_settings_whose_rule_or_counters_are_malformed_are_refused(tmp_path, monkeypatch, change, message):
    (tmp_path / "bad.json").write_text(json.dumps({**FORCED, "prediction": "bad", **change}), encoding="utf-8")
    monkeypatch.setattr(ind, "PREREGISTERED", tmp_path)
    with pytest.raises(ports.PortError, match=re.escape(f"bad: {message}")):
        ind.load_settings("bad")
    (tmp_path / "good.json").write_text(json.dumps({**FORCED, "prediction": "good"}), encoding="utf-8")  # control
    assert ind.load_settings("good") == {**FORCED, "prediction": "good"}


def test_an_interrupted_grid_resumes_where_it_stopped_and_redoes_a_half_written_run(tmp_path, monkeypatch):
    first = ind.run_grid(TINY, tmp_path / "grid")
    rows_path = tmp_path / "grid" / "rows.jsonl"
    rows_path.write_text(json.dumps(first[0]) + "\n", encoding="utf-8")  # the second run's row was never written
    (tmp_path / "grid" / "runs" / "b2-c0.5-run0" / "out" / "walks.jsonl").write_text("half\n", encoding="utf-8")
    calls = []
    real = ind.run_watched
    monkeypatch.setattr(ind, "run_watched", lambda *a, **k: calls.append(a) or real(*a, **k))
    assert ind.run_grid(TINY, tmp_path / "grid") == first
    assert len(calls) == 1 and list(ports.read_jsonl(rows_path)) == first


def test_a_run_the_watchdog_kills_for_time_is_an_excluded_row_with_the_reason(tmp_path):
    rows = ind.run_grid({**TINY, "watchdog": {"limit_mb": 2048, "timeout_seconds": 0.001}}, tmp_path / "grid")
    assert [r["excluded"] for r in rows] == ["killed by the watchdog for time"] * 2
    assert all(r["mae"] is None for r in rows)


def test_a_run_the_watchdog_kills_for_memory_is_an_excluded_row_with_the_reason(tmp_path, monkeypatch):
    # The kill itself is the watchdog's, with tests of its own; a 12-agent run can end before the first poll, so
    # here the watchdog's answer is given and the driver's reading of it is what is tested.
    from swarm.watchdog import MB, Watched
    seen = []
    monkeypatch.setattr(ind, "run_watched", lambda argv, **kw: seen.append(kw) or Watched(-9, 3 * MB, "memory", 0.2,
                                                                                         3 * MB, 0.1))
    rows = ind.run_grid(TINY, tmp_path / "grid")
    assert [r["excluded"] for r in rows] == ["killed by the watchdog for memory"] * 2
    assert seen[0]["limit_bytes"] == 2048 * MB and seen[0]["timeout"] == 120


def test_a_run_a_stage_refuses_is_an_excluded_row_with_the_refusal(tmp_path):
    rows = ind.run_grid({**TINY, "world": {**TINY["world"], "depth": 0}}, tmp_path / "grid")
    assert all(re.match(r"a stage refused: stage 0 \(world\): depth must be", r["excluded"]) for r in rows), rows
    assert all(len(r["excluded"]) <= 256 for r in rows)


def test_no_scored_steps_is_an_excluded_row():
    assert ind.row_from_summary(SETTINGS, (2, 0.5), 3, {"steps": 0, "walks": None, "routes": None,
                                                        "witnesses": None}) == {
        "branching": 2, "copy_rate": 0.5, "run": 3, "excluded": "no scored steps", "mae": None}


def test_a_failure_that_is_no_registered_exclusion_stops_the_grid_and_writes_no_row(tmp_path):
    with pytest.raises(ports.PortError, match="b2-c0-run0: the run ended with exit 1.*not a registered exclusion"):
        ind.run_grid(TINY, tmp_path / "grid", python=shutil.which("false"))
    assert (tmp_path / "grid" / "rows.jsonl").read_text(encoding="utf-8") == ""


def test_a_resumed_grid_must_be_the_same_run(tmp_path):
    ind.run_grid(TINY, tmp_path / "grid")
    with pytest.raises(ports.PortError, match="records other settings or code"):
        ind.run_grid({**TINY, "runs": 2}, tmp_path / "grid")


def test_a_rows_file_that_repeats_a_run_is_refused(tmp_path):
    rows = ind.run_grid(TINY, tmp_path / "grid")
    (tmp_path / "grid" / "rows.jsonl").write_text(json.dumps(rows[0]) + "\n" + json.dumps(rows[0]) + "\n",
                                                  encoding="utf-8")
    with pytest.raises(ports.PortError, match="row 1 repeats branching 2, copy_rate 0, run 0"):
        ind.run_grid(TINY, tmp_path / "grid")


def test_the_mac_refuses_the_registered_n_before_writing_anything(tmp_path, monkeypatch):
    monkeypatch.setattr(watchdog, "ON_MAC", True)
    with pytest.raises(ports.PortError, match="the Mac runs N of 100 or less"):
        ind.run_grid(SETTINGS, tmp_path / "grid")
    assert not (tmp_path / "grid").exists()


def test_the_run_command_runs_the_grid_and_says_how_to_analyze_it(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(ind, "load_settings", lambda prediction="b": TINY)
    assert ind.main(["run", str(tmp_path / "grid")]) == 0
    out = capsys.readouterr().out
    assert "2 rows (0 excluded)" in out
    assert f"python -m swarm.independence analyze {tmp_path / 'grid'}/rows.jsonl --prediction b" in out


def fake_python(tmp_path, code, said):
    script = tmp_path / f"fake-{code}.sh"
    script.write_text(f"#!/bin/sh\necho '{said}' >&2\nexit {code}\n", encoding="utf-8")
    script.chmod(0o755)
    return str(script)


@pytest.mark.parametrize("code, said", [(1, "swarm.run: stage 0 (world): looks like a refusal"),
                                        (2, "usage: something else entirely")])
def test_only_exit_2_with_the_runners_own_line_is_a_refusal(tmp_path, code, said):
    with pytest.raises(ports.PortError, match=f"the run ended with exit {code}"):
        ind.run_grid(TINY, tmp_path / "grid", python=fake_python(tmp_path, code, said))


def test_a_long_refusal_is_cut_to_a_reason_the_rows_accept(tmp_path):
    rows = ind.run_grid(TINY, tmp_path / "grid", python=fake_python(tmp_path, 2, "swarm.run: " + "x" * 400))
    assert [len(r["excluded"]) for r in rows] == [256, 256] and rows[0]["excluded"].startswith("a stage refused: x")
    ind.check_rows(rows, TINY)


@pytest.mark.parametrize("on_mac, agents", [(True, 100), (False, 1000)])
def test_the_mac_limit_is_100_agents_and_only_on_the_mac(tmp_path, monkeypatch, on_mac, agents):
    monkeypatch.setattr(watchdog, "ON_MAC", on_mac)
    monkeypatch.setattr(ind, "_one_run", lambda settings, cell, number, folder, python: ind._excluded(cell, number,
                                                                                                    "not run here"))
    rows = ind.run_grid({**TINY, "swarm": {**TINY["swarm"], "agents": agents}}, tmp_path / "grid")
    assert len(rows) == 2


def test_a_rows_file_holding_a_row_off_the_grid_is_refused_on_resume(tmp_path):
    rows = ind.run_grid(TINY, tmp_path / "grid")
    (tmp_path / "grid" / "rows.jsonl").write_text(json.dumps({**rows[0], "branching": 9}) + "\n", encoding="utf-8")
    with pytest.raises(ports.PortError, match="row 0: branching 9 and copy_rate 0 are not a cell of the grid"):
        ind.run_grid(TINY, tmp_path / "grid")


def test_the_code_record_names_the_commit_and_whether_the_folder_has_changes(tmp_path):
    import subprocess
    repo = tmp_path / "repo"
    repo.mkdir()
    git = ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.invalid"]
    subprocess.run([*git, "init", "-q"], check=True)
    (repo / "a.txt").write_text("one\n", encoding="utf-8")
    subprocess.run([*git, "add", "a.txt"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "one"], check=True)
    head = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    assert ind._code(repo) == {"commit": head, "dirty": False}
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    assert ind._code(repo) == {"commit": head, "dirty": True}
    outside = tmp_path / "outside"
    outside.mkdir()
    assert ind._code(outside) == {"commit": "unknown", "dirty": True}


# --- the secondary measures (reported, not decided on) -----------------------------------------------------------

def write_run(out, cell, number, errors):
    """A kept run's files as the grid leaves them: errors.jsonl, and summary.jsonl made from it by the score module."""
    from swarm import score
    rows = [{"step": ["s", str(i)], "truth": 5, "errors": {name: values[i] for name, values in errors.items()}}
            for i in range(len(errors["forced"]))]
    folder = out / "runs" / ind._run_name(cell, number) / "out"
    folder.mkdir(parents=True)
    (folder / "errors.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    (folder / "summary.jsonl").write_text(json.dumps(score.summarize(rows)) + "\n", encoding="utf-8")


SMALL = {**FORCED, "branching": [2], "copy_rates": [0.5], "runs": 3}


def small_grid(tmp_path):
    out = tmp_path / "grid"
    write_run(out, (2, 0.5), 0, {"walks": [0, 2, 1, 0], "routes": [-3, -1, -2, -4], "witnesses": [-2, -1, -3, -2],
                                 "forced": [1, 0, -2, 0]})
    write_run(out, (2, 0.5), 1, {"walks": [5, 3], "routes": [-1, -1], "witnesses": [-4, -2], "forced": [-1, -1]})
    mae = {"witnesses": 1.0, "routes": 1.0, "forced": 1.0}
    rows = [{"branching": 2, "copy_rate": 0.5, "run": 0, "excluded": None, "mae": mae},
            {"branching": 2, "copy_rate": 0.5, "run": 1, "excluded": None, "mae": mae},
            {"branching": 2, "copy_rate": 0.5, "run": 2, "excluded": "killed by the watchdog for time", "mae": None}]
    (out / "rows.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return out


def test_secondary_measures_are_each_cells_mean_of_its_kept_runs_values(tmp_path):
    # Run 0: bias walks 0.75, routes -2.5, witnesses -2, forced -0.25; exact walks and forced 0.5; forced above on 1/4.
    # Run 1: bias walks 4, routes -1, witnesses -3, forced -1; nothing exact; forced above on none. Run 2 is excluded.
    [cell] = ind.secondary(small_grid(tmp_path), SMALL)
    assert (cell["branching"], cell["copy_rate"], cell["n"], cell["steps"]) == (2, 0.5, 2, 3.0)
    assert {name: c["bias"] for name, c in cell["counters"].items()} == {
        "walks": 2.375, "routes": -1.75, "witnesses": -2.5, "forced": -0.625}
    assert {name: c["exact"] for name, c in cell["counters"].items()} == {
        "walks": 0.25, "routes": 0.0, "witnesses": 0.0, "forced": 0.25}
    assert cell["above"] == 0.125
    assert (cell["closes"], cell["closes_share"]) == (1.875, 0.75)  # -0.625 - (-2.5), over the rule's 2.5


def test_secondary_measures_print_one_line_per_cell(tmp_path):
    text = ind.format_secondary(ind.secondary(small_grid(tmp_path), SMALL), SMALL)
    assert text.splitlines()[1] == (
        "branching 2 c 0.5 (n 2, steps 3.0): bias walks +2.375, routes -1.750, witnesses -2.500, forced -0.625 | "
        "exact walks 0.250, routes 0.000, witnesses 0.000, forced 0.250 | forced above the truth on 0.125 of steps | "
        "forced - witnesses +1.875, closing 0.750 of witnesses's undercount")
    assert text.startswith("Secondary measures (forced), reported and not decided on.")


@pytest.mark.parametrize("witnesses", [1, 0])
def test_where_the_first_counter_does_not_undercount_no_share_closed_is_claimed(tmp_path, witnesses):
    out = tmp_path / "grid"
    write_run(out, (2, 0.5), 0, {"walks": [1], "routes": [0], "witnesses": [witnesses], "forced": [2]})
    row = {"branching": 2, "copy_rate": 0.5, "run": 0, "excluded": None,
           "mae": {"witnesses": float(witnesses), "routes": 0.0, "forced": 2.0}}
    (out / "rows.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    [cell] = ind.secondary(out, {**SMALL, "runs": 1})
    assert (cell["closes"], cell["closes_share"]) == (2.0 - witnesses, None)
    assert f"forced - witnesses +{2 - witnesses:.3f}, closing n/a (no undercount)" in ind.format_secondary([cell],
                                                                                                         SMALL)


def test_a_cell_with_every_run_excluded_has_no_secondary_measures(tmp_path):
    out = tmp_path / "grid"
    out.mkdir()
    row = {"branching": 2, "copy_rate": 0.5, "run": 0, "excluded": "no scored steps", "mae": None}
    (out / "rows.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    [cell] = ind.secondary(out, {**SMALL, "runs": 1})
    assert cell == {"branching": 2, "copy_rate": 0.5, "n": 0, "steps": None, "counters": None, "above": None,
                    "closes": None, "closes_share": None}
    assert ind.format_secondary([cell], SMALL).splitlines()[1] == "branching 2 c 0.5 (n 0): no kept runs"


def test_a_kept_run_whose_files_are_missing_or_disagree_is_refused(tmp_path):
    out = small_grid(tmp_path)
    errors = out / "runs" / "b2-c0.5-run1" / "out" / "errors.jsonl"
    errors.write_text(errors.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    with pytest.raises(ports.PortError, match="b2-c0.5-run1/out: the summary counts 2 steps but errors.jsonl holds 1"):
        ind.secondary(out, SMALL)
    errors.write_text("", encoding="utf-8")
    with pytest.raises(ports.PortError, match="b2-c0.5-run1/out: a kept run with no scored steps"):
        ind.secondary(out, SMALL)
    errors.unlink()
    with pytest.raises(ports.PortError, match="b2-c0.5-run1/out: no summary.jsonl or errors.jsonl to read"):
        ind.secondary(out, SMALL)
    (out / "runs" / "b2-c0.5-run0" / "out" / "summary.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(ports.PortError, match="b2-c0.5-run0/out: no summary.jsonl or errors.jsonl to read"):
        ind.secondary(out, SMALL)


def test_secondary_measures_of_a_real_forced_grid_are_its_own_files_numbers(tmp_path):
    tiny = {**FORCED, **{key: TINY[key] for key in ("branching", "copy_rates", "runs", "swarm", "watchdog")}}
    out = tmp_path / "grid"
    ind.run_grid(tiny, out)
    for cell in ind.secondary(out, tiny):
        folder = out / "runs" / ind._run_name((cell["branching"], cell["copy_rate"]), 0) / "out"
        summary = next(ports.read_jsonl(folder / "summary.jsonl"))
        errors = list(ports.read_jsonl(folder / "errors.jsonl"))
        assert cell["n"] == 1 and cell["steps"] == summary["steps"] == len(errors) > 0
        assert all(cell["counters"][name]["bias"] == summary[name]["bias"] for name in ("walks", "routes",
                                                                                         "witnesses", "forced"))
        assert cell["above"] == sum(row["errors"]["forced"] > 0 for row in errors) / len(errors)


def test_the_secondary_command_prints_the_measures(tmp_path, capsys):
    out = small_grid(tmp_path)
    (tmp_path / "small.json").write_text(json.dumps({**SMALL, "prediction": "small"}), encoding="utf-8")
    import unittest.mock
    with unittest.mock.patch.object(ind, "PREREGISTERED", tmp_path):
        assert ind.main(["secondary", str(out), "--prediction", "small"]) == 0
    assert "forced above the truth on 0.125 of steps" in capsys.readouterr().out
