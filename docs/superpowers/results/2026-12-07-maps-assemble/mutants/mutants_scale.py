"""Mutants of scale.graph's call after decision 6 (bc5be27f): every argument the path to 100,000 now passes.

As mutants.py, whose copy and run this uses: each mutant is one textual change to swarm/maps/scale.py in a fresh copy
of the committed tree (git archive of HEAD), tested in its own process and session, under the memory watchdog, by the
scale tests. A control copy with no change runs first and must pass. Every `old` must occur exactly once.

Run from the repository root: OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python
docs/superpowers/results/2026-12-07-maps-assemble/mutants/mutants_scale.py <scratch directory>"""
from __future__ import annotations

import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mutants import copy, run  # noqa: E402

S = "swarm/maps/scale.py"
TESTS = ["tests/swarm/test_maps_scale.py"]
CALL = 'similarity=st.pair_similarity_closed, weighing="N",\n                           fitting="layout")'
MUTANTS = [  # (name, old, new)
    ("fitting: each pair by the closed form", 'fitting="layout")', 'fitting="each")'),
    ("fitting: at once by B's gather", 'fitting="layout")', 'fitting="at_once")'),
    ("fitting: not passed", CALL, 'similarity=st.pair_similarity_closed, weighing="N")'),
    ("weighing: V, not N", 'weighing="N",\n', 'weighing="V",\n'),
    ("similarity: least squares", "similarity=st.pair_similarity_closed,", "similarity=st.pair_similarity,"),
]


def main() -> int:
    root, scratch = Path.cwd(), Path(sys.argv[1])
    if scratch.exists():
        shutil.rmtree(scratch)
    head = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True).stdout.strip()
    print(f"mutants of {S} at {head}, started {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC", flush=True)
    control = scratch / "control"
    copy(root, control)
    tests = run(control, ["-m", "pytest", "-q", "-p", "no:cacheprovider", *TESTS])
    print(f"control | tests exit {tests[0]}: {tests[1]}", flush=True)
    if tests[0] != 0:
        print("CONTROL FAILED: no mutant is run")
        return 2
    shutil.rmtree(control)
    survivors = []
    for k, (name, old, new) in enumerate(MUTANTS, 1):
        where = scratch / f"s{k:02d}"
        copy(root, where)
        path = where / S
        text = path.read_text()
        if text.count(old) != 1:
            print(f"s{k:02d} {name} | NOT APPLIED: found {text.count(old)} times", flush=True)
            survivors.append(name)
            continue
        path.write_text(text.replace(old, new))
        tests = run(where, ["-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS])
        verdict = "KILLED" if tests[0] != 0 else "SURVIVED"
        print(f"s{k:02d} {name} | {verdict} (exit {tests[0]}): {tests[1]}", flush=True)
        if tests[0] == 0:
            survivors.append(name)
        shutil.rmtree(where)
    print(f"finished {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC; {len(MUTANTS)} mutants, "
          f"{len(survivors)} survived: {survivors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
