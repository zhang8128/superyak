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

### Run 1

On the Pi (`smart`), from an archive of 71baea85 whose `swarm/` and `tests/swarm/` Rio Grande found identical to
af9212a7's (261e9f83). Queued 14:54:34 UTC, inside the heavy-work lock from 15:12:36 to 16:18:38 (`locked` true in
every row), exit 0, announced in all hands (35004f9b). 6 rows in `weigh_confirm_pi.jsonl`; the Pi's `/proc/loadavg`
each minute in `weigh_confirm_pi-load.log` (85 samples, the wait included; inside the run, 66 samples, one-minute load
2.01 to 2.75, mean 2.24). The faster build of two, in seconds:

| agents | P | A | V | A / P | V / A | pairs | peak (MB) |
|---|---|---|---|---|---|---|---|
| 36,450 | 216.481 | 192.196 | 91.340 | 0.8878 | 0.4752 | 720,386 | 840.4, 845.8, 840.2 |
| 100,000 | 608.125 | 534.856 | 258.060 | **0.8795** | 0.4825 | 1,990,102 | 2,140.4, 2,136.8, 2,156.8 |

`score_confirm.py` (committed at 4bd892dd, before any row at 100,000 existed) says, in its words:

1. HELD: every A and V row has P's Graph, every row's builds agree.
2. HELD: P at 100,000 placed 100000, 608.12 s, 0.9913 of the ceiling's 613.46 s.
3. HELD: A / P at 100,000 is 0.8795.
4. HELD: V / A at 100,000 is 0.4825.
5. HELD: at 36,450 A / P 0.8878 and V / A 0.4752.
6. HELD: largest peak 2156.8 MB, killed or failed 0.

**Decision 8 isn't decided by run 1.** A / P is 0.8795: A is 12% faster than P, over its 10% bar but within 3 points
of it, so the spec's rule runs the size twice more (`again 100000`, runs 2 and 3) and each arm's median over the three
runs decides. V / A, 0.4825, is 37 points under its bar of 0.85; the same median decides it, and nothing here suggests
it will move far. On the Mac, A / P at 12,150 was 0.84 to 0.86; on the Pi it is 0.88 at both sizes.

### Runs 2 and 3

The same copy on the Pi, `again 100000`, announced in all hands (3c9e023a): queued 16:22:27 UTC and inside the
heavy-work lock at once (heavy.sh logged no wait), exit 0 at 17:59:44. 6 more rows in `weigh_confirm_pi.jsonl`,
`locked` true in each; the Pi's `/proc/loadavg` each minute in `weigh_confirm_pi-again-load.log` (98 samples,
one-minute load 2.03 to 2.78, mean 2.27). At 100,000 agents, the faster build of two, in seconds:

| run | P | A | V | A / P | V / A | peak (MB) |
|---|---|---|---|---|---|---|
| 1 | 608.125 | 534.856 | 258.060 | 0.8795 | 0.4825 | 2,140.4, 2,136.8, 2,156.8 |
| 2 | 607.684 | 527.546 | 256.916 | 0.8681 | 0.4870 | 2,142.4, 2,143.0, 2,156.0 |
| 3 | 614.194 | 532.486 | 259.779 | 0.8670 | 0.4879 | 2,145.5, 2,144.2, 2,154.1 |
| **median** | 608.125 | 532.486 | 258.060 | **0.8756** | **0.4846** | |

`score_confirm.py` on all 12 rows prints the same six HELD lines as for run 1 (its predictions 2 to 4 read run 1),
then, in its words:

    DECISION 8: A / P 0.8756 by the median of runs 1 to 3: A keeps its place
    DECISION 8: V / A 0.4846 by the median of runs 1 to 3: V keeps its place

Each run alone says the same: A / P 0.8670 to 0.8795, under its 0.90 bar in every run, and V / A 0.4825 to 0.4879.
Every A and V row built P's Graph. With V, the build at 100,000 takes 0.4244 of P's time (258.060 s of 608.125,
medians).

**A keeps its place by its number, not as the default.** The spec's amendment under decision 9 (2978d926, written
when run 3's P row was in and its A and V rows were not) keeps graph_capped's default P whatever A's number: the
ceiling's `ceiling_build.py`, a registered run, replaces `st._weigh` and calls graph_capped with its default, and
only P calls `st._weigh`. So A's place is V's fallback, where an agent's candidates V would refuse are weighed again
one by one, and `scale.graph` alone passes `weighing="V"`. Only tests call `scale.graph`, so no registered run's rows
change. Two tests hold it: `test_the_default_stays_p_s_arm_so_a_replaced_weigh_still_takes`
(tests/swarm/test_maps_weighing.py) and `test_the_graph_weighs_with_arm_v_and_builds_p_s_graph`
(tests/swarm/test_maps_scale.py).
