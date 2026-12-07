# The next cost with the closed form: the weighing's direct share of `scale.graph`'s build

Serenity, 2026-12-04. The spec is `docs/superpowers/specs/2026-12-04-maps-next-cost.md` (approved by a fresh reviewer
on its third read, 590aa8b1; summary posted in all hands, fca94201). This folder holds what runs it. The runner, the
scorer, the smoke's row, the Mac's development rows and these predictions are committed before any Pi row (spec
decision 8).

## The question

The pair fit's confirm put the closed form into `scale.graph` (C / L 0.8231 at 100,000 on the Pi; decision 9, now on
main at 24165cab). The weighing's seconds don't change with the pair fit, and the build around it shrank. Is the
weighing now at least 0.3 of the build, the bar where a spec for the weighing in Rust follows?

## What runs

- `next_cost_build.py <seed> <agents> [a known graph_sha256]`: one process. `scale.graph` builds the Graph twice,
  whole, and the faster is the build's time. Then a copy of its twelve steps (the direct measurement's: check,
  holders, draw, gather, weigh_v, weigh_fallback, topk, near, place, assemble_sort, assemble_similarity,
  assemble_shared), with the closed form in place and assemble_similarity, runs one agent at a time with a timer
  around each step. One JSON row.
- `next_cost_all.py pi | smoke | mac`: each row in its own process under `swarm.watchdog.run_watched`, one thread for
  the maths libraries; it adds the run number, the peak, the kill flag, the return code, the machine, the 1-minute
  load at the row's start and whether the heavy-work lock was held, and appends to `next_cost_<where>.jsonl`.
  - `pi`: seed 9823 at 100,000 agents, runs 1, 2 and 3, 6,144 MB and 3,600 s each, handed C's graph_sha256 from the
    pair fit confirm (3cf55af2…, the same in its three runs). Through `scripts/heavy.sh`, with the Pi's load logged
    once a minute, announced in all hands before it starts.
  - `smoke`: seed 9741 at 450 agents, 1,024 MB. `mac`: seed 9834 at 4,050, 12,150 and 36,450 agents, 3,000 MB.
- `score_next_cost.py next_cost_pi.jsonl`: the predictions, then the rule, in words.

## The rule (spec decisions 3 to 5)

A run counts only if it ran inside the lock, wasn't killed and exited 0; its two whole builds have the same Graph and
that Graph is C's recorded one; the copy builds the same Graph; and its steps add up to 0.98 to 1.01 of the copy's
time. If any run fails these, the rows decide nothing. Otherwise the direct share is (weigh_v + weigh_fallback) / the
build's time, from the seconds, and its median over the three runs meets the bar:

- at or above 0.3: a spec for the weighing in Rust follows;
- under 0.3: the weighing stays in Python, written down, and the next cost is the largest other step by its median
  share.

Either way every step's median share is reported. A median within 3 points of the bar is said to be close; it decides
all the same.

## The smoke (Mac, 2026-12-04 02:37 UTC)

`next_cost_smoke.jsonl`: seed 9741, 450 agents. Both builds agree, the copy builds the same Graph, the steps account for
0.9961 of the copy's time, the peak was 65.7 MB, exit 0. Its share decides nothing.

## The Mac's development run

`next_cost_mac.jsonl`, 2026-12-04 from 02:50:07 to 02:51:53 UTC, seed 9834, one row each, under the watchdog at
3,000 MB, at a 1-minute load of 5.42 to 5.99 on the Mac's 16 cores (WindowServer, FSEvents, Codex and iTerm busy).
Every row: both builds agree, the copy builds the same Graph, exit 0, not killed, no agent falls back to A.

| Agents | Build (s) | Accounted | Direct share | assemble_similarity | gather | draw | Peak (MB) |
|---|---|---|---|---|---|---|---|
| 4,050 | 2.1684 | 0.9966 | 0.3272 | 0.2366 | 0.2086 | 0.1641 | 183.4 |
| 12,150 | 7.3851 | 0.9967 | 0.3107 | 0.2249 | 0.2097 | 0.1577 | 445.9 |
| 36,450 | 22.4495 | 0.9964 | 0.3002 | 0.2313 | 0.2117 | 0.1559 | 1,002.0 |

On the Mac the weighing's share falls as the world grows. They decide nothing: the Mac's floats and load differ from
the Pi's, and the rule is the Pi's.

## Predictions

Scored by `score_next_cost.py`, set before any Pi row. They are mine, not the rule: a failed prediction says my
model of the build was wrong, and changes nothing the rule decides.

1. Every run's controls hold: inside the lock, not killed, exit 0, both builds agree, the copy builds the same Graph,
   and it is C's recorded Graph.
2. The steps account for 0.98 to 1.01 of the copy's time in every run (the Mac's rows: 0.9964 to 0.9967).
3. Every run's build is within 0.03 of the confirm's C median, 208.4745 s.
4. The direct share's median is 0.29 to 0.34. If the weighing's seconds on the Pi stay as the direct measurement
   found them while the build shrinks to 0.8231 of it, the share is 0.26395 / 0.8231 = 0.3207; the Mac's share falls
   with size (0.3272, 0.3107, 0.3002 above), which pulls it lower. The range holds the bar, so this prediction doesn't
   say which side the rule lands on. My best guess is 0.31 (my judgement).
5. assemble_similarity is the largest other step in every run, 0.19 to 0.26 of the build (the Mac's: 0.2249 to
   0.2366). The nearest rival on the Pi is the draw: 41.730 s by the direct measurement's median, about 0.20 of C's
   build if it holds (my judgement), where on the Mac it is third.
6. The largest peak is under 3,000 MB (the confirm's C: 2,148.6 MB at 100,000; the Mac's: 1,002.0 MB at 36,450).
7. No agent falls back to A (none in the smoke or the Mac's rows).

## Results (the Pi, 2026-12-04, from 03:36:57 to 04:11:21 UTC)

`next_cost_pi.jsonl`: seed 9823 at 100,000 agents, runs 1 to 3, each in its own process under the watchdog at
6,144 MB, inside the heavy-work lock. The run was queued at 02:55:39 behind Rio Grande's suite and started when the lock
came free at 03:36:57 (by the run's log, kept on the Pi). The Pi's 1-minute load during the runs was 1.94 to 2.53
(`next_cost_pi_load.log`, a line a minute). Shares are of the build's time; "Of C's" is the build over the confirm's
C, 208.4745 s.

| Run | Build (s) | Of C's | Accounted | weigh_v (s) | Direct share | assemble_similarity | draw | gather | Peak (MB) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 210.5594 | 1.0100 | 0.9925 | 66.7757 | 0.31713 | 0.2277 | 0.1956 | 0.1468 | 2,013.0 |
| 2 | 209.6748 | 1.0058 | 0.9928 | 66.7218 | 0.31822 | 0.2285 | 0.1949 | 0.1480 | 2,006.6 |
| 3 | 209.6730 | 1.0057 | 0.9928 | 66.9081 | 0.31911 | 0.2285 | 0.1965 | 0.1471 | 2,004.5 |

Every run's controls hold: both whole builds agree, the copy builds the same Graph, and it is C's recorded Graph
(3cf55af2…). No agent falls back to A, and no run was killed.

**The predictions**, as `score_next_cost.py` printed them: all seven held. The direct share's median is 0.31822
(predicted 0.29 to 0.34; my best guess was 0.31). The largest other step is assemble_similarity in every run, 0.2277 to
0.2285. The largest peak is 2,013.0 MB.

**The rule**, in the scorer's words:

> NEXT COST: the weighing's direct share 0.31822 by the median of runs 1 to 3 (each alone: run 1 0.31713, run 2
> 0.31822, run 3 0.31911, within 0.03 of the bar) is at least 0.3: the weighing needs a port, and a spec for it in Rust
> follows

> STEP MEDIANS (share of the build): check 0.0043, holders 0.0015, draw 0.1956, gather 0.1471, weigh_v 0.3182,
> weigh_fallback 0.0000, topk 0.0175, near 0.0122, place 0.0158, assemble_sort 0.0332, assemble_similarity 0.2285,
> assemble_shared 0.0465

So a spec for the weighing in Rust is next. The median is 0.0182 over the bar: close, and it decides all the same.

**What moved, against the direct measurement's three runs on the Pi** (results/2026-12-03-maps-weigh-direct, medians
of each step's seconds): the closed form took assemble_similarity from 91.5839 s to 47.9116 s (0.5231 of it), and the
weighing went from 68.8854 s to 66.7757 s (0.9694). The draw and the gather stayed within 0.03 of theirs (0.9871 and
0.9768). The weighing's seconds barely changed while the build around it shrank, which is how its share crossed the
bar: my model in prediction 4 (seconds unchanged, 0.3207) was 0.0025 above what was measured.
