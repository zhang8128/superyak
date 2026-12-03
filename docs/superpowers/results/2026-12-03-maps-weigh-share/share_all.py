"""The weighing's share of V's build (README.md, spec decision 7): the confirm's V and the ceiling's two stubs at one
seed and size, each in its own process under the memory watchdog, one thread for the maths libraries. V is the
development run's weigh_dev_build.py, unchanged and unshifted, which builds twice and keeps the faster, handed P's
graph_sha256 from the confirm's run 1 at the same seed and size so that a differing Graph is reported. W and WS are
the ceiling's ceiling_build.py, unchanged, two processes each, the faster kept by the scorer. One row per process is
appended to share_<where>.jsonl with its run number, the process's peak (the watchdog's child_peak_bytes, from
wait4), the machine's name, the 1-minute load average at the row's start and whether it ran inside the heavy-work
lock. From the repository root, with R=docs/superpowers/results/2026-12-03-maps-weigh-share:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/share_all.py pi       # on the Pi: run 1
    scripts/heavy.sh -- env PYTHONPATH=. python $R/share_all.py again    # runs 2 and 3, if the README's band asks
    PYTHONPATH=. python $R/share_all.py smoke                            # checks the scripts run

`again` appends to share_pi.jsonl; `smoke`'s rows are not the run's.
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
RESULTS = HERE.parent
V_SCRIPT = RESULTS / "2026-12-03-maps-weigh-dev" / "weigh_dev_build.py"  # the development run's, as committed
STUB_SCRIPT = RESULTS / "2026-12-03-maps-weigh-ceiling" / "ceiling_build.py"  # the ceiling's, as committed
P_SHA = {  # (seed, agents): P's graph_sha256 from a registered row at that cell
    (9813, 100000): "61730d336ff8ccd18c5f5f5e3dad6fa6e7c17c72158b832d9d79577fe8dd1f23",  # the confirm's run 1
}
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, seed, agents, runs)
    "pi": (6144, 3600, 9813, 100000, (1,)),
    "again": (6144, 3600, 9813, 100000, (2, 3)),
    "smoke": (1024, 600, 9701, 450, (1,)),
}


def cells(seed: int, agents: int) -> list[tuple[str, list[str]]]:
    """Each process of one run, in order: (what, [script, args...])."""
    sha = P_SHA.get((seed, agents))
    v = [str(V_SCRIPT), str(seed), str(agents), "0", "V"] + ([sha] if sha else [])
    stub = lambda s: [str(STUB_SCRIPT), str(seed), str(agents), s]  # noqa: E731
    return [("V", v), ("W", stub("W")), ("W", stub("W")), ("WS", stub("WS")), ("WS", stub("WS"))]


def main(argv: list[str]) -> None:
    if len(argv) != 1 or argv[0] not in PLANS:
        raise SystemExit(f"usage: share_all.py {' | '.join(PLANS)}")
    limit, timeout, seed, agents, runs = PLANS[argv[0]]
    where = "smoke" if argv[0] == "smoke" else "pi"
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"share_{where}.jsonl", "a") as rows:
        for run in runs:
            for what, args in cells(seed, agents):
                with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                    path = Path(out.name)
                load = round(os.getloadavg()[0], 2)
                done = run_watched([sys.executable, "-W", "error", *args],
                                   limit_bytes=limit * MB, timeout=timeout, output=path)
                text = path.read_text()
                path.unlink()
                try:
                    row = json.loads(text.strip().splitlines()[-1])
                except (IndexError, ValueError):
                    row = {"seed": seed, "agents": agents, "failed": text[-300:]}
                row.update(what=what, run=run, peak_mb=round(done.child_peak_bytes / MB, 1), killed=done.killed,
                           returncode=done.returncode, seconds=round(done.seconds, 1), machine=platform.node(),
                           limit_mb=limit, load1=load, locked="SUPERYAK_HEAVY_HELD" in os.environ)
                rows.write(json.dumps(row) + "\n")
                rows.flush()
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
