"""The scale runs (README.md): the development run's own pairs_dev.py, unchanged, one process per size and arm under the
memory watchdog, one thread for the maths libraries, one row per run appended to pairs_scale_<where>.jsonl with the
run's exact peak (the watchdog's child_peak_bytes, from wait4) and the machine's name. From the repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-pairs-scale/pairs_scale_all.py mac   # or pi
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
SCRIPT = HERE.parent / "2026-12-03-maps-pairs-dev" / "pairs_dev.py"  # the development run's, as committed (b255254d)
SEED, NOISE = 9501, 1e-3
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, [(agents, arms)])
    "mac": (3072, 1800, [(450, ("A", "E", "S4")), (1350, ("A", "E", "S4")), (4050, ("A", "E", "S4"))]),
    "pi": (6144, 3600, [(450, ("S4", "A")), (1350, ("S4", "A")), (4050, ("S4", "A")), (12150, ("S4", "A")),
                        (36450, ("S4",)), (100000, ("S4",))]),
    "pi-quiet": (6144, 3600, [(n, ("S4",)) for n in (450, 1350, 4050, 12150, 36450, 100000)]),  # README: load
}


def main(where: str) -> None:
    limit, timeout, plan = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"pairs_scale_{where}.jsonl", "a") as rows:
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
