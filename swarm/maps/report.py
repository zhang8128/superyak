"""A finished grid folder (swarm.maps.drive.grid) read into the registered analysis and written out as strict JSON.

swarm.maps.analysis is the registered analysis, committed before any run on the registered seeds; it is called here
unchanged. This module only reads the folder, refuses a folder the analysis must not read (a grid that stopped, one
not run from committed code, one of other seeds, agent counts or noises, a secondary sweep's folder, a row that is not
strict JSON) and writes analysis.json beside nothing else, in a new folder:

    {"registered": the pre-registration, "grid": the grid's run.json, "code": this checkout's commit,
     "analysis": {"exclusions": [...], "cells": [{"agents", "noise", "n", "status", "claims", "geomean",
                  "evaluated"}, ...], "bands": [{"noise", "n", "status", "claims"}, ...]}}

Cells come in the registered order (agents, then noise), and bands by noise; a seed's key in "evaluated" is a string,
as JSON's keys are. A missing or repeated run is the analysis's own refusal, passed on.

    python -m swarm.maps.report --grid GRID_FOLDER --out-dir NEW_FOLDER
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from swarm.maps import analysis as an
from swarm.maps.drive import REGISTERED
from swarm.ports import MAX_TEXT, PortError, show
from swarm.stamp import code


def _strict(constant: str) -> None:
    raise ValueError(f"{constant} is not strict JSON")


def load(grid_dir: str | Path) -> tuple[dict, list[dict]]:
    """The grid's stamp and rows, or PortError saying why the analysis must not read this folder."""
    folder = Path(grid_dir)
    if not (folder / "run.json").is_file():
        raise PortError(f"{folder} has no run.json: not a grid folder")
    try:  # UnicodeDecodeError and JSONDecodeError are both ValueErrors
        stamp = json.loads((folder / "run.json").read_bytes().decode("utf-8"), parse_constant=_strict)
    except ValueError as error:
        raise PortError(f"{folder}'s run.json is not strict JSON in UTF-8: {str(error)[:MAX_TEXT]}") from None
    if not isinstance(stamp, dict):
        raise PortError(f"{folder}'s run.json holds a {type(stamp).__name__}, not a grid's stamp (an object)")
    if (folder / "stopped.log").exists():
        said = (folder / "stopped.log").read_text(errors="replace").strip().splitlines()
        raise PortError(f"the grid in {folder} stopped and has no row for every run"
                        + (f"; its log ends: {said[-1][:MAX_TEXT]}" if said else " (its log is empty)"))
    if "measures" in stamp:
        raise PortError(f"{folder} is a secondary sweep's folder ({show(stamp['measures'])}), not the grid's")
    if stamp.get("registered") != REGISTERED:
        raise PortError(f"the grid names {show(stamp.get('registered'))}, not the registered {show(REGISTERED)}")
    if stamp.get("dirty") is not False:
        raise PortError(f"the grid ran from uncommitted code (or no commit: {show(stamp.get('commit'))})")
    for name, registered in (("seeds", an.SEEDS), ("agents", an.AGENTS), ("noises", an.NOISES)):
        if stamp.get(name) != list(registered):
            raise PortError(f"the grid ran {name} {show(stamp.get(name))}, not the registered {list(registered)}")
    if not (folder / "rows.jsonl").is_file():
        raise PortError(f"{folder} has no rows.jsonl")
    try:
        text = (folder / "rows.jsonl").read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise PortError(f"{folder}'s rows.jsonl is not UTF-8: {str(error)[:MAX_TEXT]}") from None
    rows = []
    for number, line in enumerate(text.splitlines(), start=1):
        try:
            rows.append(json.loads(line, parse_constant=_strict))
        except ValueError as error:
            raise PortError(f"rows.jsonl line {number}: {str(error)[:MAX_TEXT]}") from None
    return stamp, rows


def as_json(result: dict) -> dict[str, Any]:
    """analysis.analyze's result with its tuple and number keys made into lists and strings, in the registered order."""
    cells = []
    for agents in an.AGENTS:
        for noise in an.NOISES:
            cell = result["cells"][(agents, noise)]
            cells.append({"agents": agents, "noise": noise, "n": cell["n"], "status": cell["status"],
                          "claims": cell["claims"], "geomean": cell["geomean"],
                          "evaluated": {str(seed): count for seed, count in cell["evaluated"].items()}})
    bands = [{"noise": noise, **result["bands"][noise]} for noise in an.NOISES]
    return {"exclusions": result["exclusions"], "cells": cells, "bands": bands}


def write(grid_dir: str | Path, out_dir: str | Path) -> dict[str, Any]:
    """Analyze the finished grid in `grid_dir` into the new folder `out_dir`; return what analysis.json holds."""
    out = Path(out_dir)
    if out.exists():
        raise PortError(f"{out} already exists; the analysis is written into a new folder, never over an old one")
    stamp, rows = load(grid_dir)
    here = code()
    if here["dirty"] is not False:
        raise PortError(f"the swarm package has uncommitted changes (or no commit: {here['commit']}); the registered "
                        "analysis runs only from committed code")
    written = {"registered": REGISTERED, "grid": stamp, "code": here, "analysis": as_json(an.analyze(rows))}
    text = json.dumps(written, indent=1, allow_nan=False) + "\n"
    out.mkdir(parents=True)
    (out / "analysis.json").write_text(text)
    return written


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.maps.report",
                                     description="The registered analysis of a finished maps grid, as JSON.")
    parser.add_argument("--grid", required=True, help="the grid's folder: run.json and rows.jsonl")
    parser.add_argument("--out-dir", required=True, help="a new folder for analysis.json")
    args = parser.parse_args(argv)
    try:
        write(args.grid, args.out_dir)
    except PortError as error:
        print(f"swarm.maps.report: {error}", file=sys.stderr)
        return 1
    print(f"the registered analysis is in {Path(args.out_dir) / 'analysis.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
