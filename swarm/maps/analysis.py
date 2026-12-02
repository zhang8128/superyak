"""The registered analysis of the maps grid (pre-registration 2026-12-02-maps-glue-preregistration.md: "Per run, and
the primary", "Claims tested, and nothing else", "Exclusions"), committed before any run on seeds 6000 to 6019.

A row is one run: {"seed", "agents", "noise", "evaluated", "errors", "raised"}. `errors` holds each registered fit's
error (positive and finite) when no fit raised; `raised` is None, or {"fit", "reason"} for the fit that raised, with
`errors` then None. Every run of the grid must have a row, failed runs included: a missing run is refused, never read
as an exclusion, so a lost run can't shrink a cell quietly. A seed's nine rows hold one `evaluated` count: the
evaluated agents are those the chain places in the 50-agent world, used again at 150 and 450 agents ("Anchor and
evaluated agents"), and placement doesn't depend on noise.

The primary is the paired log ratio log(error of X / error of sync), above 0 when sync is better. Per cell (agents,
noise) and comparison: the mean over kept runs, its 95% bootstrap interval and its corrected interval at 1 - 0.05/42,
by `swarm/independence.py`'s resampling (10,000 resamples, a fresh random.Random(0) per cell, one draw shared by every
comparison in the cell) and its quantile rule. Claim 4 is per noise level over the seeds, paired across agent counts;
each noise level is a cell of its own for the bootstrap, my reading of "per cell" there.

A claim's verdict reads the corrected interval, as registered ("has its corrected interval above 0"): `holds` above 0,
`fails` below 0, `ties` across 0. A cell, or a noise level for Claim 4, with fewer than 18 kept runs is `incomplete`.
"""
from __future__ import annotations

import math
from typing import Any

from swarm import independence
from swarm.ports import MAX_TEXT, PortError, _is_text, _is_whole, show

SEEDS = range(6000, 6020)
AGENTS = (50, 150, 450)
NOISES = (1e-4, 1e-3, 1e-2)
FITS = ("chain", "sync", "A1", "A2", "A4")
COMPARED = {"claim 1": "chain", "claim 2": "A1", "claim 3": "A2", "claim 5": "A4"}
RESAMPLES, BOOT_SEED, ALPHA, INTERVALS = 10_000, 0, 0.05, 42
MIN_EVALUATED = 10   # a seed whose 50-agent world places fewer is excluded everywhere
MIN_KEPT = 18        # a cell's claims need this many kept runs
KEYS = ("seed", "agents", "noise", "evaluated", "errors", "raised")


def corrected_quantiles() -> tuple[float, float]:
    """The corrected interval's two quantiles, at 1 - ALPHA / INTERVALS: entries 5 and 9994 of 10,000 sorted means."""
    corrected = ALPHA / INTERVALS
    return corrected / 2, 1 - corrected / 2


def _check_error(value: Any, fit: str, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PortError(f"{where}: the error of {fit} must be a number, got {show(value)}")
    try:
        value = float(value)
    except OverflowError:
        raise PortError(f"{where}: the error of {fit} must be finite, got {show(value)}") from None
    if not 0 < value < math.inf:  # also refuses NaN
        raise PortError(f"{where}: the error of {fit} must be above 0 and finite, got {show(value)}")
    return value


def _check_row(index: int, r: Any) -> tuple[int, int, float]:
    where = f"row {index}"
    if not isinstance(r, dict) or set(r) != set(KEYS):
        raise PortError(f"{where}: a row must be an object with exactly {', '.join(KEYS)}")
    if not _is_whole(r["seed"]) or r["seed"] not in SEEDS:
        raise PortError(f"{where}: seed must be a whole number from 6000 to 6019, got {show(r['seed'])}")
    if not _is_whole(r["agents"]) or r["agents"] not in AGENTS:
        raise PortError(f"{where}: agents must be 50, 150 or 450, got {show(r['agents'])}")
    if r["noise"] not in NOISES:  # True and 1 are not in it either
        raise PortError(f"{where}: noise must be 1e-4, 1e-3 or 1e-2, got {show(r['noise'])}")
    if not _is_whole(r["evaluated"]) or not 0 <= r["evaluated"] <= r["agents"]:
        raise PortError(f"{where}: evaluated must be a whole number from 0 to agents, got {show(r['evaluated'])}")
    raised = r["raised"]
    if raised is None:
        errors = r["errors"]
        if not isinstance(errors, dict) or not set(FITS) <= set(errors):
            missing = [fit for fit in FITS if not isinstance(errors, dict) or fit not in errors]
            raise PortError(f"{where}: errors must hold every registered fit; missing {', '.join(missing)}")
        for fit, value in errors.items():
            if fit not in FITS + ("A3",):
                raise PortError(f"{where}: errors holds {show(fit)}, not a fit of the grid")
            _check_error(value, fit, where)
    else:
        if not isinstance(raised, dict) or set(raised) != {"fit", "reason"}:
            raise PortError(f"{where}: raised must be None or an object with fit and reason")
        if raised["fit"] not in FITS + ("A3",):
            raise PortError(f"{where}: raised fit must be a fit of the grid, got {show(raised['fit'])}")
        if not _is_text(raised["reason"]):
            raise PortError(f"{where}: raised reason must be text of 1 to {MAX_TEXT} characters")
        if r["errors"] is not None:
            raise PortError(f"{where}: a row whose fit raised has errors None")
    return r["seed"], r["agents"], r["noise"]


def check_rows(rows: Any) -> dict[tuple[int, int, float], dict]:
    """Every run of the grid exactly once, each row well formed; by (seed, agents, noise)."""
    if not isinstance(rows, list):
        raise PortError(f"rows must be a list, got {type(rows).__name__}")
    runs: dict[tuple[int, int, float], dict] = {}
    for index, r in enumerate(rows):
        key = _check_row(index, r)
        if key in runs:
            raise PortError(f"row {index}: the run seed {key[0]}, {key[1]} agents, noise {key[2]} appears twice")
        runs[key] = r
    missing = [key for key in ((s, a, n) for s in SEEDS for a in AGENTS for n in NOISES) if key not in runs]
    if missing:
        s, a, n = missing[0]
        raise PortError(f"{len(missing)} runs are missing, first seed {s}, {a} agents, noise {n}")
    return runs


def _verdict(interval: list[float]) -> str:
    return "holds" if interval[0] > 0 else "fails" if interval[1] < 0 else "ties"


def _intervals(d: dict[str, list[float]]) -> dict[str, dict]:
    """Each comparison's mean, 95% and corrected intervals and verdict, from one shared draw of Random(BOOT_SEED)."""
    n = len(next(iter(d.values())))
    if n < MIN_KEPT:
        return {name: {"mean": sum(v) / n if n else None, "ci95": None, "ci_corrected": None,
                       "verdict": "incomplete"} for name, v in d.items()}
    means = independence.resample_means(d, RESAMPLES, BOOT_SEED)
    low, high = corrected_quantiles()
    out = {}
    for name, values in d.items():
        corrected = [independence.quantile(means[name], low), independence.quantile(means[name], high)]
        out[name] = {"mean": sum(values) / n,
                     "ci95": [independence.quantile(means[name], ALPHA / 2),
                              independence.quantile(means[name], 1 - ALPHA / 2)],
                     "ci_corrected": corrected, "verdict": _verdict(corrected)}
    return out


def analyze(rows: Any) -> dict:
    """The exclusions, then per cell the claims 1, 2, 3 and 5, each fit's geometric mean error and each kept run's count
    of evaluated agents by seed, and per noise level the claims 4a and 4b."""
    runs = check_rows(rows)
    exclusions: list[dict] = []
    out_seeds = set()
    for seed in SEEDS:  # one count in all nine rows: the 50-agent world's placed agents, used at 150 and 450 too
        counts = {runs[(seed, agents, noise)]["evaluated"] for agents in AGENTS for noise in NOISES}
        if len(counts) != 1:
            raise PortError(f"seed {seed}: its rows hold evaluated counts {sorted(counts)}; the registration uses the "
                            "same evaluated agents at every agent count and noise")
        placed = counts.pop()
        if placed < MIN_EVALUATED:
            out_seeds.add(seed)
            exclusions.append({"seed": seed, "noise": "all", "agents": "all", "fit": None,
                               "reason": f"its 50-agent world placed {placed} agents, under {MIN_EVALUATED}"})
    out_at: dict[float, set[int]] = {noise: set() for noise in NOISES}
    for (seed, agents, noise), r in sorted(runs.items()):
        if r["raised"] is not None:  # reported even on a seed already out for placement, so no failure is hidden
            out_at[noise].add(seed)
            exclusions.append({"seed": seed, "noise": noise, "agents": agents, "fit": r["raised"]["fit"],
                               "reason": r["raised"]["reason"]})
    kept = {noise: [s for s in SEEDS if s not in out_seeds and s not in out_at[noise]] for noise in NOISES}

    cells = {}
    for agents in AGENTS:
        for noise in NOISES:
            errors = [runs[(seed, agents, noise)]["errors"] for seed in kept[noise]]
            d = {name: [math.log(e[fit] / e["sync"]) for e in errors] for name, fit in COMPARED.items()}
            fits = sorted({fit for e in errors for fit in e})
            cells[(agents, noise)] = {
                "n": len(errors), "status": "complete" if len(errors) >= MIN_KEPT else "incomplete",
                "claims": _intervals(d),
                "geomean": {fit: math.exp(sum(math.log(e[fit]) for e in errors) / len(errors))
                            for fit in fits if errors and all(fit in e for e in errors)},
                "evaluated": {s: runs[(s, agents, noise)]["evaluated"] for s in kept[noise]}}
    bands = {}
    for noise in NOISES:
        e = {agents: [runs[(seed, agents, noise)]["errors"] for seed in kept[noise]] for agents in (50, 450)}
        a = [math.log(lo["sync"] / hi["sync"]) for lo, hi in zip(e[50], e[450])]
        b = [x - math.log(lo["chain"] / hi["chain"]) for x, lo, hi in zip(a, e[50], e[450])]
        bands[noise] = {"n": len(a), "status": "complete" if len(a) >= MIN_KEPT else "incomplete",
                        "claims": _intervals({"4a": a, "4b": b})}
    return {"exclusions": exclusions, "cells": cells, "bands": bands}
