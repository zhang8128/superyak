"""The arithmetic behind README.md's predictions for the Pi, from committed rows only; written before any Pi row.
From the repository root: python docs/superpowers/results/2026-12-07-maps-assemble/predict.py

- The steps D replaces (fitting each kept pair by the closed form, and finding its shared stations again): their
  share of N's build on the Mac (exploratory/steps_n_*.json), and how much of it D took away there (1 - D / C, from
  assemble_mac.jsonl, over that share).
- The same steps' seconds on the Pi at 100,000 (the next cost's three runs, next_cost_pi.jsonl, built with V; the
  steps are the same work with N), over N's median build there (the layout's three runs, layout_pi.jsonl).
- D / C on the Pi if D takes away the Mac's share of them, or 0.85 of it.
- The peak: N's largest on the Pi plus D's extra memory over C, alone in a process on the Mac
  (exploratory/peaks_by_arm.txt), on a line through its two sizes, at the Pi's count of pairs.
"""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent


def rows(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main() -> None:
    nc = rows(RESULTS / "2026-12-04-maps-next-cost" / "next_cost_pi.jsonl")
    lay = [r for r in rows(RESULTS / "2026-12-06-maps-layout" / "layout_pi.jsonl") if r["agents"] == 100000]
    secs = statistics.median(r["steps_s"]["assemble_similarity"] + r["steps_s"]["assemble_shared"] for r in nc)
    n_median = statistics.median(r["N"]["graph_s"] for r in lay)
    share_pi = secs / n_median
    print(f"Pi: the replaced steps' median {secs:.4f} s; N's median build {n_median:.4f} s; share {share_pi:.4f}")
    print(f"Pi: C's median within 10% of N's: {0.9 * n_median:.2f} to {1.1 * n_median:.2f} s")
    mac = {r["agents"]: r for r in rows(HERE / "assemble_mac.jsonl")}
    taken = []
    for n in (12150, 36450):
        with open(HERE / "exploratory" / f"steps_n_{n}.json") as f:
            shares = json.load(f)["shares"]
        share = shares["assemble_similarity"] + shares["assemble_shared"]
        taken.append((1 - mac[n]["ratio_d_c"]) / share)
        print(f"Mac {n}: share {share:.4f}, D / C {mac[n]['ratio_d_c']}, taken {taken[-1]:.4f}")
    for scale in (1.0, 0.85):
        print(f"Pi D / C if D takes {scale} of the Mac's share: "
              + ", ".join(f"{1 - scale * t * share_pi:.4f}" for t in taken))
    with open(HERE / "exploratory" / "peaks_by_arm.txt") as f:
        peak = {}
        for line in f:
            row = json.loads(line.split(" exit ")[0])
            peak[row["agents"], row["arm"]] = (row["pairs"], int(re.search(r"exact peak (\d+) MB", line).group(1)))
    (p1, c1), (p2, c2) = peak[12150, "C"], peak[36450, "C"]
    (_, d1), (_, d2) = peak[12150, "D"], peak[36450, "D"]
    slope = ((d2 - c2) - (d1 - c1)) / (p2 - p1)
    pairs = lay[0]["N"]["pairs"]
    extra = (d1 - c1) + slope * (pairs - p1)
    n_peak = max(r["peak_mb"] for r in lay)
    print(f"Mac: D over C {d1 - c1} MB at {p1} pairs, {d2 - c2} MB at {p2}; at the Pi's {pairs} pairs {extra:.1f} MB")
    print(f"Pi: N's largest peak {n_peak} MB; D's estimated {n_peak + extra:.1f} MB")


if __name__ == "__main__":
    main()
