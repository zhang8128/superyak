"""The layout measurement (README.md; spec docs/superpowers/specs/2026-12-06-maps-layout.md, decisions 6 and 8): one
process per run, layout_build.py building V, N and R in the run's order, under the memory watchdog with one thread for
the maths libraries. Each run starts from an archive of the commit (git archive HEAD, into a fresh directory), builds
R's library there with `cargo build --offline --release` into a target directory of its own inside the archive
(CARGO_TARGET_DIR, which must not exist before), and runs the archive's layout_build.py with PYTHONPATH set to the
archive, handing it the library's absolute path. On the Pi it is handed the known graph_sha256 at seed 9823 and 100,000
agents (decision 3). One row per run is appended to layout_<where>.jsonl with the run number, the commit, the tree hash
of swarm/native/weigh in it, the process's peak (the watchdog's child_peak_bytes, from wait4), the machine's name, the
1-minute load average at the run's start and whether it ran inside the heavy-work lock. From the repository root, with
R=docs/superpowers/results/2026-12-06-maps-layout:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/layout_all.py pi     # on the Pi: runs 1, 2 and 3
    PYTHONPATH=. python $R/layout_all.py smoke                          # checks the scripts run
    PYTHONPATH=. python $R/layout_all.py mac                            # the Mac's development run (decision 8)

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
BUILD = HERE.relative_to(ROOT) / "layout_build.py"
CRATE = Path("swarm/native/weigh")
LIBRARY = "libweigh.dylib" if sys.platform == "darwin" else "libweigh.so"
# C's graph_sha256 in the pair fit confirm's three runs on the Pi, which V built again in the next cost's three runs
# (results/2026-12-04-maps-next-cost/next_cost_pi.jsonl). Floats differ in the last bits between the Pi and the Mac,
# so it is handed over only on the Pi's plan.
KNOWN = {(9823, 100000): "3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622"}
MB = 2 ** 20
PLANS = {  # where: (limit in MB, timeout in s, [(seed, agents, run, order)])
    "pi": (6144, 3600, [(9823, 100000, 1, "VNR"), (9823, 100000, 2, "NRV"), (9823, 100000, 3, "RVN")]),
    "smoke": (1024, 600, [(9741, 450, 1, "VNR")]),
    "mac": (3000, 1800, [(9834, 4050, 1, "VNR"), (9834, 12150, 1, "NRV"), (9834, 36450, 1, "RVN")]),
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def cargo() -> str:
    return shutil.which("cargo") or str(Path.home() / ".cargo" / "bin" / "cargo")


def archive(commit: str) -> Path:
    """A fresh directory holding the commit's files, and R's library built in it."""
    where = Path(tempfile.mkdtemp(prefix="layout-run-"))
    files = subprocess.run(["git", "archive", commit], cwd=ROOT, check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(where)], input=files, check=True)
    target = where / CRATE / "target"
    if target.exists():
        raise SystemExit(f"{target} exists before the build")
    subprocess.run([cargo(), "build", "--offline", "--release"], cwd=where / CRATE, check=True,
                   env=dict(os.environ, CARGO_TARGET_DIR=str(target)))
    return where


def main(argv: list[str]) -> None:
    if len(argv) != 1 or argv[0] not in PLANS:
        raise SystemExit(f"usage: layout_all.py {' | '.join(PLANS)}")
    where = argv[0]
    limit, timeout, cells = PLANS[where]
    if git("status", "--porcelain"):
        raise SystemExit("the checkout has changes: commit them, so the archive is what runs")
    commit = git("rev-parse", "HEAD")
    tree = git("rev-parse", f"{commit}:{CRATE}")
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with open(HERE / f"layout_{where}.jsonl", "a") as rows:
        for seed, agents, run, order in cells:
            copy = archive(commit)
            library = copy / CRATE / "target" / "release" / LIBRARY
            known = KNOWN.get((seed, agents)) if where == "pi" else None
            args = [str(seed), str(agents), order, str(library)] + ([known] if known else [])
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
            row.update(run=run, commit=commit, weigh_tree=tree, peak_mb=round(done.child_peak_bytes / MB, 1),
                       killed=done.killed, returncode=done.returncode, seconds=round(done.seconds, 1),
                       machine=platform.node(), limit_mb=limit, load1=load,
                       locked="SUPERYAK_HEAVY_HELD" in os.environ)
            shutil.rmtree(copy)
            rows.write(json.dumps(row) + "\n")
            rows.flush()
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
