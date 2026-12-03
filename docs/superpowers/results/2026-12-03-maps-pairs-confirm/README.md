# Pairs per agent: the confirmatory run

Written 2026-12-03 (UTC) by Serenity, before any number below exists. It confirms or refutes the development run
(`../2026-12-03-maps-pairs-dev/`, results e537c743) on fresh seeds, as the pairs-per-agent spec says
(`../../specs/2026-12-03-maps-pairs-per-agent.md`). This README and `pairs_confirm_all.py` are committed together
before the run. It is a measurement of the maps glue on a simulated world, not a claim about anything else.

## Seeds and cases

Seeds **9490 to 9499**, unused until now: a search of `swarm/`, `tests/` and `docs/superpowers/` on this branch,
outside this folder, finds none of them, and the same search finds the controls 9340 (8 files) and 9470 (5). 9480 was
the first candidate; a partners test builds its world, so the range starts past it. Each seed runs at 450 and 1350
agents and noise 1e-3 and 1e-2: **40 cases**. No case is dropped.

## Arms

The development run's own `pairs_dev.py`, unchanged (as committed in b255254d), one process per case and arm under
the memory watchdog (2 GB, 600 s), one thread for the maths libraries. Every arm is scored by sync's sparse stages
with `fits.error` on the evaluated agents of the 50-agent world.
- **A**: every pair, `st.graph`.
- **E**: the exact cap, `graph_capped` at k = 20 with m past every station's holders.
- **S(4)**: the sampled cap with the m the development run chose by its rule.
- **S(8)**: a second arm. S(4) passed the development run's match with E at the rule's edge (17 of 20, all 3 misses
  at 450 agents), so the confirm carries the next m, and what follows from each outcome is fixed below, before the
  run, so m isn't chosen again afterwards.
- **control**, not an arm: A's graph, its fit by the sparse stages against the registered sync's.

A case an arm can't fit (a stage refuses, or an evaluated agent isn't placed) counts against that arm.

## What counts, in numbers (the development run's rules)

In one case, an arm **beats A** when its error is at most 0.95 of A's, and S(m) **matches E** when its error is at
most 1.05 of E's. Over the 40 cases, either holds when it holds in **at least 34 of 40**, the development run's rate
of 17 of 20 and the weights confirm's 34 of 40.

## Predictions (before running)

1. **Control:** the sparse stages' error is within 1e-9 of the registered sync's in 40 of 40 (development: within
   9.3e-14 in 20 of 20).
2. **E beats A** in at least 34 of 40 (development: 20 of 20).
3. **S(4) beats A** in at least 34 of 40 (development: 19 of 20).
4. **S(4) matches E** in at least 34 of 40. My judgement: near even odds, since the development rate sat exactly on
   the line. By size: at least 19 of 20 at 1350 agents (development: 10 of 10), and 12 to 18 of 20 at 450 (7 of 10).
5. **S(8)** beats A in at least 34 of 40 and matches E in at least 38 of 40 (development: 20 of 20 each, its error
   within 0.992 to 1.025 of E's).
6. **No arm is refused** in any case (development: none in 140 rows).

## What follows from each (fixed before the run)

- **S(4) beats A and matches E:** the sampled cap is confirmed with m = 4, and the scale runs use it.
- **S(4) misses either, and S(8) beats A and matches E:** the scale runs use m = 8, and S(4)'s shortfall is written
  down.
- **Neither matches E, but S(8) or S(4) beats A:** the sampled cap beats all pairs without reaching the exact cap. The
  scale runs use m = 8 if it beats A, otherwise m = 4, and the gap to E is written down.
- **Neither beats A:** the sampled cap doesn't keep its place. There are no scale runs of it, and the path to 100k
  agents is open again.
- The scale runs, as the spec has them: 4050 agents on the Mac with A, E and the chosen S(m), then 12,150, 36,450 and
  100,000 on the Pi, under the memory watchdog.

## Results (written after the run)

`pairs_confirm_all.py` wrote `pairs_confirm.jsonl` (200 rows: 40 cases, 5 runs each) on one thread on the Mac, from
05:38:17 to 05:44:03 UTC by its own clock. No row was refused, failed or killed, and in every case every arm placed
the same agents as A. The largest peak of any arm was 194 MB; the control's rows, with the dense sheaf, 106 to 510 MB.

| arm | beats A (at most 0.95 of its error) | error / A's | matches E (at most 1.05 of its error) | error / E's |
|---|---|---|---|---|
| E | 39 of 40 | 0.223 to 0.971 | | |
| S(4) | 40 of 40 | 0.228 to 0.944 | 37 of 40 (17 of 20 at 450, 20 of 20 at 1350) | 0.944 to 1.081 |
| S(8) | 39 of 40 | 0.226 to 0.962 | 39 of 40 (19 of 20 at 450, 20 of 20 at 1350) | 0.976 to 1.054 |

**The predictions:**
1. **Held.** The sparse stages' error was within 2.9e-13 of the registered sync's in 40 of 40, and their frames
   within 1.6e-13.
2. **Held.** E beat A in 39 of 40. Its miss is seed 9490 at 1350 agents and noise 1e-2 (0.971 of A's), where S(8)
   missed too.
3. **Held.** S(4) beat A in 40 of 40.
4. **Held.** S(4) matched E in 37 of 40: 20 of 20 at 1350 agents (at least 19 predicted) and 17 of 20 at 450 (12 to
   18 predicted). Its 3 misses are at 450 agents again, as in the development run: seed 9492 at both noises and 9496
   at 1e-2.
5. **Held.** S(8) beat A in 39 of 40 and matched E in 39 of 40 (its miss: seed 9493, 450 agents, 1e-3).
6. **Held.** No arm was refused in any case.

**So the sampled cap is confirmed with m = 4,** by the outcome fixed above, and the scale runs use it.

**Measured, not predicted:** seed 9499 at noise 1e-3 is a world where all pairs fit badly. A's error was 0.0070 at
450 agents, where the other nine seeds' were 0.0018 to 0.0039, and 0.0060 at 1350. E, S(4) and S(8) came to 0.0014 to
0.0016 at both sizes, so their smallest ratios to A (0.223, 0.228 and 0.226) are that seed's. I haven't checked why A
does badly there.

**Key order (Rio Grande's review of maps-scale, 63a3848c):** the draw walks each map in its key order, so maps equal
but for that order could give another graph. In all 90 worlds the development run and this one built (seeds 9470 to
9474 and 9490 to 9499, at 50, 450 and 1350 agents and both noises: 55,500 maps), every map's keys were already
ascending, and the same check flagged 450 of 450 maps with their keys reversed. So drawing in sorted order, the fix,
gives the same draws here, and both runs stand as run.
