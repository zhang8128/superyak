"""The iterative solve's confirmation run (README.md): the development run's own solve_dev.py, unchanged, one process
per seed, size and arm under the memory watchdog, one thread for the maths libraries, one row per run appended to
solve_confirm_<where>.jsonl with the run's peak (the watchdog's child_peak_bytes, from wait4), the machine's name, the
1-minute load average at the row's start, and whether the row ran inside the heavy-work lock. Seeds 9701 and 9702 are
fresh. From the repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-solve/solve_confirm_all.py mac   # or pi
"""
from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
from pathlib import Path

from swarm.watchdog import run_watched

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "2026-12-03-maps-solve-dev" / "solve_dev.py"  # the development run's, unchanged
NOISE = 1e-3
MB = 2 ** 20
PI_SIZES = (450, 1350, 4050, 12150, 36450, 100000)
PLANS = {  # where: (limit in MB, timeout in s, [(seed, agents, arms)])
    "mac": (3072, 1800, [(seed, n, ("D", "C", "C0")) for seed in (9701, 9702) for n in (450, 1350, 4050, 12150)]),
    "pi": (6144, 3600, [(9701, n, (("D",) if n <= 12150 else ()) + ("C", "C0")) for n in PI_SIZES]),
}


def main(where: str) -> None:
    limit, timeout, plan = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"solve_confirm_{where}.jsonl", "a") as rows:
        for seed, agents, arms in plan:
            for arm in arms:
                with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                    path = Path(out.name)
                load = round(os.getloadavg()[0], 2)
                run = run_watched([sys.executable, "-W", "error", str(SCRIPT), str(seed), str(agents), repr(NOISE),
                                   arm], limit_bytes=limit * MB, timeout=timeout, output=path)
                text = path.read_text()
                path.unlink()
                try:
                    row = json.loads(text.strip().splitlines()[-1])
                except (IndexError, ValueError):
                    row = {"seed": seed, "agents": agents, "noise": NOISE, "arm": arm, "failed": text[-300:]}
                row.update(peak_mb=round(run.child_peak_bytes / MB, 1), killed=run.killed, returncode=run.returncode,
                           seconds=round(run.seconds, 1), machine=platform.node(), limit_mb=limit, load1=load,
                           locked="SUPERYAK_HEAVY_HELD" in os.environ)
                rows.write(json.dumps(row) + "\n")
                rows.flush()
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
