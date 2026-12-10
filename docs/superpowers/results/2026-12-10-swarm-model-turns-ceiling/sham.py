"""Sham uptake for phase 4's draft 1: the baseline an exposed arm must beat, counted from the unexposed walks alone. No
exposed turn exists; no counter is scored.

For each task and each ordered pair of its walks (i, j), i != j, take j as if i had been shown it. j's rare files are
the files j names that fewer than half of the task's other walks (neither i nor j) name. The sham uptake is the share
of those (i, j, file) triples where i names the file: how often a walk names a shown walk's rare file by chance,
since i was shown nothing. Also: how many rare files a shown walk has.

    python sham.py walks > sham.json
"""
from __future__ import annotations

import collections
import json
import statistics
import sys
from pathlib import Path

from ceiling import stations


def main(folder: Path) -> dict:
    tasks: dict[str, dict[str, set]] = collections.defaultdict(dict)
    for f in sorted(folder.glob("*.jsonl")):
        tasks[f.stem.split("item-add-")[1]][f.stem] = set(stations(json.loads(f.read_text())))
    rows: dict = {}
    for task, files in sorted(tasks.items()):
        named, triples, rare_counts = 0, 0, []
        for i in files:
            for j in files:
                if i == j:
                    continue
                rest = [files[o] for o in files if o not in (i, j)]
                rare = [f for f in files[j] if sum(f in o for o in rest) / len(rest) < 0.5]
                rare_counts.append(len(rare))
                triples += len(rare)
                named += sum(f in files[i] for f in rare)
        rows[task] = {"walks": len(files), "others_per_p": len(files) - 2, "pairs": len(rare_counts),
                      "rare_files_per_shown_walk": sorted(collections.Counter(rare_counts).items()),
                      "rare_files_per_shown_walk_median": statistics.median(rare_counts),
                      "triples": triples, "named_by_chance": named,
                      "sham_uptake": round(named / triples, 4) if triples else None}
    return rows


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
