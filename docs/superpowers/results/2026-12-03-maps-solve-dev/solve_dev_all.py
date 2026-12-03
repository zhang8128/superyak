"""Every row of the iterative solve's development run: solve_dev.py, one process per size and arm under the memory
watchdog, one thread for the maths libraries, one row per run appended to solve_dev_<where>.jsonl with the run's peak
(the watchdog's child_peak_bytes, from wait4) and the machine's name. Seed 9501 is the scale runs' own, a development
seed; the measurement that decides is pre-registered after this, on fresh seeds. From the repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-solve-dev/solve_dev_all.py mac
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
SCRIPT = HERE / "solve_dev.py"
SEED, NOISE = 9501, 1e-3
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, [(agents, arms)])
    "mac": (3072, 1800, [(n, ("D", "C", "C0")) for n in (450, 1350, 4050, 12150)]),
}


def main(where: str) -> None:
    limit, timeout, plan = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"solve_dev_{where}.jsonl", "a") as rows:
        for agents, arms in plan:
            for arm in arms:
                with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                    path = Path(out.name)
                run = run_watched([sys.executable, "-W", "error", str(SCRIPT), str(SEED), str(agents), repr(NOISE),
                                   arm], limit_bytes=limit * MB, timeout=timeout, output=path)
                text = path.read_text()
                path.unlink()
                try:
                    row = json.loads(text.strip().splitlines()[-1])
                except (IndexError, ValueError):
                    row = {"seed": SEED, "agents": agents, "noise": NOISE, "arm": arm, "failed": text[-300:]}
                row.update(peak_mb=round(run.child_peak_bytes / MB, 1), killed=run.killed, returncode=run.returncode,
                           seconds=round(run.seconds, 1), machine=platform.node(), limit_mb=limit)
                rows.write(json.dumps(row) + "\n")
                rows.flush()
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
