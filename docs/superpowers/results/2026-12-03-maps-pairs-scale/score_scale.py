"""Score the scale runs' seven predictions (README.md) from pairs_scale_mac.jsonl, pairs_scale_pi.jsonl and
pairs_scale_pi-quiet.jsonl, as written before the run: each prints the numbers it rests on and HELD or FAILED. A run
that is missing, refused, killed or failed counts against the prediction that needs it. Written after the Mac rows and
the Pi's first rows were seen; it encodes the README's predictions and thresholds unchanged, and the README's rule for
the load on the Pi (e64f76f9): prediction 6 from the quiet rows; a kill for time under load excused for 1 and 5 when
the quiet row at that size fits; and a CHECK that the quiet rows repeat the loaded errors and pairs. From the
repository root:

    python docs/superpowers/results/2026-12-03-maps-pairs-scale/score_scale.py [mac.jsonl pi.jsonl [quiet.jsonl]]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PI_SIZES = (450, 1350, 4050, 12150, 36450, 100000)


def rows(path: Path) -> dict:
    out = {}
    if not path.exists():  # no quiet rows yet: prediction 6 fails as not yet measured
        return out
    for line in path.read_text().splitlines():
        r = json.loads(line)
        out[(r["agents"], r["arm"])] = r
    return out


def fitted(r: dict | None) -> bool:
    """The run ended by itself, placed every evaluated agent and fitted: the row has an error and nothing else wrong."""
    return (r is not None and "error" in r and "refused" not in r and "failed" not in r and r["killed"] is None
            and r["returncode"] == 0)


def show(r: dict | None) -> str:
    if r is None:
        return "missing"
    if not fitted(r):
        return f"not fitted (killed {r.get('killed')}, rc {r.get('returncode')}, {r.get('refused') or r.get('failed')})"
    return f"error {r['error']:.6f}, graph {r['graph_s']} s, fit {r['fit_s']} s, peak {r['peak_mb']} MB"


def listed(values: dict) -> str:
    return ", ".join(f"{n}: {q if q is None else round(q, 4)}" for n, q in values.items())


def verdict(n: int, ok: bool, text: str) -> bool:
    print(f"{n}. {'HELD' if ok else 'FAILED'}: {text}")
    return ok


def main(mac_path: Path, pi_path: Path, quiet_path: Path) -> None:
    mac, loaded, quiet = rows(mac_path), rows(pi_path), rows(quiet_path)

    def excused(n: int) -> bool:
        """Killed for time under load, and the quiet row at that size fits (README, e64f76f9)."""
        r = loaded.get((n, "S4"))
        return r is not None and r.get("killed") == "time" and fitted(quiet.get((n, "S4")))

    pi = {key: quiet[key] if key[1] == "S4" and excused(key[0]) else r for key, r in loaded.items()}
    s4 = [(where, n, r) for where, table in (("mac", mac), ("pi", pi)) for (n, arm), r in sorted(table.items())
          if arm == "S4"]
    bad = [f"{where} {n}: {show(r)}" for where, n, r in s4 if not fitted(r)]
    missing = [n for n in PI_SIZES if (n, "S4") not in pi]
    top = pi.get((100000, "S4"))
    peak_ok = fitted(top) and top["peak_mb"] < 4096
    verdict(1, not bad and not missing and peak_ok,
            f"S(4) runs {len(s4)}, not fitted {bad or 'none'}, Pi sizes missing {missing or 'none'}; "
            f"at 100,000: {show(top)} (under 4096 MB: {peak_ok})")

    def ratio(a, b):
        return a["error"] / b["error"] if fitted(a) and fitted(b) else None

    beats = {n: ratio(mac.get((n, "S4")), mac.get((n, "A"))) for n in (450, 1350, 4050)}
    verdict(2, all(q is not None and q <= 0.95 for q in beats.values()),
            "S(4)/A error on the Mac " + listed(beats))
    matches = {n: ratio(mac.get((n, "S4")), mac.get((n, "E"))) for n in (1350, 4050)}
    verdict(3, all(q is not None and q <= 1.05 for q in matches.values()),
            "S(4)/E error on the Mac " + listed(matches))
    s, a = mac.get((4050, "S4")), mac.get((4050, "A"))
    verdict(4, fitted(s) and fitted(a) and s["graph_s"] < a["graph_s"],
            f"graph at 4050 on the Mac: S(4) {s and s.get('graph_s')} s, A {a and a.get('graph_s')} s")

    errs = [pi[(n, "S4")]["error"] if fitted(pi.get((n, "S4"))) else None for n in PI_SIZES]
    falls = sum(1 for x, y in zip(errs, errs[1:]) if x is not None and y is not None and y < x)
    end = errs[-1] / errs[1] if errs[-1] is not None and errs[1] is not None else None
    verdict(5, falls >= 4 and end is not None and end <= 0.9,
            f"Pi S(4) errors {[e if e is None else round(e, 6) for e in errs]}: falls in {falls} of 5 steps; "
            f"100,000/1350 {end if end is None else round(end, 4)}")

    per = {n: quiet[(n, "S4")]["graph_s"] / n if fitted(quiet.get((n, "S4"))) else None for n in PI_SIZES}
    grow = per[100000] / per[4050] if per[100000] is not None and per[4050] is not None else None
    verdict(6, grow is not None and grow <= 1.5,
            "quiet Pi S(4) graph ms per agent " + ", ".join(f"{n}: {q if q is None else round(1000 * q, 3)}"
                                                   for n, q in per.items())
            + f"; 100,000/4050 {grow if grow is None else round(grow, 3)}")

    a12 = pi.get((12150, "A"))
    verdict(7, a12 is not None and a12.get("killed") == "memory",
            f"Pi A at 12,150: {show(a12) if a12 is None or fitted(a12) else 'killed ' + str(a12.get('killed'))}, "
            f"peak {a12 and a12.get('peak_mb')} MB")

    both = [n for n in PI_SIZES if fitted(loaded.get((n, "S4"))) and fitted(quiet.get((n, "S4")))]
    differ = [n for n in both if (loaded[(n, "S4")]["error"], loaded[(n, "S4")]["pairs"])
              != (quiet[(n, "S4")]["error"], quiet[(n, "S4")]["pairs"])]
    print(f"CHECK {'HELD' if not differ else 'FAILED'}: the quiet rows repeat the loaded errors and pairs at {both}; "
          f"differ at {differ or 'none'}; excused time kills {[n for n in PI_SIZES if excused(n)] or 'none'}")


if __name__ == "__main__":
    args = [Path(p) for p in sys.argv[1:]]
    defaults = [HERE / "pairs_scale_mac.jsonl", HERE / "pairs_scale_pi.jsonl", HERE / "pairs_scale_pi-quiet.jsonl"]
    main(*(args + defaults[len(args):]))
