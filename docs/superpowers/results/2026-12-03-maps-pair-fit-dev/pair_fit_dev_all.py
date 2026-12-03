"""The pair fit's development run (README.md): pair_fit_dev_build.py once per seed, size, shift and arm, each in its
own process under the memory watchdog, one thread for the maths libraries. One row per process is appended to
pair_fit_dev_<where>.jsonl with the process's peak (the watchdog's child_peak_bytes, from wait4), the machine's name
and the 1-minute load average at the row's start. The shifted maps run at 1,350 agents only (spec decision 7 and
"Measured before it keeps its place", item 1). From the repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-pair-fit-dev/pair_fit_dev_all.py mac   # or smoke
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
SCRIPT = HERE / "pair_fit_dev_build.py"
MB = 2 ** 20
ARMS = ("L", "C", "B")
PLANS = {  # where: (limit in MB, timeout in s, seeds, sizes, the sizes that also run shifted)
    "mac": (3072, 1800, (9821, 9822), (1350, 4050, 12150), (1350,)),
    "smoke": (1024, 600, (9703,), (450,), (450,)),  # checks the scripts run; its rows are not the run's
}


def main(where: str) -> None:
    limit, timeout, seeds, sizes, shifted = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"pair_fit_dev_{where}.jsonl", "a") as rows:
        for agents in sizes:
            for seed in seeds:
                for shift in ("0", "1e6", "1e9") if agents in shifted else ("0",):
                    for arm in ARMS:
                        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                            path = Path(out.name)
                        load = round(os.getloadavg()[0], 2)
                        run = run_watched([sys.executable, "-W", "error", str(SCRIPT), str(seed), str(agents), shift,
                                           arm], limit_bytes=limit * MB, timeout=timeout, output=path)
                        text = path.read_text()
                        path.unlink()
                        try:
                            row = json.loads(text.strip().splitlines()[-1])
                        except (IndexError, ValueError):
                            row = {"seed": seed, "agents": agents, "shift": shift, "arm": arm, "failed": text[-300:]}
                        row.update(peak_mb=round(run.child_peak_bytes / MB, 1), killed=run.killed,
                                   returncode=run.returncode, seconds=round(run.seconds, 1), machine=platform.node(),
                                   limit_mb=limit, load1=load)
                        rows.write(json.dumps(row) + "\n")
                        rows.flush()
                        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
