"""The registered independence grids and their analysis: prediction (b), and forced finders.

    python -m swarm.independence run OUT_DIR [--prediction b|forced]          (on the Pi: the registered N)
    python -m swarm.independence analyze ROWS.jsonl [--prediction b|forced] [--json REPORT.json]
    python -m swarm.independence secondary OUT_DIR [--prediction b|forced]   (reported, not decided on)

Each grid's settings are swarm/preregistered/<prediction>.json, which a test holds to its registered text:
- (b): docs/superpowers/specs/2026-12-02-swarm-preregistration.md (3897289c). Rule `witnesses`, against walks and
  routes.
- forced: docs/superpowers/specs/2026-12-02-swarm-forced-preregistration.md (763c9457). Rule `forced`, against
  witnesses and routes, on fresh seeds.

The settings name the rule under test, the comparison counters and the seed offsets; the code is one for both. It was
written after each registration, is tested on synthetic rows whose answers are worked out by hand, and is committed
before that grid's run. Reanalyzing (b)'s committed rows from its settings gives its committed report exactly.

A row is one run: {branching, copy_rate, run, excluded, mae}. `excluded` is None, or the reason the run was left out
(no scored steps, killed by the watchdog, refused by a stage), and then `mae` is None. Otherwise `mae` holds each
counter's mean absolute error over the run's scored steps (the score stage's summary). D_X = MAE(X) - MAE(rule), so
D above 0 means the rule under test was closer to the planted truth than comparison counter X.

Two readings of the registered text, fixed here before any run:
- "Per cell, in the table's order, random.Random(0) is made once": a fresh random.Random(0) for each cell, as the
  reviewer read it, so no cell's interval depends on the cells before it. A resample is rng.choices(range(n), k=n)
  over the cell's kept runs, in run order.
- An incomplete cell is shown with its verdict but enters neither tested claim. It is out of the headline; the
  conjunction can't be claimed while any copying cell is incomplete; and a failure is claimed only in a complete
  cell.

`run` runs each run's pipeline in a process of its own under the watchdog (`python -m swarm.run`, from the
repository's root) and appends its row to OUT_DIR/rows.jsonl as soon as it ends, so an interrupted grid resumes where
it stopped; a run whose row was never written is run again from nothing. Each run keeps its pipeline, its log, and
its summary and per-step errors (the secondary measures come from these); the rest is deterministic and deleted.
Only the three registered exclusions become rows: no scored steps, a watchdog kill, a stage's refusal (`swarm.run`
exits 2 and says so). Any other failure is a fault, not data: the grid stops, with no row for that run. OUT_DIR/
run.json records the settings and the code (commit, and whether the swarm package had uncommitted changes); a
resumed grid must match it.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from swarm import score
from swarm.ports import PortError, _is_text, _is_whole, read_jsonl, show
from swarm.watchdog import MB, run_watched

PREREGISTERED = Path(__file__).resolve().parent / "preregistered"
ROW_KEYS = ("branching", "copy_rate", "run", "excluded", "mae")
ON_MAC = sys.platform == "darwin"
MAX_AGENTS_ON_MAC = 100
KEPT = ("errors.jsonl", "summary.jsonl")
MAX_REASON = 256


def load_settings(prediction: str = "b") -> dict:
    """A registered grid's settings, by its name: swarm/preregistered/<prediction>.json, the name matched exactly
    against the files there (a Mac's file system ignores case; the Pi's doesn't) and declared by the file itself."""
    registered = {path.stem: path for path in PREREGISTERED.glob("*.json")}
    if not isinstance(prediction, str) or prediction not in registered:
        raise PortError(f"no registered settings named {show(prediction)}")
    path = registered[prediction]
    settings = json.loads(path.read_text(encoding="utf-8"))
    if settings.get("prediction") != prediction:
        raise PortError(f"{path.name} declares prediction {show(settings.get('prediction'))}, not {show(prediction)}")
    rule, counters = settings["rule"], settings["counters"]
    names = isinstance(counters, list) and counters and all(map(_is_text, counters)) \
        and len(set(counters)) == len(counters)
    against = settings["claim_against"]
    claim = isinstance(against, list) and against and all(name in counters for name in against) if names else False
    if not (_is_text(rule) and _is_text(settings["rule_words"]) and names and claim):
        raise PortError(f"{prediction}: the rule and its words must be names, and the counters a list of distinct "
                        "names that holds every counter the claim is against")
    if rule in counters:
        raise PortError(f"{prediction}: the rule {rule} can't also be a comparison counter")
    return settings


def cells(settings: dict) -> list[tuple[int, float]]:
    """The grid's cells in the table's order: branching by row, copy rate by column."""
    return [(branching, rate) for branching in settings["branching"] for rate in settings["copy_rates"]]


def kinds(copy_rate: float) -> dict[str, float]:
    """The swarm's kinds at copy rate c: own (1 - c)/2, ignores (1 - c)/2, whole c/2, partial c/2."""
    return {"own": (1 - copy_rate) / 2, "ignores": (1 - copy_rate) / 2, "whole": copy_rate / 2,
            "partial": copy_rate / 2}


def pipeline(settings: dict, branching: int, copy_rate: float, run: int) -> dict:
    """One run's pipeline: world seed offset + `run`, swarm seed offset + `run`; world, swarm, count and score."""
    swarm = settings["swarm"]
    plan = {"agents": swarm["agents"], "kinds": kinds(copy_rate), "shown": swarm["shown"], "segment": swarm["segment"]}
    name = f"{settings['prediction']}-branching{branching}-c{copy_rate}-run{run}"
    return {"kind": "swarm.pipeline", "version": 1, "name": name, "stages": [
        {"module": "world", "params": {**settings["world"], "seed": settings["world_seed_offset"] + run,
                                       "branching": branching},
         "out": {"world": "world.jsonl"}},
        {"module": "swarm", "in": {"world": "world.jsonl"},
         "params": {"plan": plan, "seed": settings["swarm_seed_offset"] + run},
         "out": {"walks": "walks.jsonl", "exposure": "exposure.jsonl", "labels": "labels.jsonl"}},
        {"module": "count", "in": {"walks": "walks.jsonl", "exposure": "exposure.jsonl"},
         "out": {"steps": "steps.jsonl"}},
        {"module": "score", "in": {"walks": "walks.jsonl", "labels": "labels.jsonl", "steps": "steps.jsonl"},
         "out": {"errors": "errors.jsonl", "summary": "summary.jsonl"}},
    ]}


def quantile(ordered: list[float], p: float) -> float:
    """The p-quantile of sorted values: the entry at index min(len - 1, floor(p * len))."""
    return ordered[min(len(ordered) - 1, math.floor(p * len(ordered)))]


def resample_means(d: dict[str, list[float]], resamples: int, seed: int) -> dict[str, list[float]]:
    """Each counter's sorted resampled means of D; one draw of run indices per resample serves every counter."""
    n = len(next(iter(d.values())))
    rng = random.Random(seed)
    means: dict[str, list[float]] = {name: [] for name in d}
    for _ in range(resamples):
        picks = rng.choices(range(n), k=n)
        for name, values in d.items():
            means[name].append(sum(values[i] for i in picks) / n)
    return {name: sorted(values) for name, values in means.items()}


def analyze_cell(d: dict[str, list[float]], settings: dict) -> dict:
    """One cell from its runs' D per comparison counter: n, each counter's mean D and two intervals, the verdict."""
    names = settings["counters"]
    n = len(d[names[0]])
    if n == 0:
        return {"n": 0, "counters": None, "verdict": "no runs"}
    boot = settings["bootstrap"]
    alpha, corrected = boot["alpha"], boot["alpha"] / boot["intervals"]
    means = resample_means({name: d[name] for name in names}, boot["resamples"], boot["seed"])
    counters = {name: {"mean_d": sum(d[name]) / n,
                       "ci95": [quantile(means[name], alpha / 2), quantile(means[name], 1 - alpha / 2)],
                       "ci_corrected": [quantile(means[name], corrected / 2), quantile(means[name], 1 - corrected / 2)]}
                for name in names}
    if all(counters[name]["ci95"][0] > 0 for name in names):
        verdict = "holds"
    elif any(counters[name]["ci_corrected"][1] < 0 for name in names):
        verdict = "fails"
    elif any(counters[name]["ci95"][1] < 0 for name in names):
        verdict = "fails at 95%, not after correction"
    else:
        verdict = "undecided"
    return {"n": n, "counters": counters, "verdict": verdict}


def _error(value: Any, agents: int) -> bool:
    # A counter's error on a step is a count less a count, each at most the number of agents, so its mean is too.
    # The bound also refuses NaN (no comparison holds) and infinity.
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= agents


def _cell_of(row: dict, grid: list[tuple[int, float]]) -> tuple[int, float] | None:
    branching, rate = row["branching"], row["copy_rate"]
    if not _is_whole(branching) or isinstance(rate, bool) or not isinstance(rate, (int, float)):
        return None
    return (branching, rate) if (branching, rate) in grid else None


def _check_row(index: int, row: Any, grid: list[tuple[int, float]], runs: int, agents: int,
               names: tuple[str, ...]) -> tuple[tuple, int]:
    """The row's cell (as the grid names it) and run number, if the row is well formed; else raise."""
    if not isinstance(row, dict):
        raise PortError(f"row {index} must be an object")
    for key in ROW_KEYS:
        if key not in row:
            raise PortError(f"row {index}: missing {key}")
    unknown = sorted(str(key) for key in row if key not in ROW_KEYS)
    if unknown:
        raise PortError(f"row {index}: unknown {', '.join(unknown)}")
    cell = _cell_of(row, grid)
    if cell is None:
        raise PortError(f"row {index}: branching {show(row['branching'])} and copy_rate {show(row['copy_rate'])} "
                        "are not a cell of the grid")
    number = row["run"]
    if not _is_whole(number) or not 0 <= number < runs:
        raise PortError(f"row {index}: run must be a whole number from 0 to {runs - 1}, got {show(number)}")
    if row["excluded"] is not None and not _is_text(row["excluded"]):
        raise PortError(f"row {index}: excluded must be None or a reason of 1 to 256 characters")
    mae = row["mae"]
    if row["excluded"] is not None:
        if mae is not None:
            raise PortError(f"row {index}: an excluded run carries no mae")
    else:
        if not isinstance(mae, dict) or set(mae) != set(names):
            raise PortError(f"row {index}: mae must be an object of {', '.join(names[:-1])} and {names[-1]}")
        for name in names:
            if not _error(mae[name], agents):
                raise PortError(f"row {index}: mae {name} must be a finite number from 0 to {agents}, "
                                f"got {show(mae[name])}")
    return cell, number


def check_rows(rows: Any, settings: dict) -> dict[tuple[int, float], list[dict]]:
    """Each cell's rows in run order, if the rows are every run of the registered grid exactly once; else raise."""
    if not isinstance(rows, list):
        raise PortError("rows must be a list of runs")
    grid, runs, agents = cells(settings), settings["runs"], settings["swarm"]["agents"]
    names = (*settings["counters"], settings["rule"])
    by_cell: dict[tuple[int, float], dict[int, dict]] = {cell: {} for cell in grid}
    for index, row in enumerate(rows):
        cell, number = _check_row(index, row, grid, runs, agents, names)
        if number in by_cell[cell]:
            raise PortError(f"row {index}: cell branching {cell[0]}, copy_rate {cell[1]} has run {number} twice")
        by_cell[cell][number] = row
    for (branching, rate), found in by_cell.items():
        for number in range(runs):
            if number not in found:
                raise PortError(f"cell branching {branching}, copy_rate {rate}: run {number} is missing")
    return {cell: [found[number] for number in range(runs)] for cell, found in by_cell.items()}


def analyze(rows: Any, settings: dict) -> dict:
    """The registered analysis: every cell, the headline, and the two tested claims."""
    by_cell = check_rows(rows, settings)
    report_cells = []
    for branching, rate in cells(settings):
        runs = by_cell[(branching, rate)]
        kept = [row for row in runs if row["excluded"] is None]
        rule = settings["rule"]
        result = analyze_cell({name: [row["mae"][name] - row["mae"][rule] for row in kept]
                               for name in settings["counters"]}, settings)
        report_cells.append({"branching": branching, "copy_rate": rate, "n": result["n"],
                             "incomplete": len(kept) < settings["runs"],
                             "excluded": [{"run": row["run"], "reason": row["excluded"]}
                                          for row in runs if row["excluded"] is not None],
                             "counters": result["counters"], "verdict": result["verdict"]})
    copying = [cell for cell in report_cells if cell["copy_rate"] > 0]
    complete = [cell for cell in copying if not cell["incomplete"]]
    against = settings["claim_against"]  # (b): both counters, as its verdict; forced: witnesses only (its Claim 1)

    def claimed(cell: dict) -> bool:  # called only when every copying cell is complete, so has intervals
        return all(cell["counters"][name]["ci95"][0] > 0 for name in against)

    return {"registered": settings["registered"], "cells": report_cells,
            "headline": {"holds": sum(cell["verdict"] == "holds" for cell in complete),
                         "complete_copying": len(complete), "copying": len(copying)},
            "claims": {"holds_wherever_copying": len(complete) == len(copying) and all(map(claimed, copying)),
                       "fails_in": [[cell["branching"], cell["copy_rate"]] for cell in report_cells
                                    if not cell["incomplete"] and cell["verdict"] == "fails"]}}


# --- the run driver ---------------------------------------------------------------------------------------------------

def row_from_summary(settings: dict, cell: tuple[int, float], number: int, summary: dict) -> dict:
    """A run's row from its score summary: excluded as "no scored steps" when it scored none."""
    row = {"branching": cell[0], "copy_rate": cell[1], "run": number}
    if summary["steps"] == 0:
        return {**row, "excluded": "no scored steps", "mae": None}
    names = (*settings["counters"], settings["rule"])
    for name in names:
        if name not in summary:
            raise PortError(f"the score summary has no {name}")
    return {**row, "excluded": None, "mae": {name: summary[name]["mean_abs"] for name in names}}


def _excluded(cell: tuple[int, float], number: int, reason: str) -> dict:
    return {"branching": cell[0], "copy_rate": cell[1], "run": number, "excluded": reason[:MAX_REASON], "mae": None}


def _code(here: Path | None = None) -> dict:
    """The commit a folder (the swarm package) is at, and whether it has uncommitted changes; "unknown" outside git."""
    here = here or Path(__file__).resolve().parent
    try:
        head = subprocess.run(["git", "-C", str(here), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=30)
        status = subprocess.run(["git", "-C", str(here), "status", "--porcelain", "--", "."], capture_output=True,
                                text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return {"commit": "unknown", "dirty": True}
    if head.returncode != 0 or status.returncode != 0:
        return {"commit": "unknown", "dirty": True}
    return {"commit": head.stdout.strip(), "dirty": bool(status.stdout.strip())}


def _run_name(cell: tuple[int, float], number: int) -> str:
    return f"b{cell[0]}-c{cell[1]}-run{number}"


def _one_run(settings: dict, cell: tuple[int, float], number: int, folder: Path, python: str) -> dict:
    if folder.exists():
        shutil.rmtree(folder)  # a run that ended before its row was written: run it again from nothing
    folder.mkdir(parents=True)
    plan = folder / "pipeline.json"
    plan.write_text(json.dumps(pipeline(settings, *cell, number)), encoding="utf-8")
    log, out = folder / "run.log", folder / "out"
    watchdog = settings["watchdog"]
    result = run_watched([python, "-m", "swarm.run", str(plan), str(out)], limit_bytes=watchdog["limit_mb"] * MB,
                         timeout=watchdog["timeout_seconds"], output=log)
    if result.killed:
        return _excluded(cell, number, f"killed by the watchdog for {result.killed}")
    if result.returncode != 0:
        said = (log.read_text(encoding="utf-8", errors="replace").strip().splitlines() or [""])[-1]
        if result.returncode == 2 and said.startswith("swarm.run: "):
            return _excluded(cell, number, "a stage refused: " + said[len("swarm.run: "):])
        raise PortError(f"{folder.name}: the run ended with exit {result.returncode} ({said or 'no output'}); that is "
                        "not a registered exclusion, so the grid stops: fix it and run again to resume")
    summary = next(read_jsonl(out / "summary.jsonl"))
    for path in out.iterdir():
        if path.name not in KEPT:
            path.unlink()
    return row_from_summary(settings, cell, number, summary)


def run_grid(settings: dict, out_dir: str | Path, *, python: str | None = None) -> list[dict]:
    """Run each run of the grid that OUT_DIR/rows.jsonl doesn't hold yet, appending its row; return every row."""
    agents = settings["swarm"]["agents"]
    if ON_MAC and agents > MAX_AGENTS_ON_MAC:
        raise PortError(f"the Mac runs N of {MAX_AGENTS_ON_MAC} or less (spec, memory); run N={agents} on the Pi")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp, rows_path = out / "run.json", out / "rows.jsonl"
    provenance = {"registered": settings["registered"], "settings": settings, **_code()}
    if stamp.exists():
        if json.loads(stamp.read_text(encoding="utf-8")) != provenance:
            raise PortError(f"{stamp} records other settings or code; a resumed grid must be the same run")
    else:
        stamp.write_text(json.dumps(provenance, indent=1) + "\n", encoding="utf-8")
    rows = list(read_jsonl(rows_path)) if rows_path.exists() else []
    grid, runs = cells(settings), settings["runs"]
    done: set[tuple[tuple, int]] = set()
    for index, row in enumerate(rows):
        key = _check_row(index, row, grid, runs, agents, (*settings["counters"], settings["rule"]))
        if key in done:
            raise PortError(f"{rows_path}: row {index} repeats branching {key[0][0]}, copy_rate {key[0][1]}, "
                            f"run {key[1]}")
        done.add(key)
    with open(rows_path, "a", encoding="utf-8") as sink:
        for cell in grid:
            for number in range(runs):
                if (cell, number) in done:
                    continue
                folder = out / "runs" / _run_name(cell, number)
                row = _one_run(settings, cell, number, folder, python or sys.executable)
                sink.write(json.dumps(row) + "\n")
                sink.flush()
                rows.append(row)
    return rows


# --- the secondary measures (reported, not decided on) ---------------------------------------------------------------

def secondary(out_dir: str | Path, settings: dict) -> list[dict]:
    """Per cell, the mean over its kept runs of each run's own value: every score counter's bias and exact share (from
    the run's summary); the share of its scored steps where the rule counts above the truth (from its errors); and the
    rule's bias less the first comparison counter's, with the share of that counter's undercount it closes when that
    counter undercounts. Fixed before the forced grid ran (its registration's "Secondary")."""
    out = Path(out_dir)
    rule, first = settings["rule"], settings["counters"][0]
    report = []
    for cell, rows in check_rows(list(read_jsonl(out / "rows.jsonl")), settings).items():
        runs = []
        for row in rows:
            if row["excluded"] is not None:
                continue
            folder = out / "runs" / _run_name(cell, row["run"]) / "out"
            try:
                summary = next(read_jsonl(folder / "summary.jsonl"))
                errors = list(read_jsonl(folder / "errors.jsonl"))
            except (OSError, StopIteration) as error:
                raise PortError(f"{folder}: no summary.jsonl or errors.jsonl to read ({error})") from error
            if not errors:
                raise PortError(f"{folder}: a kept run with no scored steps")
            if summary["steps"] != len(errors):
                raise PortError(f"{folder}: the summary counts {summary['steps']} steps but errors.jsonl holds "
                                f"{len(errors)}")
            runs.append((summary, sum(row["errors"][rule] > 0 for row in errors) / len(errors)))
        n = len(runs)
        result = {"branching": cell[0], "copy_rate": cell[1], "n": n, "steps": None, "counters": None, "above": None,
                  "closes": None, "closes_share": None}
        if n:
            def mean(values: list[float]) -> float:
                return sum(values) / n
            counters = {name: {"bias": mean([summary[name]["bias"] for summary, _ in runs]),
                               "exact": mean([summary[name]["exact"] for summary, _ in runs])}
                        for name in score.COUNTERS}
            closes = counters[rule]["bias"] - counters[first]["bias"]
            result.update(steps=mean([summary["steps"] for summary, _ in runs]), counters=counters,
                          above=mean([above for _, above in runs]), closes=closes,
                          closes_share=closes / -counters[first]["bias"] if counters[first]["bias"] < 0 else None)
        report.append(result)
    return report


def format_secondary(cells: list[dict], settings: dict) -> str:
    """The secondary measures as text, one line per cell."""
    rule, first = settings["rule"], settings["counters"][0]
    lines = [f"Secondary measures ({settings['prediction']}), reported and not decided on. Per cell, the mean over its "
             "kept runs of each run's value: each counter's bias (its count less the truth) and exact share; the share "
             f"of scored steps where {rule} counts above the truth; {rule} less {first}, and the share of {first}'s "
             "undercount that closes."]
    for cell in cells:
        where = f"branching {cell['branching']} c {cell['copy_rate']} (n {cell['n']}"
        if not cell["n"]:
            lines.append(f"{where}): no kept runs")
            continue
        bias = ", ".join(f"{name} {c['bias']:+.3f}" for name, c in cell["counters"].items())
        exact = ", ".join(f"{name} {c['exact']:.3f}" for name, c in cell["counters"].items())
        share = "n/a (no undercount)" if cell["closes_share"] is None else f"{cell['closes_share']:.3f}"
        lines.append(f"{where}, steps {cell['steps']:.1f}): bias {bias} | exact {exact} | {rule} above the truth on "
                     f"{cell['above']:.3f} of steps | {rule} - {first} {cell['closes']:+.3f}, closing {share} of "
                     f"{first}'s undercount")
    return "\n".join(lines)


def _interval(pair: list[float]) -> str:
    return f"{pair[0]:+.4f} to {pair[1]:+.4f}"


def format_report(report: dict, settings: dict) -> str:
    """The whole report as text: one line per cell, the excluded runs, the headline and the claims."""
    prediction, rule, words = settings["prediction"], settings["rule"], settings["rule_words"]
    lines = [f"Prediction ({prediction}), registered at {report['registered']}. D = MAE(counter) - MAE({rule}); above "
             f"0, {words} was closer. Per counter: mean D, 95% interval, corrected interval."]
    for cell in report["cells"]:
        where = f"branching {cell['branching']} c {cell['copy_rate']}"
        mark = ", incomplete" if cell["incomplete"] else ""
        if cell["counters"] is None:
            lines.append(f"{where} (n {cell['n']}{mark}): {cell['verdict']}")
            continue
        parts = [f"{name} {c['mean_d']:+.4f} [{_interval(c['ci95'])}] ({_interval(c['ci_corrected'])})"
                 for name, c in cell["counters"].items()]
        lines.append(f"{where} (n {cell['n']}{mark}): {'; '.join(parts)}: {cell['verdict']}")
    excluded = [f"{f'branching {cell['branching']} c {cell['copy_rate']}'} run {gone['run']}: {gone['reason']}"
                for cell in report["cells"] for gone in cell["excluded"]]
    lines.append("Excluded runs: " + ("none" if not excluded else "; ".join(excluded)))
    head, claims = report["headline"], report["claims"]
    lines.append(f"({prediction}) holds in {head['holds']} of the {head['complete_copying']} complete copying cells "
                 f"({head['copying']} planted).")
    against = "" if settings["claim_against"] == settings["counters"] else \
        ", against " + ", ".join(settings["claim_against"])
    lines.append(f"Holds wherever copying is planted{against}: {'yes' if claims['holds_wherever_copying'] else 'no'}.")
    fails = "; ".join(f"branching {b} c {c}" for b, c in claims["fails_in"]) or "none"
    lines.append(f"Fails, after correction, in: {fails}.")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.independence",
                                     description="The registered independence grids and their analysis.")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze_command = commands.add_parser("analyze", help="analyze one row per run, as registered")
    analyze_command.add_argument("rows", help="a JSON-lines file of runs")
    analyze_command.add_argument("--json", default=None, help="also write the report here as JSON")
    run_command = commands.add_parser("run", help="run the registered grid, one row per run (resumable)")
    run_command.add_argument("out_dir", help="where the rows, the runs and run.json go")
    secondary_command = commands.add_parser("secondary", help="the secondary measures of a finished grid")
    secondary_command.add_argument("out_dir", help="the grid's folder: rows.jsonl and the runs' kept files")
    for command in (analyze_command, run_command, secondary_command):
        command.add_argument("--prediction", default="b", help="which registration: b (the default) or forced")
    args = parser.parse_args(argv)
    try:
        settings = load_settings(args.prediction)
    except PortError as error:
        parser.error(str(error))
    if args.command == "secondary":
        try:
            print(format_secondary(secondary(args.out_dir, settings), settings))
        except PortError as error:
            parser.error(str(error))
        return 0
    if args.command == "run":
        try:
            rows = run_grid(settings, args.out_dir)
        except PortError as error:
            parser.error(str(error))
        excluded = sum(row["excluded"] is not None for row in rows)
        print(f"{len(rows)} rows ({excluded} excluded) in {Path(args.out_dir) / 'rows.jsonl'}. Analyze with: "
              f"python -m swarm.independence analyze {Path(args.out_dir) / 'rows.jsonl'} "
              f"--prediction {args.prediction}")
        return 0
    try:
        report = analyze(list(read_jsonl(args.rows)), settings)
    except PortError as error:
        parser.error(str(error))
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(format_report(report, settings))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
