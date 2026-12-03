"""The weighing's ceiling (README.md): ceiling_build.py once per seed, size and stub, each in its own process under the
memory watchdog, one thread for the maths libraries, one row per build appended to ceiling_<where>.jsonl with the
build's peak (the watchdog's child_peak_bytes, from wait4), the machine's name, the 1-minute load average at the row's
start, and whether it ran inside the heavy-work lock. Seed 9701 is the solve confirm's, so P's 100,000 row can be
checked against that run's C0 row. From the repository root:

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-ceiling/ceiling_all.py mac   # or pi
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
SCRIPT = HERE / "ceiling_build.py"
MB = 2 ** 20
STUBS = ("P", "W", "WS")
PLANS = {  # where: (limit in MB, timeout in s, [(seed, agents)])
    "mac": (3072, 1800, [(9701, 12150)]),
    "pi": (6144, 3600, [(9701, 12150), (9701, 100000)]),
}


def main(where: str) -> None:
    limit, timeout, plan = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"ceiling_{where}.jsonl", "a") as rows:
        for seed, agents in plan:
            for stub in STUBS:
                with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                    path = Path(out.name)
                load = round(os.getloadavg()[0], 2)
                run = run_watched([sys.executable, "-W", "error", str(SCRIPT), str(seed), str(agents), stub],
                                  limit_bytes=limit * MB, timeout=timeout, output=path)
                text = path.read_text()
                path.unlink()
                try:
                    row = json.loads(text.strip().splitlines()[-1])
                except (IndexError, ValueError):
                    row = {"seed": seed, "agents": agents, "stub": stub, "failed": text[-300:]}
                row.update(peak_mb=round(run.child_peak_bytes / MB, 1), killed=run.killed, returncode=run.returncode,
                           seconds=round(run.seconds, 1), machine=platform.node(), limit_mb=limit, load1=load,
                           locked="SUPERYAK_HEAVY_HELD" in os.environ)
                rows.write(json.dumps(row) + "\n")
                rows.flush()
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
