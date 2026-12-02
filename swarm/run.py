"""The runner: execute one pipeline file, stage by stage, passing records across ports as JSON-lines files.

A pipeline file is data, not code. It names modules from the fixed table `MODULES` (never an import path) and wires
each stage's in-ports to files that earlier stages wrote. Every stage reads its inputs back from disk, so what crosses a
port is exactly what JSON lines can carry. The whole file is checked before any stage runs; if a stage refuses its
input, the files this run wrote are removed.

    python -m swarm.run [--stage I] PIPELINE.json OUT_DIR
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from swarm import agents, cells, count, route, score, world
from swarm.ports import PortError, _is_text, _is_whole, read_jsonl, show, write_jsonl

PIPELINE_KIND = "swarm.pipeline"
PIPELINE_VERSION = 1
MODULES = {"world": world, "swarm": agents, "count": count, "cells": cells, "route": route,
           "route-cells": route.CELLS, "score": score, "later": agents.LATER,
           "score-routes": score.ROUTES}
MAX_PIPELINE_BYTES = 1_000_000
MAX_STAGES = 100
PIPELINE_KEYS = {"kind", "version", "name", "stages"}
STAGE_KEYS = {"module", "in", "out", "params"}
FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.jsonl")


def _refuse_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON number")


def load_pipeline(path: str | Path) -> dict:
    """Read a pipeline file: at most MAX_PIPELINE_BYTES of UTF-8 JSON with no NaN or Infinity."""
    path = Path(path)
    try:
        size = path.stat().st_size
        if size > MAX_PIPELINE_BYTES:
            raise PortError(f"the pipeline file {path} is {size} bytes, over the cap of {MAX_PIPELINE_BYTES}")
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=_refuse_constant)
    except (OSError, ValueError) as error:  # UnicodeDecodeError and JSONDecodeError are ValueErrors
        raise PortError(f"the pipeline file {path}: {error}") from None
    except RecursionError:
        raise PortError(f"the pipeline file {path}: JSON nested too deeply to read") from None


def _check_ports(where: str, given: Any, names: tuple[str, ...], side: str) -> dict:
    if not isinstance(given, dict) or set(given) != set(names):
        shown = sorted(map(str, given)) if isinstance(given, dict) else given
        raise PortError(f"{where}: {side}-ports must be exactly {', '.join(names) or 'none'}, got {show(shown)}")
    for port, name in given.items():
        if not _is_text(name) or not FILE_NAME.fullmatch(name):
            raise PortError(f"{where}: the file name for {port} must be a plain name ending .jsonl, got {show(name)}")
    return given


def check_pipeline(pipeline: Any) -> list[dict]:
    """Return the stages, each as {module, in, out, params}, if the pipeline is well formed and wired; else raise."""
    if not isinstance(pipeline, dict):
        raise PortError("the pipeline is not an object")
    unknown = sorted(str(key) for key in pipeline if key not in PIPELINE_KEYS)
    if unknown:
        raise PortError(f"pipeline: unknown key {', '.join(unknown)}")
    if pipeline.get("kind") != PIPELINE_KIND:
        raise PortError(f"kind must be {PIPELINE_KIND}, got {show(pipeline.get('kind'))}")
    version = pipeline.get("version")
    if not _is_whole(version) or version != PIPELINE_VERSION:  # 1.0 == 1 in Python; JSON's 1.0 is not 1
        raise PortError(f"version must be {PIPELINE_VERSION}, got {show(version)}")
    if not _is_text(pipeline.get("name")):
        raise PortError("name must be text of 1 to 256 characters")
    raw = pipeline.get("stages")
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_STAGES:
        raise PortError(f"stages must be a list of 1 to {MAX_STAGES} stages")

    written: set[str] = set()
    stages = []
    for index, stage in enumerate(raw):
        where = f"stage {index}"
        if not isinstance(stage, dict):
            raise PortError(f"{where} must be an object")
        unknown = sorted(str(key) for key in stage if key not in STAGE_KEYS)
        if unknown:
            raise PortError(f"{where}: unknown key {', '.join(unknown)}")
        name = stage.get("module")
        if not isinstance(name, str) or name not in MODULES:
            raise PortError(f"{where}: module must be one of {', '.join(sorted(MODULES))}, got {show(name)}")
        where = f"stage {index} ({name})"
        module = MODULES[name]
        inputs = _check_ports(where, stage.get("in", {}), module.PORTS["in"], "in")
        outputs = _check_ports(where, stage.get("out", {}), module.PORTS["out"], "out")
        for file_name in inputs.values():
            if file_name not in written:
                raise PortError(f"{where}: no earlier stage writes {file_name}")
        for file_name in outputs.values():
            if file_name in written or list(outputs.values()).count(file_name) > 1:
                raise PortError(f"{where}: {file_name} is written twice")
        written.update(outputs.values())
        params = stage.get("params", {})
        if not isinstance(params, dict):
            raise PortError(f"{where}: params must be an object")
        stages.append({"module": name, "in": inputs, "out": outputs, "params": params})
    return stages


def run_pipeline(pipeline_path: str | Path, out_dir: str | Path, *, stage: int | None = None) -> dict[str, int]:
    """Run a pipeline file into `out_dir`; return each file written with its record count.

    With no `stage`, every stage runs and `out_dir` must be absent or empty. With `stage`, only that stage runs: its
    inputs must already be in `out_dir` from earlier stages, and none of its outputs may be there yet.
    """
    stages = check_pipeline(load_pipeline(pipeline_path))
    out = Path(out_dir)
    if out.exists() and not out.is_dir():
        raise PortError(f"{out} is not a directory")
    if stage is None:
        if out.is_dir() and any(out.iterdir()):
            raise PortError(f"{out} is not empty")
        chosen = list(enumerate(stages))
    else:
        if not _is_whole(stage) or not 0 <= stage < len(stages):
            raise PortError(f"stage must be a whole number from 0 to {len(stages) - 1}, got {show(stage)}")
        for name in stages[stage]["in"].values():
            if not (out / name).is_file():
                raise PortError(f"stage {stage} needs {name} from an earlier stage in {out}")
        for name in stages[stage]["out"].values():
            if (out / name).exists():
                raise PortError(f"{out} already holds {name}; a stage never writes over a file")
        chosen = [(stage, stages[stage])]
    out.mkdir(parents=True, exist_ok=True)

    written: dict[str, int] = {}
    try:
        for index, entry in chosen:
            module = MODULES[entry["module"]]
            inputs = {port: list(read_jsonl(out / name)) for port, name in entry["in"].items()}
            try:
                outputs = module.stage(inputs, entry["params"])
            except PortError as error:
                raise PortError(f"stage {index} ({entry['module']}): {error}") from None
            if set(outputs) != set(module.PORTS["out"]):
                raise PortError(f"stage {index} ({entry['module']}) wrote {sorted(outputs)}, not its out-ports")
            for port, name in entry["out"].items():
                write_jsonl(out / name, outputs[port])
                written[name] = len(outputs[port])
    except BaseException:
        for name in written:
            (out / name).unlink(missing_ok=True)
        raise
    return written


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.run", description="Run a swarm pipeline file.")
    parser.add_argument("--stage", type=int, default=None, help="run only this stage (inputs already in OUT_DIR)")
    parser.add_argument("pipeline", help="the pipeline file (JSON)")
    parser.add_argument("out_dir", help="where each stage writes its JSON-lines files")
    args = parser.parse_args(argv)
    try:
        written = run_pipeline(args.pipeline, args.out_dir, stage=args.stage)
    except PortError as error:
        print(f"swarm.run: {error}", file=sys.stderr)
        return 2
    for name, records in written.items():
        print(f"{name}\t{records}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
