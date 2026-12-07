"""The assembly measurement (README.md; spec docs/superpowers/specs/2026-12-07-maps-assemble.md, decisions 5 and 7):
one process per run, assemble_build.py building C and D in the run's order, under the memory watchdog with one thread
for the maths libraries. Each run starts from an archive of the commit (git archive HEAD, into a fresh directory) and
runs the archive's assemble_build.py with PYTHONPATH set to the archive. On the Pi it is handed the known hashes at
seed 9823 and 100,000 agents: C's and B's (decision 2). One row per run is appended to assemble_<where>.jsonl with the
run number, the commit, the process's peak (the watchdog's child_peak_bytes, from wait4), the machine's name, the
1-minute load average at the run's start and whether it ran inside the heavy-work lock. From the repository root,
with R=docs/superpowers/results/2026-12-07-maps-assemble:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/assemble_all.py pi     # on the Pi: runs 1, 2 and 3
    PYTHONPATH=. python $R/assemble_all.py smoke                          # checks the scripts run
    PYTHONPATH=. python $R/assemble_all.py mac                            # the Mac's development run (decision 7)

The commit must be checked out with nothing changed (`git status --porcelain` empty), so the archive is what ran.
`smoke`'s and `mac`'s rows are not the measurement's; the Mac's are used for the predictions only.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from swarm.watchdog import run_watched

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]  # results, superpowers, docs, the repository
BUILD = HERE.relative_to(ROOT) / "assemble_build.py"
# C's graph_sha256 in the pair fit confirm's three runs on the Pi (built again by V, N and R in the layout's runs), and
# B's in the same confirm's three runs (decision 2). Floats differ in the last bits between the Pi and the Mac, so they
# are handed over only on the Pi's plan.
KNOWN = {(9823, 100000): ("3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622",
                          "1a1db81556ed27b7fcaf6ce497c34be009f4b8720783253592e1e93fd4e477c1")}
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, [(seed, agents, run, order)])
    "pi": (6144, 3600, [(9823, 100000, 1, "CD"), (9823, 100000, 2, "DC"), (9823, 100000, 3, "CD")]),
    "smoke": (1024, 600, [(9741, 450, 1, "CD")]),
    "mac": (3000, 1800, [(9834, 4050, 1, "CD"), (9834, 12150, 1, "DC"), (9834, 36450, 1, "CD")]),
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def archive(commit: str) -> Path:
    """A fresh directory holding the commit's files."""
    where = Path(tempfile.mkdtemp(prefix="assemble-run-"))
    files = subprocess.run(["git", "archive", commit], cwd=ROOT, check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(where)], input=files, check=True)
    return where


def main(argv: list[str]) -> None:
    if len(argv) != 1 or argv[0] not in PLANS:
        raise SystemExit(f"usage: assemble_all.py {' | '.join(PLANS)}")
    where = argv[0]
    limit, timeout, cells = PLANS[where]
    if git("status", "--porcelain"):
        raise SystemExit("the checkout has changes: commit them, so the archive is what runs")
    commit = git("rev-parse", "HEAD")
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"assemble_{where}.jsonl", "a") as rows:
        for seed, agents, run, order in cells:
            copy = archive(commit)
            known = KNOWN.get((seed, agents)) if where == "pi" else None
            args = [str(seed), str(agents), order] + (list(known) if known else [])
            with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
                path = Path(out.name)
            load = round(os.getloadavg()[0], 2)
            os.environ["PYTHONPATH"] = str(copy)
            try:
                done = run_watched([sys.executable, "-W", "error", str(copy / BUILD), *args],
                                   limit_bytes=limit * MB, timeout=timeout, output=path)
            finally:
                os.environ["PYTHONPATH"] = str(ROOT)
            text = path.read_text()
            path.unlink()
            try:
                row = json.loads(text.strip().splitlines()[-1])
            except (IndexError, ValueError):
                row = {"seed": seed, "agents": agents, "order": order, "failed": text[-300:]}
            row.update(run=run, commit=commit, peak_mb=round(done.child_peak_bytes / MB, 1), killed=done.killed,
                       returncode=done.returncode, seconds=round(done.seconds, 1), machine=platform.node(),
                       limit_mb=limit, load1=load, locked="SUPERYAK_HEAVY_HELD" in os.environ)
            shutil.rmtree(copy)
            rows.write(json.dumps(row) + "\n")
            rows.flush()
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
