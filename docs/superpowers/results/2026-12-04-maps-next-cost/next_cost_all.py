"""The next cost (README.md; spec docs/superpowers/specs/2026-12-04-maps-next-cost.md): next_cost_build.py once per
row, each in its own process under the memory watchdog, one thread for the maths libraries. On the Pi it is handed C's
graph_sha256 from the pair fit confirm at the same seed and size, so a stale or differing build is reported (spec
decision 3). One row per process is appended to next_cost_<where>.jsonl with its run number, the process's peak (the
watchdog's child_peak_bytes, from wait4), the machine's name, the 1-minute load average at the row's start and whether
it ran inside the heavy-work lock. From the repository root, with R=docs/superpowers/results/2026-12-04-maps-next-cost:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/next_cost_all.py pi      # on the Pi: runs 1, 2 and 3
    PYTHONPATH=. python $R/next_cost_all.py smoke                           # checks the scripts run
    PYTHONPATH=. python $R/next_cost_all.py mac                             # the Mac's development run (decision 8)

`smoke`'s and `mac`'s rows are not the run's; the Mac's are used for the predictions only.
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
BUILD = HERE / "next_cost_build.py"
# C's graph_sha256 in the pair fit confirm's three runs on the Pi (results/2026-12-03-maps-pair-fit-confirm/
# pair_fit_confirm_pi.jsonl). A Graph's hash holds its floats, which differ in the last bits between the Pi and the Mac
# (the direct measurement's README), so it is handed over only on the Pi's plan.
KNOWN = {(9823, 100000): "3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622"}
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, [(seed, agents, run)])
    "pi": (6144, 3600, [(9823, 100000, 1), (9823, 100000, 2), (9823, 100000, 3)]),
    "smoke": (1024, 600, [(9741, 450, 1)]),
    "mac": (3000, 1800, [(9834, 4050, 1), (9834, 12150, 1), (9834, 36450, 1)]),
}


def main(argv: list[str]) -> None:
    if len(argv) != 1 or argv[0] not in PLANS:
        raise SystemExit(f"usage: next_cost_all.py {' | '.join(PLANS)}")
    where = argv[0]
    limit, timeout, plan = PLANS[where]
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"next_cost_{where}.jsonl", "a") as rows:
        for seed, agents, run in plan:
            sha = KNOWN.get((seed, agents)) if where == "pi" else None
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
