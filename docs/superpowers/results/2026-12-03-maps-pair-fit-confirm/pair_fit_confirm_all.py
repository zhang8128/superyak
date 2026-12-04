"""The pair fit's confirm (README.md): three runs, each of pair_fit_confirm_build.py once per arm in that run's order
(run 1 L C B, run 2 C B L, run 3 B L C, the spec's "Measured before it keeps its place", item 2), then
pair_fit_confirm_compare.py on the run's three dumps. Every process runs under the memory watchdog, one thread for the
maths libraries. One row per process is appended to pair_fit_confirm_<where>.jsonl with its run, its place in the
run's order, the process's peak (the watchdog's child_peak_bytes, from wait4), the machine's name, the 1-minute load
average at its start and whether it ran inside the heavy-work lock. A run's dumps sit in a temporary directory,
removed once its compare exits 0. From the repository root, with
R=docs/superpowers/results/2026-12-03-maps-pair-fit-confirm:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/pair_fit_confirm_all.py pi   # on the Pi
    PYTHONPATH=. python $R/pair_fit_confirm_all.py smoke                       # checks the scripts run

`smoke`'s rows are not the run's.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import sys
import tempfile
from pathlib import Path

from swarm.watchdog import run_watched

HERE = Path(__file__).resolve().parent
BUILD = HERE / "pair_fit_confirm_build.py"
COMPARE = HERE / "pair_fit_confirm_compare.py"
MB = 2 ** 20
ORDERS = {1: ("L", "C", "B"), 2: ("C", "B", "L"), 3: ("B", "L", "C")}
PLANS = {  # where: (limit in MB, timeout in s, seed, agents)
    "pi": (6144, 3600, 9823, 100000),
    "smoke": (1024, 600, 9703, 450),
}


def watched(args: list[str], limit: int, timeout: int, fallback: dict) -> dict:
    """Runs one process under the watchdog and returns its row: its last line of JSON, or what it printed last."""
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
        path = Path(out.name)
    load = round(os.getloadavg()[0], 2)
    done = run_watched([sys.executable, "-W", "error", *args], limit_bytes=limit * MB, timeout=timeout, output=path)
    text = path.read_text()
    path.unlink()
    try:
        row = json.loads(text.strip().splitlines()[-1])
    except (IndexError, ValueError):
        row = {**fallback, "failed": text[-300:]}
    row.update(peak_mb=round(done.child_peak_bytes / MB, 1), killed=done.killed, returncode=done.returncode,
               seconds=round(done.seconds, 1), machine=platform.node(), limit_mb=limit, load1=load,
               locked="SUPERYAK_HEAVY_HELD" in os.environ)
    return row


def main(where: str) -> None:
    if where not in PLANS:
        raise SystemExit(f"usage: pair_fit_confirm_all.py {' | '.join(PLANS)}")
    limit, timeout, seed, agents = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"pair_fit_confirm_{where}.jsonl", "a") as rows:
        for run, order in ORDERS.items():
            dumps = Path(tempfile.mkdtemp(prefix=f"pair-fit-confirm-{where}-run{run}-"))
            for place, arm in enumerate(order, 1):
                row = watched([str(BUILD), str(seed), str(agents), arm, str(dumps / f"{arm}.npz")], limit, timeout,
                              {"seed": seed, "agents": agents, "arm": arm})
                row.update(run=run, place=place)
                rows.write(json.dumps(row) + "\n")
                rows.flush()
                print(json.dumps(row), flush=True)
            row = watched([str(COMPARE), str(dumps)], limit, timeout, {"kind": "compare"})
            row.update(run=run, seed=seed, agents=agents)
            rows.write(json.dumps(row) + "\n")
            rows.flush()
            print(json.dumps(row), flush=True)
            if row["returncode"] == 0:
                shutil.rmtree(dumps)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else "")
