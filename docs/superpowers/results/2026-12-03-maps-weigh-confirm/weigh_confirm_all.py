"""The weighing's confirm (README.md): the development run's weigh_dev_build.py, unchanged and unshifted, once per run,
size and arm, each in its own process under the memory watchdog, one thread for the maths libraries. At each size P
runs first, and its graph_sha256 is handed to A and V, which must build the same Graph. One row per process is appended
to weigh_confirm_<where>.jsonl with its run number, the process's peak (the watchdog's child_peak_bytes, from wait4),
the machine's name, the 1-minute load average at the row's start and whether it ran inside the heavy-work lock. From
the repository root, with R=docs/superpowers/results/2026-12-03-maps-weigh-confirm:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/weigh_confirm_all.py pi            # on the Pi: run 1
    scripts/heavy.sh -- env PYTHONPATH=. python $R/weigh_confirm_all.py again 100000  # decision 8's runs 2 and 3
    PYTHONPATH=. python $R/weigh_confirm_all.py smoke                                 # checks the scripts run

`again` appends to weigh_confirm_pi.jsonl; `smoke`'s rows are not the run's.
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
SCRIPT = HERE.parent / "2026-12-03-maps-weigh-dev" / "weigh_dev_build.py"  # the development run's, as committed
MB = 2 ** 20
ARMS = ("P", "A", "V")
PLANS = {  # where: (limit in MB, timeout in s, seed, sizes, runs)
    "pi": (6144, 3600, 9813, (36450, 100000), (1,)),
    "smoke": (1024, 600, 9701, (450,), (1,)),
}


def plan(argv: list[str]) -> tuple[str, int, int, int, tuple, tuple]:
    """The rows' file name, then the plan's limit, timeout, seed, sizes and runs."""
    if argv[:1] == ["again"] and len(argv) == 2 and argv[1] in {str(n) for n in PLANS["pi"][3]}:
        limit, timeout, seed, _, _ = PLANS["pi"]
        return "pi", limit, timeout, seed, (int(argv[1]),), (2, 3)
    if len(argv) == 1 and argv[0] in PLANS:
        return (argv[0], *PLANS[argv[0]])
    again = " | ".join(f"again {n}" for n in PLANS["pi"][3])
    raise SystemExit(f"usage: weigh_confirm_all.py {' | '.join(PLANS)} | {again}")


def main(argv: list[str]) -> None:
    where, limit, timeout, seed, sizes, runs = plan(argv)
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"weigh_confirm_{where}.jsonl", "a") as rows:
        for run in runs:
            for agents in sizes:
                p_sha = None
                for arm in ARMS:
                    args = [str(seed), str(agents), "0", arm] + ([p_sha] if p_sha else [])
                    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                        path = Path(out.name)
                    load = round(os.getloadavg()[0], 2)
                    done = run_watched([sys.executable, "-W", "error", str(SCRIPT), *args],
                                       limit_bytes=limit * MB, timeout=timeout, output=path)
                    text = path.read_text()
                    path.unlink()
                    try:
                        row = json.loads(text.strip().splitlines()[-1])
                    except (IndexError, ValueError):
                        row = {"seed": seed, "agents": agents, "shift": "0", "arm": arm, "failed": text[-300:]}
                    row.update(run=run, peak_mb=round(done.child_peak_bytes / MB, 1), killed=done.killed,
                               returncode=done.returncode, seconds=round(done.seconds, 1), machine=platform.node(),
                               limit_mb=limit, load1=load, locked="SUPERYAK_HEAVY_HELD" in os.environ)
                    if arm == "P":
                        p_sha = row.get("graph_sha256")
                    rows.write(json.dumps(row) + "\n")
                    rows.flush()
                    print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
