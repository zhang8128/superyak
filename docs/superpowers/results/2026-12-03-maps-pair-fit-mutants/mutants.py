"""Mutants of every guard the pair fit's B adds: build step 4 of docs/superpowers/specs/2026-12-03-maps-pair-fit.md.

Each mutant is one textual change to swarm/maps/partners.py in a fresh copy of the committed tree (git archive of
HEAD), tested in its own process and session by tests/swarm/test_maps_pair_fit.py; a mutant the tests don't kill is
then run through the band probe (docs/superpowers/results/2026-12-03-maps-pair-fit-band/band_probe.py). A control
copy with no change runs both first and must pass both. Every `old` must occur exactly once.

Run from the repository root: OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python
docs/superpowers/results/2026-12-03-maps-pair-fit-mutants/mutants.py <scratch directory>"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PYTHON = "/Users/kairos/Projects/superyak/engram/.venv/bin/python"
TARGET = "swarm/maps/partners.py"
TESTS = "tests/swarm/test_maps_pair_fit.py"
PROBE = "docs/superpowers/results/2026-12-03-maps-pair-fit-band/band_probe.py"
MUTANTS = [  # (name, old, new)
    ("fitting: no type check", "if not isinstance(fitting, str) or fitting not in FITTINGS:",
     "if fitting not in FITTINGS:"),
    ("fitting: no membership check", "if not isinstance(fitting, str) or fitting not in FITTINGS:",
     "if not isinstance(fitting, str):"),
    ("similarity: no check", 'if fitting == "at_once" and similarity is not st.pair_similarity_closed:', "if False:"),
    ("chunk: pairs slice one long", "part = pairs[start:start + chunk]", "part = pairs[start:start + chunk + 1]"),
    ("chunk: stations slice shifted", "stations[start:start + chunk])", "stations[start + 1:start + chunk + 1])"),
    ("chunk: loop stops one early", "for start in range(0, len(pairs), chunk):",
     "for start in range(0, len(pairs) - 1, chunk):"),
    ("fallback: not counted", "fell_back += 1", "fell_back += 0"),
    ("one station: no guard", "if sizes.min() < 2:", "if sizes.min() < 1:"),
    ("margin: sxx >= LOW", "(sxx >= SPREAD_LOW)", "True"),
    ("margin: sxx <= HIGH", "(sxx <= SPREAD_HIGH)", "True"),
    ("margin: snn >= LOW", "(snn >= SPREAD_LOW)", "True"),
    ("margin: snn <= HIGH", "(snn <= SPREAD_HIGH)", "True"),
    ("margin: far share", "(sxx > FIT_SHARE * np.add.reduceat(np.abs(far) ** 2, starts))", "True"),
    ("margin: near share", "(snn > FIT_SHARE * np.add.reduceat(np.abs(near) ** 2, starts))", "True"),
    ("margin: num share", "(np.abs(num) > NUM_SHARE * np.sqrt(sxx) * np.sqrt(snn))", "True"),
    ("margin: |u| >= LOW", "(size_u >= SPREAD_LOW)", "True"),
    ("margin: |u| <= HIGH", "(size_u <= SPREAD_HIGH)", "True"),
    ("margin: |v| >= LOW", "(size_v >= SPREAD_LOW)", "True"),
    ("margin: |v| <= HIGH", "(size_v <= SPREAD_HIGH)", "True"),
    ("constant: FIT_SHARE as V's 1e-24", "FIT_SHARE, NUM_SHARE = 1e-12, 1e-10", "FIT_SHARE, NUM_SHARE = 1e-24, 1e-10"),
    ("constant: NUM_SHARE 1e-14", "FIT_SHARE, NUM_SHARE = 1e-12, 1e-10", "FIT_SHARE, NUM_SHARE = 1e-12, 1e-14"),
    ("fallback: B's values kept", "at_once = [st.pair_similarity_closed(maps[a], maps[b]) for a, b in part]",
     "at_once = [(1 + 0j, 0j) for a, b in part]"),
]


def copy(root: Path, into: Path) -> None:
    into.mkdir(parents=True)
    archive = subprocess.run(["git", "-C", str(root), "archive", "HEAD", "swarm", "tests", PROBE],
                             check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(into)], input=archive, check=True)


def run(where: Path, args: list[str]) -> tuple[int, str]:
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=".")
    try:
        done = subprocess.run([PYTHON, "-W", "error", *args], cwd=where, env=env, capture_output=True, text=True,
                              timeout=900, start_new_session=True)
    except subprocess.TimeoutExpired:
        return -1, "timeout"
    tail = (done.stdout + done.stderr).strip().splitlines()
    return done.returncode, tail[-1] if tail else ""


def main() -> int:
    root, scratch = Path.cwd(), Path(sys.argv[1])
    if scratch.exists():
        shutil.rmtree(scratch)
    head = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True).stdout.strip()
    print(f"mutants of {TARGET} at {head}, started {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC")
    control = scratch / "control"
    copy(root, control)
    tests, probe = run(control, ["-m", "pytest", "-q", "-p", "no:cacheprovider", TESTS]), run(control, [PROBE])
    print(f"control | tests exit {tests[0]}: {tests[1]} | probe exit {probe[0]}: {probe[1]}")
    if tests[0] != 0 or probe[0] != 0:
        print("CONTROL FAILED: no mutant is run")
        return 2
    survivors = []
    for k, (name, old, new) in enumerate(MUTANTS, 1):
        where = scratch / f"m{k:02d}"
        copy(root, where)
        path = where / TARGET
        text = path.read_text()
        if text.count(old) != 1:
            print(f"m{k:02d} {name} | NOT APPLIED: found {text.count(old)} times")
            survivors.append(name)
            continue
        path.write_text(text.replace(old, new))
        tests = run(where, ["-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", TESTS])
        if tests[0] != 0:
            print(f"m{k:02d} {name} | KILLED by the tests: {tests[1]}")
        else:
            probe = run(where, [PROBE])
            verdict = "KILLED by the probe" if probe[0] != 0 else "SURVIVED"
            print(f"m{k:02d} {name} | tests pass | {verdict}: {probe[1]}")
            if probe[0] == 0:
                survivors.append(name)
        shutil.rmtree(where)
    print(f"finished {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC; {len(MUTANTS)} mutants, "
          f"{len(survivors)} survived: {survivors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
