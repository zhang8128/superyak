# Pairs per agent: the development run

Written 2026-12-03 (UTC) by Serenity, before any number below exists. It is step 6 of the pairs-per-agent spec
(`../../specs/2026-12-03-maps-pairs-per-agent.md`), the development run. A smoke run on seed 1 at 50 and 150 agents
checked that every kind of arm runs; it printed only the keys of each row. This README, `pairs_dev.py` and
`pairs_dev_all.py` are committed together before the run, so the commit's hash covers the predictions and the code.
It is a measurement of the maps glue on a simulated world, not a claim about anything else.

## Seeds and cases

Seeds **9470 to 9474**, kept for this run by the spec. A search of `swarm/`, `tests/` and `docs/superpowers/` finds
9470 and 9474 only where the spec and `tests/swarm/test_maps_partners.py`'s docstring say they're kept for it, and
9471 to 9473 nowhere; the same search finds the control 9340 in 7 files. Each seed runs at 450 and 1350 agents and
noise 1e-3 and 1e-2: **20 cases**. The anchor and the evaluated agents come from the 50-agent world, as
`drive.setup` takes them. No case is dropped.

## Arms

Each arm is one process under the memory watchdog (2 GB, 600 s), one thread for the maths libraries, so each row's
peak is its own (the watchdog's exact `child_peak_bytes`). Every arm is scored by one fit, sync by its sparse stages
(`rotations_sheaf_sparse`, `scales_log`, `offsets_global_pairs`; the spec's decision 3), with `fits.error` on the
evaluated agents.
- **A**: every pair, `st.graph`.
- **E**: the exact cap, `graph_capped` at k = 20 with m past every station's holders. It equals the weights runs' cap
  (`test_maps_ports.py`).
- **S(m)** for m = 2, 4, 8 and 16: the sampled cap, `graph_capped` at k = 20 drawing m holders per station held,
  seeded by the case's seed.
- **control**, not an arm: A's graph, its fit by the sparse stages against the registered sync's (dense sheaf,
  `offsets_global`).

A row records the error, the agents placed, the pairs kept, the graph's time, the fit's time and the peak. A case an
arm can't fit (a stage refuses, or an evaluated agent isn't placed) is written as refused, with the reason, and
counts against that arm.

## What counts, in numbers

In one case:
- an arm **beats A** when its error is at most 0.95 of A's (the weights confirm's rule);
- S(m) **matches E** when its error is at most 1.05 of E's.

Over the 20 cases, an arm beats A, or S(m) matches E, when that holds in **at least 17 of 20** (the weights confirm's
rate, 34 of 40). An arm that doesn't beat A **ties A** when its error is at most 1.05 of A's in at least 17 of 20, and
otherwise loses to A. A refused case counts as neither beating, matching nor tying.

**How m is chosen:** the smallest m that beats A and matches E, since the candidate loop's work grows with m (about
19 m n intersections). If no m matches E, the smallest m that beats A, with its gap to E written down. If no m beats
A, the sampled cap doesn't keep its place: the result is written down as a tie or a loss, there is no confirm of
S(m), and the path to 100k agents is open again.

## Predictions (before running)

1. **Control:** the sparse stages' error equals the registered sync's within 1e-9 of it in 20 of 20. In the partners
   run they agreed to 1.2e-13.
2. **E beats A** in at least 17 of 20. The weights confirm, on other seeds, had the same cap at most 0.95 of A's in 39
   of 40.
3. **The draw's recall decides S(m).** On the reviewer's simulation (1350 agents) the draw found 0.37, 0.59, 0.84 and
   0.97 of each agent's true top 20 at m = 2, 4, 8 and 16. So: S(16) matches E in 20 of 20; S(8) in at least 17 of
   20; S(2) in fewer than 17 of 20. My judgement for S(2): at 450 agents an agent has about 53 partners (2 x 11,839
   pairs / 450, the scale run) and S(2) draws up to 38, but at 1350 it has about 159, so S(2) falls short mostly at
   1350.
4. **m = 8 is chosen.** This follows from 3 if each S(m) that matches E also beats A.
5. **Placed and fitted:** every S(m) with m at least 4 places every evaluated agent and fits in 20 of 20. S(2) is
   refused in at most 2 of 20.
6. **Pairs:** E and every S(m) keep between 10 and 20 pairs per placed agent (each agent keeps 20, and a pair kept by
   both counts once). At 1350 agents that is at most a quarter of A's.
7. **The fit's time follows the pairs:** S(8)'s fit takes at most half of A's at 1350 agents in 10 of 10 cases.
8. **The build's time grows with m:** S(16)'s graph takes longer than S(2)'s in 20 of 20. Whether a sampled build is
   faster than `st.graph` isn't predicted at these sizes; the scale runs measure that, where A's pairs grow as the
   square.
9. **Memory:** every row is under the 2 GB limit, and S(8)'s peak is at most A's at 1350 agents in 10 of 10.

## What follows

- If an m is chosen, the confirm runs it on fresh seeds, pre-registered as the weights confirm was, and then the
  scale runs: 4050 agents on the Mac, then 12,150, 36,450 and 100,000 on the Pi (the spec).
- Times are one run each on the Mac, on one thread: 7 and 8 are written as measured, not as a result past these
  sizes.

## Results (written after the run)

Not yet run.
