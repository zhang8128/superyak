"""Ceiling for the glue module, evidence only (walks, exposure; labels never read). Seeds outside the registered range.

Usage: python ceiling.py [agents]   (default 100; on the Mac keep it at 100 or fewer, 1,000 goes on the Pi)
"""
import sys
from collections import defaultdict
from swarm import agents, world, count
from swarm.independence import load_settings, kinds
from swarm.ports import loop_erase

S = load_settings()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
out = []
for b in (1, 2, 3, 5):
    for c in (0, 0.5):
        steps_n = differ = 0; gap = 0; amb = 0
        for run in range(5):
            table = world.graph_world(**{k: v for k, v in S["world"].items() if k != "form"}, seed=200 + run, branching=b)
            plan = {"agents": N, "kinds": kinds(c), "shown": S["swarm"]["shown"], "segment": S["swarm"]["segment"]}
            walks, exposure, _labels = agents.run_swarm(table, plan, seed=1200 + run)
            rows = {tuple(r["step"]): r for r in count.count_steps(walks, exposure)}
            routes = [loop_erase(w["stations"]) for w in walks]
            stepsets = [set(zip(r, r[1:])) for r in routes]
            takers = defaultdict(list)
            for a, ss in enumerate(stepsets):
                for s in ss:
                    takers[s].append(a)
            for s, row in rows.items():
                nodes = takers[s]
                parent = {a: a for a in nodes}
                def find(x):
                    while parent[x] != x:
                        parent[x] = parent[parent[x]]; x = parent[x]
                    return x
                cand = {a: [e for e in exposure[a]["shown"] if s in stepsets[e]] for a in nodes}
                for a in nodes:
                    for e in cand[a]:
                        parent[find(a)] = find(e)
                comp_arrived = defaultdict(int); comp_forced = defaultdict(int)
                for a in nodes:
                    if walks[a]["arrived"] is not None:
                        comp_arrived[find(a)] += 1
                        if not cand[a]:
                            comp_forced[find(a)] += 1
                L = sum(max(1, comp_forced[r]) for r in comp_arrived)
                assert L >= row["witnesses"] and L <= row["walks"]
                steps_n += 1; differ += L > row["witnesses"]; gap += L - row["witnesses"]; amb += L < row["walks"]
        out.append(f"b{b} c{c}: steps {steps_n}, L>witnesses on {differ} ({differ/steps_n:.0%}), mean gap {gap/steps_n:.2f}, L<walks on {amb/steps_n:.0%}")
print("\n".join(out))
