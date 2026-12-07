"""Mutants of every guard arm D adds: decision 3 of docs/superpowers/specs/2026-12-07-maps-assemble.md.

Each mutant is one textual change to swarm/maps/partners.py or swarm/maps/layout.py in a fresh copy of the committed
tree (git archive of HEAD), tested in its own process and session, under the memory watchdog, by the assembly, pair
fit and layout tests. A control copy with no change runs first and must pass. Every `old` must occur exactly once.

Run from the repository root: OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python
docs/superpowers/results/2026-12-07-maps-assemble/mutants/mutants.py <scratch directory>"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PYTHON = "/Users/kairos/Projects/superyak/engram/.venv/bin/python"
P, L = "swarm/maps/partners.py", "swarm/maps/layout.py"
TESTS = ["tests/swarm/test_maps_assemble.py", "tests/swarm/test_maps_pair_fit.py", "tests/swarm/test_maps_layout.py"]
WATCH = ["-m", "swarm.watchdog", "--limit-mb", "3000", "--timeout", "600", "--", PYTHON, "-W", "error"]
MUTANTS = [  # (file, name, old, new)
    (P, "fitting: layout not listed", 'FITTINGS = ("each", "at_once", "layout")', 'FITTINGS = ("each", "at_once")'),
    (P, "similarity: checked for at_once only", 'if fitting != "each" and similarity is not',
     'if fitting == "at_once" and similarity is not'),
    (P, "layout: built every call", "layout.fitted(laid if laid is not None else layout.build(maps)",
     "layout.fitted(layout.build(maps)"),
    (P, "layout: never built for the fit", "layout.fitted(laid if laid is not None else layout.build(maps)",
     "layout.fitted(laid"),
    (P, "arm: layout fitted as at_once", 'if fitting == "at_once":\n            stations',
     'if fitting != "each":\n            stations'),
    (P, "sums: one station passes", "if sizes.min() < 2:  # one station fixes no frame\n",
     "if sizes.min() < 1:  # one station fixes no frame\n"),
    (P, "sums: no station guard", "if sizes.min() < 2:  # one station fixes no frame\n",
     "if False:  # one station fixes no frame\n"),
    (L, "names: np.asarray", "names = np.fromiter(lay.stations, dtype=object, count=len(lay.stations))",
     "names = np.asarray(lay.stations)"),
    (L, "fallback: not counted", "fell_back += 1", "fell_back += 0"),
    (L, "fallback: D's values kept", "at_once = [st.pair_similarity_closed(maps[a], maps[b]) for a, b in part]",
     "at_once = [(1 + 0j, 0j) for a, b in part]"),
    (L, "chunk: loop stops one early", "for begin in range(0, len(pairs), chunk):",
     "for begin in range(0, len(pairs) - 1, chunk):"),
    (L, "names: split at the wrong places", "np.cumsum(sizes[:-1])", "np.cumsum(sizes[1:])"),
    (L, "rows: near side unchecked", "if (np.diff(key_a) <= 0).any() or (np.diff(key_b) <= 0).any():",
     "if (np.diff(key_b) <= 0).any():"),
    (L, "rows: far side unchecked", "if (np.diff(key_a) <= 0).any() or (np.diff(key_b) <= 0).any():",
     "if (np.diff(key_a) <= 0).any():"),
    (L, "rows: near side may repeat a code", "(np.diff(key_a) <= 0)", "(np.diff(key_a) < 0)"),
    (L, "rows: far side may repeat a code", "(np.diff(key_b) <= 0)", "(np.diff(key_b) < 0)"),
    (L, "search: past the end kept", "hit = where < len(key_b)", "hit = where <= len(key_b)"),
    (L, "search: no key match", "hit[hit] = key_b[where[hit]] == key_a[hit]", "hit[hit] = True"),
    (L, "sizes: no minlength", "np.bincount(item_a[hit], minlength=len(part))", "np.bincount(item_a[hit])"),
    (L, "rows: each agent's start only", "np.repeat(start - first, size)", "np.repeat(start, size)"),
    (L, "keys: by code alone", "key_a = item_a * len(lay.stations) + lay.code[at_a]", "key_a = lay.code[at_a]"),
    (L, "far side: near's entries", "lay.pos[at_b[where[hit]]]", "lay.pos[at_a[hit]]"),
]


def copy(root: Path, into: Path) -> None:
    into.mkdir(parents=True)
    archive = subprocess.run(["git", "-C", str(root), "archive", "HEAD", "swarm", "tests"],
                             check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(into)], input=archive, check=True)


def run(where: Path, args: list[str]) -> tuple[int, str]:
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=".")
    try:
        done = subprocess.run([PYTHON, "-W", "error", *WATCH, *args], cwd=where, env=env, capture_output=True,
                              text=True, timeout=900, start_new_session=True)
    except subprocess.TimeoutExpired:
        return -1, "timeout"
    lines = (done.stdout + done.stderr).strip().splitlines()
    said = [x for x in lines if " passed" in x or " failed" in x or " error" in x]
    return done.returncode, (said[-1] if said else lines[-1] if lines else "")


def main() -> int:
    root, scratch = Path.cwd(), Path(sys.argv[1])
    if scratch.exists():
        shutil.rmtree(scratch)
    head = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True).stdout.strip()
    print(f"mutants of {P} and {L} at {head}, started {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC", flush=True)
    control = scratch / "control"
    copy(root, control)
    tests = run(control, ["-m", "pytest", "-q", "-p", "no:cacheprovider", *TESTS])
    print(f"control | tests exit {tests[0]}: {tests[1]}", flush=True)
    if tests[0] != 0:
        print("CONTROL FAILED: no mutant is run")
        return 2
    shutil.rmtree(control)
    survivors = []
    for k, (target, name, old, new) in enumerate(MUTANTS, 1):
        where = scratch / f"m{k:02d}"
        copy(root, where)
        path = where / target
        text = path.read_text()
        if text.count(old) != 1:
            print(f"m{k:02d} {name} | NOT APPLIED: found {text.count(old)} times", flush=True)
            survivors.append(name)
            continue
        path.write_text(text.replace(old, new))
        tests = run(where, ["-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS])
        verdict = "KILLED" if tests[0] != 0 else "SURVIVED"
        print(f"m{k:02d} {name} | {verdict} (exit {tests[0]}): {tests[1]}", flush=True)
        if tests[0] == 0:
            survivors.append(name)
        shutil.rmtree(where)
    print(f"finished {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC; {len(MUTANTS)} mutants, "
          f"{len(survivors)} survived: {survivors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
