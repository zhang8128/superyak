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
