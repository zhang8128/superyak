"""The confirm (README.md): runs the development run's own pairs_dev.py, unchanged, for every case and arm here, each
in its own process under the memory watchdog (2 GB, 600 s), one thread for the maths libraries, and appends one row
per run to pairs_confirm.jsonl with the run's exact peak (the watchdog's child_peak_bytes, from wait4). From the
repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-pairs-confirm/pairs_confirm_all.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

from swarm.watchdog import run_watched

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "2026-12-03-maps-pairs-dev" / "pairs_dev.py"  # the development run's, as committed (b255254d)
SEEDS = range(9490, 9500)
AGENTS = (450, 1350)
NOISES = (1e-3, 1e-2)
ARMS = ("A", "E", "S4", "S8", "control")
MB = 2 ** 20


def main() -> None:
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / "pairs_confirm.jsonl", "a") as rows:
        for seed in SEEDS:
            for agents in AGENTS:
                for noise in NOISES:
                    for arm in ARMS:
                        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                            path = Path(out.name)
                        run = run_watched([sys.executable, "-W", "error", str(SCRIPT), str(seed), str(agents),
                                           repr(noise), arm], limit_bytes=2048 * MB, timeout=600, output=path)
                        text = path.read_text()
                        path.unlink()
                        try:
                            row = json.loads(text.strip().splitlines()[-1])
                        except (IndexError, ValueError):
                            row = {"seed": seed, "agents": agents, "noise": noise, "arm": arm,
                                   "failed": text[-300:]}
                        row.update(peak_mb=round(run.child_peak_bytes / MB, 1), killed=run.killed,
                                   returncode=run.returncode)
                        rows.write(json.dumps(row) + "\n")
                        rows.flush()
                        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
