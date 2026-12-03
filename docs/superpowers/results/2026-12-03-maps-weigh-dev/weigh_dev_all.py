"""The weighing's development run (README.md): weigh_dev_build.py once per seed, size, shift and arm, each in its own
process under the memory watchdog, one thread for the maths libraries. In each cell P runs first, and its
graph_sha256 is handed to A and V, which must build the same Graph. One row per process is appended to
weigh_dev_<where>.jsonl with the process's peak (the watchdog's child_peak_bytes, from wait4), the machine's name and
the 1-minute load average at the row's start. From the repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-dev/weigh_dev_all.py mac   # or smoke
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
SCRIPT = HERE / "weigh_dev_build.py"
MB = 2 ** 20
ARMS = ("P", "A", "V")
SHIFTS = ("0", "1e6", "1e9")
PLANS = {  # where: (limit in MB, timeout in s, seeds, sizes)
    "mac": (3072, 1800, (9811, 9812), (1350, 4050, 12150)),
    "mac2": (3072, 1800, (9811, 9812), (1350, 4050, 12150)),  # run 2: the same plan, after V's fix 7644032e
    "smoke": (1024, 600, (9701,), (450,)),  # checks the scripts run; its rows are not the run's
}


def main(where: str) -> None:
    limit, timeout, seeds, sizes = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"weigh_dev_{where}.jsonl", "a") as rows:
        for agents in sizes:
            for seed in seeds:
                for shift in SHIFTS:
                    p_sha = None
                    for arm in ARMS:
                        args = [str(seed), str(agents), shift, arm] + ([p_sha] if p_sha else [])
                        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                            path = Path(out.name)
                        load = round(os.getloadavg()[0], 2)
                        run = run_watched([sys.executable, "-W", "error", str(SCRIPT), *args],
                                          limit_bytes=limit * MB, timeout=timeout, output=path)
                        text = path.read_text()
                        path.unlink()
                        try:
                            row = json.loads(text.strip().splitlines()[-1])
                        except (IndexError, ValueError):
                            row = {"seed": seed, "agents": agents, "shift": shift, "arm": arm, "failed": text[-300:]}
                        row.update(peak_mb=round(run.child_peak_bytes / MB, 1), killed=run.killed,
                                   returncode=run.returncode, seconds=round(run.seconds, 1), machine=platform.node(),
                                   limit_mb=limit, load1=load)
                        if arm == "P":
                            p_sha = row.get("graph_sha256")
                        rows.write(json.dumps(row) + "\n")
                        rows.flush()
                        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
