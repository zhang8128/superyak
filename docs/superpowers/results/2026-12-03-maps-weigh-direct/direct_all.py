"""The weighing's direct share (README.md): direct_build.py once per run, each in its own process under the memory
watchdog, one thread for the maths libraries, handed, on the Pi, P's graph_sha256 from the confirm's run 1 at the
same seed and size so that a differing Graph is reported. One row per process is appended to direct_<where>.jsonl
with its run number, the process's peak (the watchdog's child_peak_bytes, from wait4), the machine's name, the
1-minute load average at the row's start and whether it ran inside the heavy-work lock. From the repository root,
with R=docs/superpowers/results/2026-12-03-maps-weigh-direct:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/direct_all.py pi       # on the Pi: runs 1, 2 and 3
    PYTHONPATH=. python $R/direct_all.py smoke                            # checks the scripts run
    PYTHONPATH=. python $R/direct_all.py mac                              # the Mac's memory check, before the run

`smoke`'s and `mac`'s rows are not the run's.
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
BUILD = HERE / "direct_build.py"
# P's graph_sha256 from the confirm's run 1 on the Pi. A Graph's hash holds its floats, which differ in the last
# bits between the Pi and the Mac (README.md), so it is handed over only on the Pi's plan.
P_SHA = {(9813, 100000): "61730d336ff8ccd18c5f5f5e3dad6fa6e7c17c72158b832d9d79577fe8dd1f23"}
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, seed, agents, runs)
    "pi": (6144, 3600, 9813, 100000, (1, 2, 3)),
    "smoke": (1024, 600, 9701, 450, (1,)),
    "mac": (4096, 1800, 9813, 36450, (1,)),
}


def main(argv: list[str]) -> None:
    if len(argv) != 1 or argv[0] not in PLANS:
        raise SystemExit(f"usage: direct_all.py {' | '.join(PLANS)}")
    where = argv[0]
    limit, timeout, seed, agents, runs = PLANS[where]
    sha = P_SHA.get((seed, agents)) if where == "pi" else None
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"direct_{where}.jsonl", "a") as rows:
        for run in runs:
            with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                path = Path(out.name)
            load = round(os.getloadavg()[0], 2)
            args = [str(BUILD), str(seed), str(agents)] + ([sha] if sha else [])
            done = run_watched([sys.executable, "-W", "error", *args], limit_bytes=limit * MB, timeout=timeout,
                               output=path)
            text = path.read_text()
            path.unlink()
            try:
                row = json.loads(text.strip().splitlines()[-1])
            except (IndexError, ValueError):
                row = {"seed": seed, "agents": agents, "failed": text[-300:]}
            row.update(run=run, peak_mb=round(done.child_peak_bytes / MB, 1), killed=done.killed,
                       returncode=done.returncode, seconds=round(done.seconds, 1), machine=platform.node(),
                       limit_mb=limit, load1=load, locked="SUPERYAK_HEAVY_HELD" in os.environ)
            rows.write(json.dumps(row) + "\n")
            rows.flush()
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
