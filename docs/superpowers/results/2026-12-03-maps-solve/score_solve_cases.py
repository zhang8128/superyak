"""Made-up rows for score_solve.py: a base where every prediction holds, then one change per case and the verdicts it
must give. Exits 1 if any case gives other verdicts. From the repository root:

    python docs/superpowers/results/2026-12-03-maps-solve/score_solve_cases.py
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


score = load("score_solve", HERE / "score_solve.py")


def base() -> dict:
    out = {}
    for where, plan in score.PLANS.items():
        for seed, n, arms in plan:
            for arm in arms:
                k = 50 + n // 10000
                row = {"seed": seed, "agents": n, "arm": arm, "graph_s": n * 1e-3, "killed": None, "returncode": 0,
                       "load1": 0.1}
                if arm == "D":
                    row.update(fit_s=0.01 * (n / 450) ** 1.5, peak_mb=100 + n * 0.07, error=1e-3)
                elif arm == "C":
                    row.update(fit_s=1e-3 * n / 450, peak_mb=50 + n * 0.01, error=1e-3 * (1 + 1e-10),
                               calls=[[k, 1e-12], [k + 5, 1e-12]])
                else:
                    row.update(fit_s=1.05e-3 * n / 450, peak_mb=50 + n * 0.01, error=1e-3 * (1 - 1e-10),
                               calls=[[k + 20, 1e-12], [k + 25, 1e-12]])
                out[(where, seed, n, arm)] = row
    return out


def run(table: dict, pi: bool = True) -> tuple[dict, str]:
    with tempfile.TemporaryDirectory() as d:
        paths = {w: Path(d) / f"{w}.jsonl" for w in ("mac", "pi")}
        for where, path in paths.items():
            if where == "pi" and not pi:
                continue
            path.write_text("".join(json.dumps(r) + "\n" for k, r in table.items() if k[0] == where))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            score.main(paths["mac"], paths["pi"])
    text = out.getvalue()
    verdicts = {int(m.group(1)): m.group(2) for m in re.finditer(r"^(\d)\. (HELD|FAILED)", text, re.M)}
    return verdicts, text


def change(edit):
    t = base()
    edit(t)
    return t


ALL_HELD = {n: "HELD" for n in range(1, 8)}


def expect(failed: set) -> dict:
    return {n: ("FAILED" if n in failed else "HELD") for n in range(1, 8)}


def drop(t, key):
    del t[key]


def run_twice(t, key, first):
    """The runner appends: a row run again lands after the first. The first's key gets a fifth part only so that this
    table can hold both; run() writes both under the same seed, agents and arm."""
    second = t.pop(key)
    t[key + ("first",)] = {**second, **first}
    t[key] = second


def scale_c_and_c0(t, where, seed, n, fit):
    t[(where, seed, n, "C")]["fit_s"] = fit
    t[(where, seed, n, "C0")]["fit_s"] = fit * 1.05


CASES = [
    ("base", base(), True, ALL_HELD, "default becomes jacobi=False"),
    ("an error 2e-8 off D's", change(lambda t: t[("mac", 9702, 1350, "C")].update(error=1e-3 * (1 + 2e-8))), True,
     expect({1}), "jacobi=False"),
    ("a D row missing", change(lambda t: drop(t, ("pi", 9701, 12150, "D"))), True, expect({1}), "jacobi=False"),
    ("a residual of 2e-10", change(lambda t: t[("pi", 9701, 1350, "C0")]["calls"][1].__setitem__(1, 2e-10)), True,
     expect({2}), "jacobi=False"),
    ("C killed at 100,000", change(lambda t: t[("pi", 9701, 100000, "C")].update(killed="time", returncode=-9)), True,
     expect({2, 5, 6, 7}), "not decided"),
    ("only 3x faster at 12,150", change(lambda t: scale_c_and_c0(t, "mac", 9701, 12150,
                                                                 t[("mac", 9701, 12150, "D")]["fit_s"] / 3)), True,
     expect({3}), "jacobi=False"),
    ("C slower at 4,050", change(lambda t: scale_c_and_c0(t, "mac", 9702, 4050,
                                                          t[("mac", 9702, 4050, "D")]["fit_s"] + 0.01)), True,
     expect({3}), "jacobi=False"),
    ("C's peak 0.6 of D's", change(lambda t: t[("mac", 9701, 12150, "C")].update(
        peak_mb=0.6 * t[("mac", 9701, 12150, "D")]["peak_mb"])), True, expect({4}), "jacobi=False"),
    ("iterations up 2.02x", change(lambda t: (t[("pi", 9701, 100000, "C")].update(calls=[[101, 1e-12], [65, 1e-12]]),
                                              t[("pi", 9701, 100000, "C0")].update(calls=[[121, 1e-12], [85, 1e-12]]))),
     True, expect({5}), "jacobi=False"),
    ("the fit 0.25 of the graph", change(lambda t: t[("pi", 9701, 36450, "C")].update(fit_s=0.25 * 36.45)), True,
     expect({6}), "jacobi=False"),
    ("C0 no more iterations", change(lambda t: t[("mac", 9702, 450, "C0")].update(
        calls=copy.deepcopy(t[("mac", 9702, 450, "C")]["calls"]))), True, expect({7}), "jacobi=False"),
    ("Jacobi 1.3x faster", change(lambda t: t[("pi", 9701, 100000, "C0")].update(
        fit_s=1.3 * t[("pi", 9701, 100000, "C")]["fit_s"])), True, expect({7}), "keeps its place"),
    ("Jacobi 1.1x faster", change(lambda t: t[("pi", 9701, 100000, "C0")].update(
        fit_s=1.1 * t[("pi", 9701, 100000, "C")]["fit_s"])), True, ALL_HELD, "jacobi=False"),
    ("a refused C row", change(lambda t: t[("mac", 9701, 450, "C")].update(refused="fit: made up")), True,
     expect({1, 2, 7}), "jacobi=False"),
    ("no Pi rows yet", base(), False, expect({1, 2, 5, 6, 7}), "not decided"),
    ("C at 100,000 killed, then run again", change(lambda t: run_twice(t, ("pi", 9701, 100000, "C"),
                                                                       {"killed": "time", "returncode": -9})), True,
     expect({2, 5, 6, 7}), "not decided"),
    ("a Mac C0 row run twice, both fitted", change(lambda t: run_twice(t, ("mac", 9701, 450, "C0"), {})), True,
     expect({1, 2, 7}), "jacobi=False"),
    # Not a prediction (Rio Grande, 40023a22): where the Pi has no direct answer, do C's and C0's errors agree?
    ("C and C0 agree with no direct answer", base(), True, ALL_HELD, "NO DIRECT ANSWER: C and C0 agree within 1e-8 "
     "at 36450 and 100000"),
    ("C0 2e-8 off C at 100,000", change(lambda t: t[("pi", 9701, 100000, "C0")].update(
        error=t[("pi", 9701, 100000, "C")]["error"] * (1 + 2e-8))), True, ALL_HELD,
     "NO DIRECT ANSWER: C and C0 do not agree within 1e-8 at 100000"),
    ("C0 killed at 36,450", change(lambda t: t[("pi", 9701, 36450, "C0")].update(killed="memory", returncode=-9)),
     True, expect({2, 7}), "NO DIRECT ANSWER: not both fitted at 36450"),
]


def main() -> int:
    wrong = 0
    runner = load("solve_confirm_all", HERE / "solve_confirm_all.py")
    same = {w: [(s, n, tuple(a)) for s, n, a in p] for w, p in score.PLANS.items()} == {
        w: [(s, n, tuple(a)) for s, n, a in runner.PLANS[w][2]] for w in ("mac", "pi")}
    print(f"{'ok' if same else 'WRONG'}: the scorer's plans are solve_confirm_all.py's")
    wrong += not same
    for name, table, pi, want, jacobi in CASES:
        got, text = run(table, pi)
        ok = got == want and jacobi in text
        wrong += not ok
        detail = "" if ok else f": got {got}, jacobi line in text: {jacobi in text}"
        print(f"{'ok' if ok else 'WRONG'}: {name}{detail}")
    print(f"{len(CASES) + 1 - wrong} of {len(CASES) + 1} cases as expected")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
