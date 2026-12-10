"""Ceiling count for phase 4's (b) with model turns. A count, before any pre-registration: no exposed turn exists, no
counter is scored, and no outcome is measured.

The walks are the 21 turns of v2's first pilot, its stage 2 (docs/reports/2026-11-15-v2-stage-2-pilot.md on v2;
`walks/`, each file named by its pilot room: number, round, task), exported by `yak item walks`. Each turn had a room of
its own, "one turn, nothing offered" (that report), so all 21 are unexposed. A walk's stations are the files its steps
name, in order, with a repeat of the last one dropped. Its route is those stations loop-erased (a station met again cuts
the walk back to its first visit), and its steps are the route's consecutive pairs: (b)'s unit. For each walk, p is the
share of the same task's other walks that take the same step (or name the same file): leave-one-out, so a walk never
counts itself.

    python ceiling.py walks > output.json
"""
from __future__ import annotations

import collections
import json
import statistics
import sys
from pathlib import Path


def stations(walk: dict) -> list[str]:
    seq: list[str] = []
    for step in sorted(walk["steps"], key=lambda s: s["seq"]):
        for path, _blob in step["named"]:
            if not seq or seq[-1] != path:
                seq.append(path)
    return seq


def loop_erased(seq: list[str]) -> list[str]:
    out: list[str] = []
    for x in seq:
        if x in out:
            del out[out.index(x) + 1:]
        else:
            out.append(x)
    return out


def shared(mine: set, others: list[set]) -> list[float]:
    """For each element of mine, the share of others that hold it."""
    return [sum(x in o for o in others) / len(others) for x in mine]


def main(folder: Path) -> dict:
    tasks: dict[str, dict[str, dict]] = collections.defaultdict(dict)
    for f in sorted(folder.glob("*.jsonl")):
        tasks[f.stem.split("item-add-")[1]][f.stem] = json.loads(f.read_text())
    rows: dict = {}
    for task, walks in sorted(tasks.items()):
        seqs = {k: stations(w) for k, w in walks.items()}
        routes = {k: loop_erased(s) for k, s in seqs.items()}
        steps = {k: set(zip(r, r[1:])) for k, r in routes.items()}
        files = {k: set(s) for k, s in seqs.items()}
        step_p, step_half, file_half = [], [], []
        for k in walks:
            others = [o for o in walks if o != k]
            ps = shared(steps[k], [steps[o] for o in others])
            fs = shared(files[k], [files[o] for o in others])
            step_p += ps
            if ps:
                step_half.append(sum(p >= 0.5 for p in ps) / len(ps))
            file_half.append(sum(p >= 0.5 for p in fs) / len(fs))
        taken = collections.Counter(s for v in steps.values() for s in v)
        rows[task] = {
            "walks": len(walks),
            "families": dict(collections.Counter(w["family"] for w in walks.values())),
            "verdicts": dict(collections.Counter(w["verdict"] for w in walks.values())),
            "stations_per_walk": sorted(len(s) for s in seqs.values()),
            "walks_naming_one_file": sum(len(s) == 1 for s in seqs.values()),
            "walks_ending_where_they_began": sum(s[0] == s[-1] for s in seqs.values()),
            "route_lengths": sorted(len(r) for r in routes.values()),
            "walks_with_no_route_step": sum(not v for v in steps.values()),
            "distinct_route_steps": len(taken),
            "route_steps_taken_by_one_walk": sum(c == 1 for c in taken.values()),
            "route_step_p_median": round(statistics.median(step_p), 4) if step_p else None,
            "walk_share_of_route_steps_p_at_least_half_median":
                round(statistics.median(step_half), 4) if step_half else None,
            "walk_share_of_files_p_at_least_half_median": round(statistics.median(file_half), 4),
            "distinct_files": len(set().union(*files.values())),
        }
    return rows


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
