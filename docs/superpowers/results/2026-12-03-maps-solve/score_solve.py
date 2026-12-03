"""Score the iterative solve's seven predictions (README.md) from solve_confirm_mac.jsonl and solve_confirm_pi.jsonl, as
written before the run: each prints the numbers it rests on and HELD or FAILED, and the Jacobi decision prints last. A
planned row that is missing, refused, killed, failed or run more than once counts against every prediction that needs
it. Written after the Mac rows finished and before they were read; it encodes the README's predictions and thresholds
unchanged. The rule for a row run more than once came after (Rio Grande's review, 12-03), before any Pi row existed:
the runner appends, so a rerun after a kill would otherwise replace the kill. So did the NO DIRECT ANSWER line
(Rio Grande, 40023a22), a description and not a prediction: where the Pi has no direct answer, do C's and C0's errors
agree, to prediction 1's 1e-8? From the repository root:

    python docs/superpowers/results/2026-12-03-maps-solve/score_solve.py [mac.jsonl [pi.jsonl]]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLANS = {  # solve_confirm_all.py's plans, without its runner: (seed, agents, arms)
    "mac": [(seed, n, ("D", "C", "C0")) for seed in (9701, 9702) for n in (450, 1350, 4050, 12150)],
    "pi": [(9701, n, (("D",) if n <= 12150 else ()) + ("C", "C0")) for n in (450, 1350, 4050, 12150, 36450, 100000)],
}


def rows(path: Path) -> dict:
    out: dict = {}
    if path.exists():  # no Pi rows yet: what needs them fails as not yet measured
        for line in path.read_text().splitlines():
            r = json.loads(line)
            key = (r["seed"], r["agents"], r["arm"])
            out[key] = {**r, "failed": "run more than once"} if key in out else r  # neither run is chosen
    return out


def fitted(r: dict | None) -> bool:
    return (r is not None and "error" in r and "refused" not in r and "failed" not in r and r.get("killed") is None
            and r.get("returncode") == 0)


def iterations(r: dict) -> list:
    return [c[0] for c in r.get("calls", [])]


def verdict(n: int, ok: bool, text: str) -> bool:
    print(f"{n}. {'HELD' if ok else 'FAILED'}: {text}")
    return ok


def main(mac_path: Path, pi_path: Path) -> None:
    table = {"mac": rows(mac_path), "pi": rows(pi_path)}
    again = [f"{w} {s} {n} {a}" for w in table for (s, n, a), r in table[w].items()
             if r.get("failed") == "run more than once"]
    print(f"RUN MORE THAN ONCE: {again or 'none'}")

    def get(where, seed, n, arm):
        return table[where].get((seed, n, arm))

    planned = [(where, seed, n, arm) for where, plan in PLANS.items() for seed, n, arms in plan for arm in arms]
    cg_rows = [k for k in planned if k[3] != "D"]

    gaps, bad = [], []
    for where, seed, n, arm in cg_rows:
        if "D" in dict(((s, m), a) for s, m, a in PLANS[where])[(seed, n)]:
            d, r = get(where, seed, n, "D"), get(where, seed, n, arm)
            if fitted(d) and fitted(r):
                gaps.append(abs(r["error"] / d["error"] - 1))
            else:
                bad.append(f"{where} {seed} {n} {arm}")
    verdict(1, not bad and bool(gaps) and max(gaps) <= 1e-8,
            f"{len(gaps)} pairs, largest |error/D - 1| {max(gaps) if gaps else None}; not both fitted: {bad or 'none'}")

    unfit = [f"{w} {s} {n} {a}" for w, s, n, a in cg_rows if not fitted(get(w, s, n, a))]
    residuals = [c[1] for w, s, n, a in cg_rows if fitted(get(w, s, n, a)) for c in get(w, s, n, a)["calls"]]
    verdict(2, not unfit and bool(residuals) and max(residuals) <= 1e-10,
            f"CG rows not fitted: {unfit or 'none'}; {len(residuals)} calls, largest residual "
            f"{max(residuals) if residuals else None}")

    ok3, ok4, parts3, parts4 = True, True, [], []
    for seed in (9701, 9702):
        d4, c4 = get("mac", seed, 4050, "D"), get("mac", seed, 4050, "C")
        d12, c12 = get("mac", seed, 12150, "D"), get("mac", seed, 12150, "C")
        if all(fitted(r) for r in (d4, c4, d12, c12)):
            ratio = d12["fit_s"] / c12["fit_s"]
            ok3 &= c4["fit_s"] < d4["fit_s"] and c12["fit_s"] < d12["fit_s"] and ratio >= 4
            parts3.append(f"seed {seed}: 4050 C {c4['fit_s']} vs D {d4['fit_s']} s, 12150 D/C {round(ratio, 3)}")
            share = c12["peak_mb"] / d12["peak_mb"]
            ok4 &= share <= 0.5
            parts4.append(f"seed {seed}: 12150 C {c12['peak_mb']} MB / D {d12['peak_mb']} MB = {round(share, 3)}")
        else:
            ok3 = ok4 = False
            parts3.append(f"seed {seed}: a row not fitted")
            parts4.append(f"seed {seed}: a row not fitted")
    verdict(3, ok3, "; ".join(parts3))
    verdict(4, ok4, "; ".join(parts4))

    c4, c100 = get("pi", 9701, 4050, "C"), get("pi", 9701, 100000, "C")
    if fitted(c4) and fitted(c100) and len(iterations(c4)) == len(iterations(c100)) == 2:
        grow = [b / a for a, b in zip(iterations(c4), iterations(c100))]
        verdict(5, all(g <= 2 for g in grow), f"Pi C iterations 4050 {iterations(c4)}, 100,000 {iterations(c100)}; "
                f"ratios {[round(g, 3) for g in grow]}")
    else:
        verdict(5, False, "Pi C rows at 4050 and 100,000 not both fitted")

    shares, ok6 = [], True
    for n in (4050, 12150, 36450, 100000):
        r = get("pi", 9701, n, "C")
        if fitted(r):
            q = r["fit_s"] / r["graph_s"]
            ok6 &= q <= 0.2
            shares.append(f"{n}: {round(q, 4)} (load {r.get('load1')})")
        else:
            ok6 = False
            shares.append(f"{n}: not fitted")
    verdict(6, ok6, "Pi C fit_s / graph_s " + ", ".join(shares))

    fewer, missing7 = [], []
    for where, plan in PLANS.items():
        for seed, n, _ in plan:
            c, c0 = get(where, seed, n, "C"), get(where, seed, n, "C0")
            if fitted(c) and fitted(c0):
                fewer.append(sum(iterations(c)) < sum(iterations(c0)))
            else:
                missing7.append(f"{where} {seed} {n}")
    ties, ok7 = [], not missing7 and bool(fewer) and all(fewer)
    for where, seed, n in [("mac", 9701, 12150), ("mac", 9702, 12150), ("pi", 9701, 100000)]:
        c, c0 = get(where, seed, n, "C"), get(where, seed, n, "C0")
        if fitted(c) and fitted(c0):
            q = c["fit_s"] / c0["fit_s"]
            ok7 &= abs(q - 1) <= 0.15
            ties.append(f"{where} {seed} {n}: C/C0 {round(q, 3)} (loads {c.get('load1')}, {c0.get('load1')})")
        else:
            ok7 = False
            ties.append(f"{where} {seed} {n}: not both fitted")
    verdict(7, ok7, f"C fewer iterations than C0 in {sum(fewer)} of {len(fewer)} rows, missing {missing7 or 'none'}; "
            + "; ".join(ties))

    unfitted, differ, agree, gaps = [], [], [], []
    for n in (36450, 100000):  # the Pi's sizes without a D row
        c, c0 = get("pi", 9701, n, "C"), get("pi", 9701, n, "C0")
        if fitted(c) and fitted(c0):
            gap = abs(c0["error"] / c["error"] - 1)
            (agree if gap <= 1e-8 else differ).append(str(n))
            gaps.append(f"{n}: {gap:.3g}")
        else:
            unfitted.append(str(n))
    parts = ([f"not both fitted at {' and '.join(unfitted)}"] if unfitted else []) + (
        [f"C and C0 do not agree within 1e-8 at {' and '.join(differ)}"] if differ else []) + (
        [f"C and C0 agree within 1e-8 at {' and '.join(agree)}"] if agree else [])
    print(f"NO DIRECT ANSWER: {'; '.join(parts)} (described, not predicted; |C0/C - 1| {gaps or 'none'})")

    c, c0 = get("pi", 9701, 100000, "C"), get("pi", 9701, 100000, "C0")
    if fitted(c) and fitted(c0):
        keeps = c["fit_s"] <= 0.85 * c0["fit_s"]
        print(f"JACOBI: C {c['fit_s']} s vs C0 {c0['fit_s']} s at 100,000 on the Pi: "
              + ("keeps its place as CG's default" if keeps else "no gain of 15%; the default becomes jacobi=False"))
    else:
        print("JACOBI: not decided: the Pi's 100,000 rows are not both fitted")


if __name__ == "__main__":
    args = [Path(p) for p in sys.argv[1:]]
    defaults = [HERE / "solve_confirm_mac.jsonl", HERE / "solve_confirm_pi.jsonl"]
    main(*(args + defaults[len(args):]))
