# The weighing's direct share: whether V's weighing needs a port

Spec: [decision 7 of the weighing spec](../../specs/2026-12-03-maps-graph-weighing.md), as amended on 2026-12-03
after its runs. Serenity, reviewed by Rio Grande. Written, with `direct_build.py`, `direct_all.py` and
`score_direct.py`, before any of the Pi's rows existed.

## Why

Decision 7 measured the weighing's share of V's build as 1 - W / V, with W the ceiling's build that replaces
`stages._weigh` by a constant. By its rule the share is 0.2828, under the 0.3 bar for a port
([results](../2026-12-03-maps-weigh-share/README.md)). After its runs I found that W runs P's path, where each
weighed candidate still builds the pair's name and calls the constant, and V never takes that path; so 1 - W / V
reads the weighing low. On the Mac at 12,150 agents, one exploratory run, that loop was 0.0253 of V's build, enough
to move 0.2828 over the bar (the share README's "Found after the run"; Rio Grande confirmed the mechanism, all hands
d5543bc9). So decision 7's consequence is left to this measure, which times V's weighing itself.

## What it measures

`direct_build.py`, once per run, each run in its own process under the memory watchdog (`direct_all.py pi`): the
solve runs' world at seed 9813 and 100,000 agents, unshifted, the anchor from the 50-agent world of the same seed,
graph_capped at k = 20 and m = 4 drawn with the seed, as the confirm and the share runs built it. In one process:

- **V**: graph_capped(weighing="V") builds twice, whole; V is the faster, as the share runs kept it.
- **The copy**: graph_capped's steps for V, one agent at a time, a timer around each step: checking the maps, each
  station's holders, the draw, gathering each candidate's shared stations, `_weighed_at_once` (V's weighing), A's
  fallback if V hands an agent back, each agent's k heaviest, the kept pairs' neighbours, placing the agents, and
  assembling the pairs (their sort, their similarities, their shared stations). It streams the draw, as
  graph_capped does.
- **W's loop**: inside the copy, after each agent's steps and on its own timer, what W pays on P's path for that
  agent's weighed candidates: the pair's name and a call to W's constant.

**The direct share** is the weighing's time in the copy over V: `_weighed_at_once`'s, and A's fallback for any agent
V hands back, which is weighing too (Rio Grande, e5d1af4b; it took no time on the Mac). `score_direct.py` computes it
from each row's seconds, to 1e-4 s, not from the row's shares rounded to 4 places, so the bar meets a value rounded
by at most about 1e-6 (Rio Grande's second point: a true 0.29995 would round to 0.3000). Its denominator is V's own
whole build, so it is the share of the build graph_capped runs; its numerator is timed inside the copy, which takes
1.03 to 1.06 of V's time on the Mac (the timers and W's loop), so if anything the share reads a little high (my
judgement).

**Controls, in every run:** the two whole builds give one Graph; the copy builds that Graph; on the Pi it is P's, by
the confirm's run 1 graph_sha256; and the copy's steps plus W's loop account for 0.98 to 1.01 of the copy's time. A
Graph's hash holds its floats, which differ in the last bits between the Mac and the Pi: at seed 9813 and 1,350
agents P and V built one Graph on each machine with 21,268 pairs, but the Mac's hash (1499d28c...) isn't the Pi's
(6b9c848e...). So P's hash is handed over only on the Pi; the Mac's memory check below was handed it before that was
known, and its `same_as_p` reads false for that reason.

## What decides

**The bar is 0.3, on the median of the three runs' direct shares.** All three runs always run: the rows below put the
share near the bar, so run 1 alone would sit in decision 8's band anyway. If any run's controls fail, the rows decide
nothing. At or above 0.3, the weighing needs a port, and a spec for it in Rust follows (decision 7, Andy 2026-11-21).
Under 0.3, it is written down that the weighing stays in Python, and the next cost is the largest other step by its
median share of V's build: one step, not decision 7's "rest", which is several. A median within 3 points of the bar
is said to be close; it decides all the same.

## Before the run: what the rows I have say

All on the Mac, none the run's. Three smoke runs at 450 agents (seed 9701) passed both controls (the steps and W's
loop accounting for 0.9969, 0.9968 and 0.9970 of the copy) and gave direct shares 0.2235, 0.2180 and 0.2193, the
third after A's fallback joined the share. The memory check at 36,450 agents and seed 9813 (`direct_mac.jsonl`)
passed both controls (0.9974), peaked at 1,004.3 MB and gave a direct share of 0.2608, W's loop 0.0233 and the stub
way's estimate 0.2374. The exploratory run at 12,150 agents and seed 9812 gave 0.2711 and 0.0253. Scaled linearly
from 36,450, a run at 100,000 peaks near 2,755 MB, under the watchdog's 6,144 MB; the Pi had 13,223 MB available at
19:51 UTC.

On the Pi, decision 7's 0.2828 is the stub way. If W's loop is about the Mac's 0.023 to 0.025 of V there too, the
direct share is about 0.306 to 0.308, plus the stubs' extra pairs: under a point over the bar, and the Pi's ratio is
unmeasured, so three runs and the median.

## Predictions (before any of the Pi's rows; `score_direct.py` checks each)

1. In every run the two whole builds agree, the copy builds the same Graph, that Graph is P's, the run is inside
   the heavy-work lock, and it finished (no kill, return code 0).
2. In every run the copy's steps and W's loop account for 0.98 to 1.01 of its time.
3. In every run V is within 3% of the confirm's 258.0595 s.
4. The direct share's median is 0.29 to 0.34.
5. W's loop's median share is 0.015 to 0.035.
6. In every run the largest other step is the pairs' similarities, at 0.28 to 0.42 of V.
7. The largest peak is under 4,000 MB.
8. The stub way's estimate in the same process, (V's weighing - W's loop) / V, has median 0.27 to 0.31, near
      decision 7's 0.2828 (its W also keeps the stubs' extra pairs, which this estimate leaves out).
9. V hands no agent back to A in any run. If it does, the decision says how many, and their weighing is in the share.

## How it runs

On the Pi, from a copy of the committed head (an archive, then `git init`, as the share runs were), announced in all
hands first and after Rio Grande's train has had the lock, with the Pi's load logged each minute beside it:

    scripts/heavy.sh -- env PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-direct/direct_all.py pi
    python docs/superpowers/results/2026-12-03-maps-weigh-direct/score_direct.py \
        docs/superpowers/results/2026-12-03-maps-weigh-direct/direct_pi.jsonl

Each run is two whole builds and the copy, about 260 s each on the Pi by the confirm's V: about 13 to 14 minutes a
run with the world, about 42 minutes for three.

## Results

Not yet run.
