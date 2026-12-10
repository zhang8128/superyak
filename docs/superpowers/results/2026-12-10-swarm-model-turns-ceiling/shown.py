"""What v2's shuffled arm would show of each pilot walk, and the sham uptake counted over that alone. No exposed turn
exists; no counter is scored.

An offer made from a history list that holds one walk j: its goals are j's changed files, each once, in order
(`goals` in v2/crates/yak/src/history.rs), and each goal's route is the store's `Network([j]).route(goal)`
(engram/ncat_routes.py), run here as v2 wrote it. The shuffled arm lists every path the offer names: the goals and the
stations on their routes (`named()` in v2/crates/room/src/offer.rs). That set is shown(j). The store's kernel isn't
needed for a route (its pure layer), so `ncat` and `ncat_store` are stubbed and never called.

A walk takes a file if it names it or changes it (a file changed by a shell command is never named). Then, as sham.py
but over shown(j) in place of every file j named: for each ordered pair (i, j) of a task's walks, j's shown rare files
are those in shown(j) that fewer than half of the task's other walks (neither i nor j) take; the sham uptake is the
share of them that i takes, though i was shown nothing.
Also, for a new turn shown j: j's shown files that fewer than half of all the task's other walks take.

    git show <v2 commit>:engram/ncat_routes.py > ncat_routes.py   # beside this script; v2 at 048df32b here
    python shown.py walks > shown.json
"""
from __future__ import annotations

import collections
import json
import statistics
import sys
import types
from pathlib import Path

from ceiling import stations

for name, attrs in (("ncat", ("ERRORS", "NCat", "NCatError")), ("ncat_store", ("BUDGET_BYTES", "_compose", "_fsync"))):
    stub = types.ModuleType(name)
    for attr in attrs:
        setattr(stub, attr, None)
    sys.modules[name] = stub

import ncat_routes as nr  # noqa: E402  (after the stubs)


def shown(path: Path) -> tuple[dict, list[str], set[str]]:
    """(the walk, its goals, the paths its one-walk offer names)."""
    [walk] = nr.read_walks(path.read_bytes(), path.name)
    net = nr.Network([walk], nr.SHARE)
    assert net.N == 1, f"{path.name} does not teach under the share measure"
    goals = list(dict.fromkeys(p for p, _change in walk["changed"]))
    names = set(goals)
    for goal in goals:
        names.update(net.route(goal) or ())
    return walk, goals, names


def main(folder: Path) -> dict:
    tasks: dict[str, dict[str, tuple[set, set, list]]] = collections.defaultdict(dict)
    for f in sorted(folder.glob("*.jsonl")):
        walk, goals, names = shown(f)
        tasks[f.stem.split("item-add-")[1]][f.stem] = (set(stations(walk)) | set(goals), names, goals)
    rows: dict = {}
    for task, by in sorted(tasks.items()):
        named, triples, rare_counts = 0, 0, []
        for i in by:
            for j in by:
                if i == j:
                    continue
                rest = [by[o][0] for o in by if o not in (i, j)]
                rare = [f for f in by[j][1] if sum(f in o for o in rest) / len(rest) < 0.5]
                rare_counts.append(len(rare))
                triples += len(rare)
                named += sum(f in by[i][0] for f in rare)
        rows[task] = {
            "walks": len(by),
            "goals_per_walk": sorted(len(g) for _, _, g in by.values()),
            "shown_per_walk": sorted(len(s) for _, s, _ in by.values()),
            "taken_per_walk": sorted(len(n) for n, _, _ in by.values()),
            "shown_not_taken": sum(len(s - n) for n, s, _ in by.values()),
            "pairs": len(rare_counts),
            "shown_rare_files_per_pair": sorted(collections.Counter(rare_counts).items()),
            "shown_rare_files_per_pair_median": statistics.median(rare_counts),
            "triples": triples, "taken_by_chance": named,
            "sham_uptake": round(named / triples, 4) if triples else None,
            "walks_with_a_rare_shown_file": {
                j: sorted(f for f in by[j][1]
                          if sum(f in by[o][0] for o in by if o != j) / (len(by) - 1) < 0.5)
                for j in by
                if any(sum(f in by[o][0] for o in by if o != j) / (len(by) - 1) < 0.5 for f in by[j][1])},
        }
    return rows


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
