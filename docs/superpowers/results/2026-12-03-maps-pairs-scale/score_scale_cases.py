"""Made-up rows for score_scale.py: each case names the predictions (and CHECK) it should fail, and nothing else. From
the repository root, with any empty scratch folder:

    python docs/superpowers/results/2026-12-03-maps-pairs-scale/score_scale_cases.py <scratch dir> \
        docs/superpowers/results/2026-12-03-maps-pairs-scale/score_scale.py
"""
import copy, json, subprocess, sys
T, SCORER = sys.argv[1], sys.argv[2]
SIZES = (450, 1350, 4050, 12150, 36450, 100000)
def row(n, arm, err, graph, peak=100.0, killed=None, rc=0, pairs=7):
    return {"agents": n, "arm": arm, "placed": n, "pairs": pairs, "graph_s": graph, "fit_s": 1.0, "error": err,
            "peak_mb": peak, "killed": killed, "returncode": rc}
MAC = [row(n, a, {"A": 1.0, "E": 0.80, "S4": 0.81}[a], {"A": 10.0, "E": 30.0, "S4": 5.0}[a])
       for n in (450, 1350, 4050) for a in ("A", "E", "S4")]
PI = [row(n, "S4", 1.0 - 0.05 * i, n * 0.007) for i, n in enumerate(SIZES)]
PI.append({"agents": 12150, "arm": "A", "peak_mb": 6200.0, "killed": "memory", "returncode": -9, "failed": ""})
QUIET = [row(n, "S4", 1.0 - 0.05 * i, n * 0.005) for i, n in enumerate(SIZES)]
def killed(r, how):
    r.update(killed=how, returncode=-9, failed="")
    for k in ("error", "graph_s", "fit_s", "pairs", "placed"):
        r.pop(k, None)
def case(name, expect, pi_fix=None, quiet_fix=None, quiet=True, mac_fix=None, a12=None):
    pi, qu, mac = copy.deepcopy(PI), copy.deepcopy(QUIET), copy.deepcopy(MAC)
    if mac_fix:
        (n, arm), f = mac_fix
        f(next(r for r in mac if r["agents"] == n and r["arm"] == arm))
    if a12:
        a12(next(r for r in pi if r["agents"] == 12150 and r["arm"] == "A"))
    for fix, rows in ((pi_fix, pi), (quiet_fix, qu)):
        if fix:
            n, f = fix
            f(next(r for r in rows if r["agents"] == n and r["arm"] == "S4"))
    files = {"mac": mac, "pi": pi, "quiet": qu}
    for f, rs in files.items():
        with open(f"{T}/{f}.jsonl", "w") as h:
            h.write("".join(json.dumps(r) + "\n" for r in rs))
    args = [f"{T}/mac.jsonl", f"{T}/pi.jsonl"] + ([f"{T}/quiet.jsonl"] if quiet else [f"{T}/none.jsonl"])
    out = subprocess.run([sys.executable, "-W", "error", SCORER, *args], capture_output=True, text=True)
    failed = sorted(l.split()[0].rstrip(".") for l in out.stdout.splitlines() if "FAILED" in l)
    ok = failed == sorted(expect) and not out.stderr
    print("ok  " if ok else "BAD ", name.ljust(46), "failed", failed, "expected", sorted(expect), out.stderr[-300:])
    return ok
results = [
    case("all hold", []),
    case("loaded 100,000 killed for time, quiet fits", [], pi_fix=(100000, lambda r: killed(r, "time"))),
    case("loaded 100,000 killed for memory, quiet fits", ["1", "5"], pi_fix=(100000, lambda r: killed(r, "memory"))),
    case("loaded 100,000 killed for time, quiet too", ["1", "5", "6"], pi_fix=(100000, lambda r: killed(r, "time")),
         quiet_fix=(100000, lambda r: killed(r, "time"))),
    case("quiet 100,000 twice as slow per agent", ["6"], quiet_fix=(100000, lambda r: r.update(graph_s=1000.0))),
    case("loaded 100,000 slow, quiet fine", [], pi_fix=(100000, lambda r: r.update(graph_s=5000.0))),
    case("quiet error differs from loaded", ["CHECK"], quiet_fix=(36450, lambda r: r.update(error=0.5))),
    case("quiet pairs differ from loaded", ["CHECK"], quiet_fix=(12150, lambda r: r.update(pairs=8))),
    case("no quiet rows yet", ["6"], quiet=False),
    case("loaded 100,000 killed for time, no quiet rows yet", ["1", "5", "6"],
         pi_fix=(100000, lambda r: killed(r, "time")), quiet=False),
    case("Mac A at 450 error 0.84 (S4 0.964 of it)", ["2"], mac_fix=((450, "A"), lambda r: r.update(error=0.84))),
    case("Mac E at 4050 error 0.76 (S4 1.066 of it)", ["3"], mac_fix=((4050, "E"), lambda r: r.update(error=0.76))),
    case("Mac S4 graph at 4050 slower than A", ["4"], mac_fix=((4050, "S4"), lambda r: r.update(graph_s=11.0))),
    case("Pi A at 12,150 fits", ["7"], a12=lambda r: r.update(killed=None, returncode=0, error=1.0, graph_s=1.0,
                                                          fit_s=1.0, failed=None, pairs=7, placed=12150)),
]
print(sum(results), "of", len(results), "cases as expected")
