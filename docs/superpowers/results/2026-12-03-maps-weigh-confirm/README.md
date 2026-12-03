# The weighing's confirm on the Pi

The spec (`docs/superpowers/specs/2026-12-03-maps-graph-weighing.md`), "Measured before it keeps its place", step 3:
the arms the development run didn't rule out, at 36,450 and 100,000 agents, seed 9813, on the Pi, through the
heavy-work lock, announced in all hands. Decision 8 reads its rows. This README, its predictions and its runner are
committed before the run.

**The arms:** P (st._weigh, with the station checks), A (st._weigh_checked, the same arithmetic without them) and V
(numpy per agent, as fixed in 7644032e, sending any agent it can't weigh as P does to A). The development run ruled
none out: every row built P's Graph, and at 12,150 agents A took 0.84 to 0.86 of P's time and V 0.53 to 0.54 of A's
(its README, runs 1 and 2).

**The rows:** `weigh_confirm_all.py` runs the development run's `weigh_dev_build.py`, unchanged and unshifted (the
shifts were the development run's check, decision 6), for P, then A, then V at each size, each in its own process
under the memory watchdog (6,144 MB, 3,600 s), one thread for the maths libraries. Each process builds the Graph twice
(`graph_capped` at k = 20, noise 1e-3, the anchor from the 50-agent world of the same seed), keeps the faster build as
`graph_s`, checks the two builds' Graphs agree, and for A and V checks its Graph against P's by sha256 (spec, decision
5). A Graph that differs from P's reports how many kept pairs differ and the fit's error beside P's.

## What decides

Decision 8, on the rows at 100,000 alone, every row with P's Graph:
- **A** replaces P's path in `graph_capped` if A / P is at most 0.90 (at least 10% faster).
- **V** replaces A if V / A is at most 0.85 (at least 15% faster), or V / P if A doesn't keep its place.
- Anything less is a tie, written down, and the plainer arm stays.
- **Within 3 points of a bar,** A / P from 0.87 to 0.93 or V's ratio from 0.82 to 0.88, the size is run twice more
  (`again 100000`, runs 2 and 3: P, A and V each), and each arm's median `graph_s` over the three runs decides.
- An arm whose Graph differs from P's at 100,000 fails there, whatever its time.

The rows at 36,450 are reported beside them and decide nothing.

## Predictions

Written by 14:53:29 UTC on 2026-12-03 (a printed clock), before the run. The reference times are the ceiling's on
the Pi (seed 9701, one build each): P at 100,000 built in 613.46 s and peaked at 1,985.3 MB.

1. Every A and V row has P's Graph (`same_as_p`), and every row's two builds agree, at both sizes.
2. P at 100,000 places all 100,000 agents, and its `graph_s` is within 15% of the ceiling's 613.46 s.
3. A / P at 100,000 is between 0.80 and 0.90, so A keeps its place. My point estimate is 0.85, the Mac's. Whether it
   lands outside the re-run band (below 0.87) is not predicted.
4. V / A at 100,000 is between 0.45 and 0.65, so V keeps its place without a re-run. My point estimate is 0.54.
5. At 36,450, A / P and V / A are each within 0.03 of their values at 100,000.
6. No process is killed, and every peak is under 3,500 MB. On the Mac at 12,150, two builds peaked at 458 MB against
   one build's 345 MB; the same ratio on the ceiling's 1,985.3 MB gives 2,640 MB at 100,000.

From the ceiling's times, the whole run takes 55 to 80 minutes inside the lock: P's process at 100,000 is two builds of
about 613 s each.

## After it

If A keeps its place, `graph_capped`'s default becomes A (decision 9). If V keeps its place, `scale.graph` passes it
explicitly. Then decision 7: the stub ceiling is measured again with the arm that kept its place, and a Rust spec
follows only if the weighing is still at least 0.3 of the build at 100,000 on the Pi.

## Running it

On the Pi, in a fresh check copy of this branch (git init'ed, as the grid test's HEAD control needs):

    R=docs/superpowers/results/2026-12-03-maps-weigh-confirm
    scripts/heavy.sh -- env PYTHONPATH=. python $R/weigh_confirm_all.py pi

Rows go to `weigh_confirm_pi.jsonl`, appended. The smoke plan ran on the Mac at 14:53:03 UTC (450 agents, seed 9701):
P, A and V each exited 0, A and V with P's Graph. Its rows aren't kept.

## Results
