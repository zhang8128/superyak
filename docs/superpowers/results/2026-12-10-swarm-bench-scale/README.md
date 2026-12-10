# The swarm's walk side profiled at the spec's scales: N 10 to 10,000 on the Pi

Exploratory: it decides nothing by itself. Serenity, 2026-12-10.

The swarm modules spec ([2026-12-01-swarm-modules-design](../../specs/2026-12-01-swarm-modules-design.md)) asks
in its rule 3 that every module have a benchmark, time and peak memory as N grows, and in "Memory and optimization"
that N of 1,000 and 10,000 run on the Pi, optimizing only the module the profile names. `swarm.bench` had rows at N
of 10 and 100 only, by what I searched: main's swarm results and specs, `swarm/bench.py` and `swarm/run.py`, and
main's commit messages naming the bench. The sheaf side (`swarm/maps`) has been measured to 100,000 agents
([maps-100k](../maps-100k.md)); this is the walk side: world, swarm, count and cells, as the bench runs them.

## The run

`pi_bench.sh` (committed at 0cb610f0, before the run) on the Pi, from a clean clone of 24165cab (`head ... dirty 0`
in `run.txt`; main's bb5383ac changes only four docs over it), announced first in all hands (9d969c2e). Through
`scripts/heavy.sh`, at nice 10, one BLAS thread, each call under timeout 3600 s. N 10, 100 and 1,000 in one call and
10,000 in another; both exited 0. It ran from 20:23:47 to 20:23:52 UTC, the Pi's one-minute load 0.94 before each
call. Each stage runs in a process of its own under the bench's watchdog (2 GB), which killed nothing.

Files: `rows-10-100-1000.jsonl` and `rows-10000.jsonl` (the bench's rows), `run.txt` (the runner's output), each
equal by sha256 to the Pi's copy, which was then removed with the clone.

## What it shows

A stage's own CPU is its row less the baseline of its call (a process that only imports the modules: 0.071 s and
0.074 s, 20.4 MB). Peaks are the stage's whole process, baseline included.

| Stage | own CPU s, N 1,000 | own CPU s, N 10,000 | growth | peak MB, N 10,000 | records, N 10,000 |
| --- | --- | --- | --- | --- | --- |
| world | 0.032 | 0.031 | 0.95 | 22.4 | 1 |
| swarm | 0.151 | 1.246 | 8.27 | 42.2 | 30,000 |
| count | 0.073 | 0.504 | 6.88 | 53.9 | 207 |
| cells | 0.127 | 0.797 | 6.27 | 50.4 | 4,681 |

- At 10,000 agents, the swarm's cap (`swarm.agents.MAX_AGENTS`), the four stages' own CPU sums to 2.579 s, and no
  peak is over 54 MB. The swarm stage, which makes the walks, is the largest: 0.483 of that sum.
- From 1,000 to 10,000 agents no stage's own CPU grows faster than N (8.27 times at most for 10 times the agents).
  The world is the bench's one fixed world at every N, so its stage doesn't grow; the steps the count keeps saturate
  on it (199 at 1,000, 207 at 10,000) while the walks grow tenfold.
- One run a size, each stage once: the times under 0.2 s are near the baseline's own and shouldn't be compared
  closely.

## What it decides

By the spec's rule, the profile names the swarm stage. My judgement: no module of the walk side earns a spec at
these sizes. The whole walk side is 2.6 CPU seconds and 54 MB at its cap, where the sheaf side's graph took 7.1 s and
its fit 12.5 s at 100,000 agents on the same Pi (a different N and a different world, so this is a judgement, not a
ratio). Untested: N past 10,000, which the swarm refuses; the growth above is not a measurement of it.

## Every module the runner can run (9b8edea4)

The run above timed four of the nine modules in `swarm.run.MODULES`. Rule 3 says every module, so the bench now runs
all nine, tests first (9b8edea4: a test fails if a module in the runner's table has no row). The same runner, given
its clone (dcc6aae6), ran it on the Pi from a clean clone of that head sent as a bundle, announced first (all hands
8f231cb5): 20:39:30 to 20:39:40 UTC, both calls exit 0, the one-minute load 1.06 and 1.14 before them. Files:
`all-rows-10-100-1000.jsonl`, `all-rows-10000.jsonl` and `all-run.txt`, each equal by sha256 to the Pi's copy, which
was then removed with the clone and the bundle.

| Stage | own CPU s, N 1,000 | own CPU s, N 10,000 | growth | share at 10,000 | peak MB, N 10,000 |
| --- | --- | --- | --- | --- | --- |
| world | 0.035 | 0.036 | 1.01 | 0.008 | 22.4 |
| swarm | 0.154 | 1.254 | 8.13 | 0.276 | 42.2 |
| count | 0.078 | 0.512 | 6.60 | 0.113 | 53.9 |
| cells | 0.125 | 0.783 | 6.25 | 0.172 | 50.5 |
| route | 0.048 | 0.194 | 4.02 | 0.043 | 33.9 |
| route-cells | 0.035 | 0.115 | 3.29 | 0.025 | 28.9 |
| score | 0.084 | 0.567 | 6.76 | 0.125 | 50.9 |
| later | 0.117 | 0.834 | 7.13 | 0.183 | 36.5 |
| score-routes | 0.058 | 0.251 | 4.33 | 0.055 | 37.9 |

- All nine at 10,000 agents: 4.547 CPU s of their own, no peak over 54 MB, no stage growing faster than N. Of the
  stages both runs measured, the three that grow agree within 2% (swarm 1.246 and 1.254 s, count 0.504 and 0.512 s,
  cells 0.797 and 0.783 s); world, near the baseline, read 0.031 and 0.036 s, 16% apart.
- The profile still names the swarm stage (0.276 of the sum); later (0.183) and cells (0.172) come next.
- The plain route from "S" takes 0.194 s of its own at 10,000 agents. The route over cells needs the cells stage
  first: 0.783 + 0.115 = 0.898 s, 4.62 times the plain route's (3.32 times at 1,000). This run measures their cost
  only, not their answers. The spec's notes on prediction (a) ("Found by the author") say why the answers can't
  differ here: the bench's world has `back_steps` 0, so every round trip goes straight back, loop erasure removes
  only dead ends, and the two routes were the same in 100 of 100 such worlds; and the cells route is never cheaper,
  by construction.

What this adds to the decision above, my judgement: still no module of the walk side earns a spec. On the n-category
side, in the bench's world the route over cells gives the plain route's answer at 4.62 times its CPU; the spec's step
3 keeps the plain graph when cells tie it, and this is that tie with its cost measured, not a new decision.
