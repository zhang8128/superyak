"""How often the witness rule's third named error arises (Rio Grande's follow-up 3, f19dafa4): a copier keeps a step
on its loop-erased route that its source took only inside a loop the source closed, so the rule finds no shown walk
that took it and counts the copy as a find. A diagnosis on fresh seeds, not a registration: world seeds 7000-7009,
swarm seeds 8000-8009, never used before. The forced grid's settings (forced.json) with copy rate 0.5, back steps
added; back steps 0 is the control (by Rio Grande's reading the case can't arise there). Labels are read here only
to find the copies; the count module never reads them.

Run from the repo root: python docs/superpowers/results/2026-12-02-witness-closed-loops/measure.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from swarm import agents, independence, world  # noqa: E402
from swarm.ports import loop_erase  # noqa: E402

settings = json.loads((Path(__file__).resolve().parents[4] / "swarm/preregistered/forced.json").read_text())
geo, sw = settings["world"], settings["swarm"]
print("back_steps branching runs  copied-and-kept  off-source-route  share")
for back in (0.0, 0.1, 0.3):
    for branching in (1, 2):
        kept = off = 0
        for run in range(10):
            table = world.graph_world(seed=7000 + run, depth=geo["depth"], width=geo["width"], branching=branching,
                                      arrivals=geo["arrivals"], round_trips=geo["round_trips"], back_steps=back)
            plan = {"agents": sw["agents"], "kinds": independence.kinds(0.5), "shown": sw["shown"],
                    "segment": sw["segment"]}
            walks, _exposure, labels = agents.run_swarm(table, plan, seed=8000 + run)
            erased = [set(zip(r, r[1:])) for r in (loop_erase(w["stations"]) for w in walks)]
            for label in labels:
                if label["source"] is None or walks[label["agent"]]["arrived"] is None:
                    continue
                for step in map(tuple, label["copied_steps"]):
                    if step in erased[label["agent"]]:
                        kept += 1
                        off += step not in erased[label["source"]]
        print(f"{back:10} {branching:9} {10:4}  {kept:15}  {off:16}  {off / kept if kept else 0:.4f}")
