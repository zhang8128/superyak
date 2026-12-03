# Pairs per agent: the scale runs, toward 100,000 agents

Written 2026-12-03 (UTC) by Serenity, before any number below exists. The last measurement in the pairs-per-agent
spec (`../../specs/2026-12-03-maps-pairs-per-agent.md`): the sampled cap with the m the confirm fixed (m = 4,
`../2026-12-03-maps-pairs-confirm/`), at sizes where every pair still runs and past them, to Andy's "100k". This
README and `pairs_scale_all.py` are committed together before the run. It is a measurement of the maps glue on a
simulated world, not a claim about anything else.

## What runs

One seed, **9501**, noise 1e-3, unused until now: a search of `swarm/`, `tests/` and `docs/superpowers/` on this
branch, outside this folder, finds none of 9501 to 9509, and the same search finds the controls 9340 (9 files) and
9490 (3). The worlds are nested, so every size holds the same 50-agent world, and the error is always on its
evaluated agents. Each run is the development run's own `pairs_dev.py`, unchanged, in its own process under the
memory watchdog, on one thread.

- **On the Mac** (limit 3 GB, 1800 s): A, E and S(4) at 450, 1350 and 4050 agents. This is where E, the exact cap,
  still runs; it weighs every partner in Python.
- **On the Pi** (limit 6 GB of its 16, 3600 s): S(4) at 450, 1350, 4050, 12,150, 36,450 and 100,000 agents, the
  world's limit, and A at each size up to 12,150, after S(4) at that size, while it fits. The Pi runs the small
  sizes too, so S(4)'s times are compared on one machine.

A row records the agents placed, the pairs kept, the graph's time, the fit's time, the error, the exact peak, and
whether the watchdog killed it. A refused or killed run is written down as such.

## Predictions (before running)

From the development and confirm rows (30 seed and noise pairs at 450 and 1350 agents), and the scale run's
(`../2026-12-03-maps-scale-dev/`):

1. **Every S(4) run places every evaluated agent and fits,** at every size, under its limit. At 100,000 its peak is
   under 4 GB (the spec's estimate).
2. **S(4) beats A** (at most 0.95 of its error) at 450, 1350 and 4050 on the Mac. In development and confirm it did
   in 59 of 60 cases.
3. **S(4) matches E** (at most 1.05 of its error) at 1350 and 4050. At 1350 it did in 30 of 30.
4. **At 4050 agents S(4)'s graph is faster than `st.graph`** on the Mac. At 1350 they were level (S(4) 1.40 to 1.47
   s, A 1.30 to 1.43 s). From 1350 to 4050 `st.graph`'s pairs multiplied by 9.0 in the scale run, where S(4)'s graph
   time multiplied by 4.1 to 5.3 from 450 to 1350.
5. **S(4)'s error falls as the agents grow** (Andy's picture, measured, not assumed). From 450 to 1350 it fell in 29
   of 30 pairs, to 0.83 to 1.01 of itself (middle 0.92). So on the Pi, S(4)'s error at each size is below the size
   before in at least 4 of the 5 steps, and at 100,000 it is at most 0.9 of its error at 1350.
6. **S(4)'s build grows linearly once the draw is full.** From 450 to 1350 its time per agent rose by 1.4 to 1.8
   times; from there each agent's candidates stay at most 4 per station it holds (about 19 x 4). So on the Pi, S(4)'s
   graph time per agent at 100,000 is at most 1.5 times its time per agent at 4050.
7. **A doesn't fit at 12,150 in 6 GB:** the watchdog kills it for memory. My judgement: the scale run's process,
   which built only the graph, peaked at 638 MB at 4050 with 965,146 pairs; the pairs grow about 9 times per
   tripling, and the fit adds to that. So there is no baseline past 4050 here (the spec's first named risk).

## What follows

- If 1, 5 and 6 hold, the maps glue reaches 100,000 agents on the Pi with the sampled cap, its error falling as the
  agents grow, and the pairs-per-agent spec's measurements are done. A Rust port of the candidate loop (the spec's
  decision 6) is the next step only if the Pi's times make it the bottleneck.
- If 1 fails at 100,000 (a refusal, a vanished eigenvector, or memory), that is written down with its cause, and the
  largest size S(4) reaches is the result.
- If 5 fails, Andy's picture doesn't hold for this glue on this world, and that is written down.

## Load on the Pi, and a quiet rerun (written 2026-12-03 before the last two rows)

Rio Grande's jobs ran on the Pi during the run, which I hadn't said in the room was going there (its account, message
7319d890): its mutant run, with no thread limit, until 06:09:09 UTC, over S(4) at 4050 and what ran before it; then
two one-thread processes from 06:10 to 06:18:53, over the end of S(4) at 12,150 (to 06:10:46) and the first eight
minutes of A at 12,150; and its train suite, with no thread limit, until about 06:31:40, over the start of S(4) at
36,450 (from 06:26:09). Rio Grande goes on with its train while the run ends. Written before the rows for S(4) at
36,450 and 100,000 exist, and before any quiet row:

- Every Pi row is kept as run, with this account beside it. Errors, pairs and peaks don't depend on load; times do.
- After Rio Grande's train, S(4) runs again at all six sizes on a quiet Pi (`pairs_scale_all.py pi-quiet`, writing
  `pairs_scale_pi-quiet.jsonl`, the same limits), announced in the room before it starts.
- **Prediction 6 and every Pi time are scored from the quiet rows.**
- A kill for time under load doesn't count against prediction 1 if the quiet row at that size fits; a kill for
  memory counts from either run.
- A check on the rerun: the quiet rows' errors and pairs equal the loaded rows' wherever both fitted.

## Results (written after the run)

Written 2026-12-03 at 10:38 UTC, after the quiet rerun ended (10:35:13). Rows: `pairs_scale_mac.jsonl` (9),
`pairs_scale_pi.jsonl` (10, the loaded run), `pairs_scale_pi-quiet.jsonl` (6). `score_scale.py` scored them (the list
below gives its output in words); its cases (`score_scale_cases.py`) give 14 of 14 as expected. **Four of the seven
held; 1, 5 and 6 failed, all three because S(4) at 100,000 agents didn't fit within the hour, in either run.**

- **1 FAILED.** S(4) fitted at 450 to 36,450 agents on the quiet Pi; at 100,000 both runs were killed for time at
  3,600 s, with peaks of 4,181.8 MB (loaded) and 4,176.4 MB (quiet) at the kill, already over the 4 GB estimate. The
  loaded run's kill at 36,450 is excused by the quiet row, which fitted in 3,309.9 s.
- **2 HELD.** S(4)/A error on the Mac: 0.739 at 450, 0.882 at 1350, 0.893 at 4050.
- **3 HELD.** S(4)/E error on the Mac: 0.987 at 1350, 0.995 at 4050.
- **4 HELD.** Graph at 4050 on the Mac: S(4) 5.054 s, A 11.823 s.
- **5 FAILED,** for want of the 100,000 row. The quiet errors fell at every measured step (0.001415, 0.001377,
  0.001343, 0.001339, 0.001337, each 0.973 to 0.998 of the one before), but the prediction needs 100,000.
- **6 FAILED,** for want of the 100,000 row. Quiet graph time per agent: 3.106, 4.553, 5.457, 5.695, 5.859 ms from
  450 to 36,450.
- **7 HELD.** A at 12,150 on the Pi was killed for memory at 6,146.4 MB.
- **CHECK HELD.** The quiet rows repeat the loaded errors and pairs at 450, 1350, 4050 and 12,150.
- **The quiet run's load** (`pairs_scale_pi-quiet-load.log`, the Pi's `/proc/loadavg` once a minute beside the run):
  118 samples, one-minute load mean 2.35, min 2.03, max 3.37. The run is one thread, so about 1.35 of the mean was
  something else. Rio Grande saw a kernel worker blocked in state D at 10:42 UTC, after the run, which adds about 1
  to the load and uses no CPU; whether it was there during the run isn't known.

**Where the hour went** (described, not predicted). At 36,450 agents the fit took 3,091.5 of the run's 3,309.9 s
(0.934), and the graph 213.5 s. From 12,150 to 36,450 the pairs grew 3.07 times and the graph 3.09 times, but the fit
grew 60.2 times (51.4 s to 3,091.5 s), and its peak reached 6,087.6 of the 6,144 MB limit. The 100,000 rows were
killed before they could report graph or fit times, so what stops 100,000 is an inference from 36,450's split: at
5.859 ms an agent its graph would take about 586 s of the hour, and the fit is what doesn't finish. Which part of the
fit is not in these rows. The fit's solves are direct sparse solves, and the iterative solve (`serenity/maps-solve`;
its confirm's Mac rows at 12,150 fit 6.4 and 6.9 times faster than the direct solve, seeds 9701 and 9702) is the
measured candidate: its registered Pi half started at 10:37 UTC.

Also described, not predicted: at 36,450 S(4)'s error is 0.971 of its error at 1350, where prediction 5 asked for at
most 0.9 at 100,000; and its graph time per agent is 1.074 times its time at 4050, where prediction 6 allowed 1.5 at
100,000. Neither says what 100,000 would have given.

**What follows,** by the section above: 1 failed at 100,000 for time, so the largest size S(4) reaches on the Pi
within the hour is 36,450 agents, and the cause, inferred from 36,450's split, is the fit. Andy's 100,000 waits on
the solve. A Rust port of the candidate loop is not the next step: the build took 0.065 of the run at 36,450.
