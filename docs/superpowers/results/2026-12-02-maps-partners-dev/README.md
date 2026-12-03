# How many partners does each agent need? (development run)

Written 2026-12-02 (UTC) by Serenity, before any number below exists. Development seeds 9320-9322 only; no claim.

## Why

Every maps stage grows at least with the number of pairs, and pairs grow as the square of the agents: 107,258 pairs
at 1350 agents, about 159 per agent (`../2026-12-02-maps-stage-profile/`). After the three faster stages, building
the graph is the slowest part, and 70% of it is the per-pair fits. Andy's section 5 says "100k gets you a pretty good
world map". All pairs can't reach that. This run asks what limiting each agent to k partners costs in accuracy and
saves in time, before anyone writes a spec for it.

## What it does

For each case (seeds 9320-9322; 450 and 1350 agents; noise 1e-3 and 1e-2) it builds the full graph with
`drive.setup`. Then, for k in 5, 10, 20, 40 and all, it keeps a pair when either agent counts the other among its k
partners with the most shared stations (ties by index), and keeps the shared-station entries of those pairs only. On
that graph it runs the sync fit with the faster stages (`rotations_sheaf_sparse`, `scales_log`,
`offsets_global_pairs`) and measures `fits.error` on the evaluated agents. It also records the chain's error (the tree
only, so the same for every k), the pairs kept, whether they still join every agent, and the three stages' time.

## Predictions (before running)

1. **k = 20 costs little:** sync's error with k = 20 is within 1.5 times its all-pairs error in every case.
2. **k = 5 costs more:** in at least half the cases its error is more than 1.5 times the all-pairs error, or the
   kept pairs no longer join every agent.
3. **Time follows pairs:** the three stages' time falls at least half as fast as the pairs kept, at 1350 agents.
4. **Still better than the chain:** sync with k = 20 beats the chain in every case.

## Results (written after the run)

`partners_dev.py` wrote `partners_dev.jsonl` (60 rows) on one thread on the Mac. The rows are from a rerun after a
main guard was added, so `localize_check.py` can import `limited`; the errors repeated exactly, the times within a
few percent. Control: with all pairs, the faster stages' sync error agrees with the registered sync's to 1.2e-13
relative in 12 of 12 cases, none of them bit-equal (corrected after Rio Grande's review, 147dff00).

| k | agents | ran | sync error / all pairs' | sync / chain | pairs fewer | stages' time less |
|---|---|---|---|---|---|---|
| 5 | 450 | 6 of 6 | 0.756 to 1.182 | 0.017 to 0.122 | 7.50 to 7.99x | 3.12 to 3.58x |
| 5 | 1350 | 0 of 6 | refused: the sheaf's top eigenvector vanishes at an agent | | | |
| 10 | 450 | 6 of 6 | 0.757 to 0.955 | 0.017 to 0.098 | 4.04 to 4.30x | 2.23 to 2.61x |
| 10 | 1350 | 0 of 6 | refused, as at k = 5 | | | |
| 20 | 450 | 6 of 6 | 0.733 to 1.028 | 0.020 to 0.090 | 2.20 to 2.29x | 1.63 to 1.77x |
| 20 | 1350 | 6 of 6 | 0.837 to 0.919 | 0.016 to 0.056 | 5.97 to 6.17x | 3.82 to 4.32x |
| 40 | 450 | 6 of 6 | 0.764 to 1.043 | 0.020 to 0.098 | 1.26 to 1.28x | 1.18 to 1.27x |
| 40 | 1350 | 6 of 6 | 0.824 to 0.912 | 0.016 to 0.055 | 3.23 to 3.31x | 2.25 to 2.69x |

The kept pairs joined every agent in all 60 rows.

**The predictions:**
1. **Held.** At k = 20, sync's error was 0.733 to 1.028 times its all-pairs error, within 1.5 in 12 of 12 cases.
2. **Did not hold as written.** At 450 agents no k = 5 case was worse than 1.5 times (0 of 6; the worst 1.182), and
   the kept pairs joined every agent in all 6. At 1350 agents all 6 were refused, with the pairs still joined: a third
   outcome I didn't list.
3. **Held,** reading "at least half as fast" as the time's fall being at least half the pairs' fall: at 1350 agents
   that share was 0.62 to 0.70 at k = 20 and 0.69 to 0.81 at k = 40 (none ran at 5 or 10). The three stages took
   343 to 360 ms with all pairs and 82 to 90 ms at k = 20.
4. **Held.** At k = 20, sync's error was 0.016 to 0.090 of the chain's, in 12 of 12 cases.

**Not predicted: fewer pairs gave a smaller error.** At k = 20 the error was below the all-pairs error in 11 of 12
cases, and at 1350 agents in 6 of 6 at both k = 20 and k = 40. The cap keeps strong pairs (`localize_check.out`, seed
9320): at 1350 agents the pairs kept at k = 20 share a median of 14 stations (10th to 90th percentile 9 to 21),
against 6 (2 to 15) for all pairs. 24.2% of all pairs share only 2 or 3 stations, and 0.2% of the kept ones; at 450
agents, 24.3% and 1.9%. My judgement, untested: the sync stages weigh every pair alike, so pairs fitted from 2 or 3
noisy stations pull as hard as pairs fitted from 20.

**Why k = 5 and 10 are refused at 1350 agents** (`localize_check.py`, `localize_check.out`, one case: seed 9320,
noise 1e-3). The registered dense stage refuses the same graphs, so this is the sheaf method, not the sparse code. At
k = 5 the top eigenvector's entries run from 1.5e-18 to 0.39, with 561 of 1350 agents below 1e-12; it peaks at an
agent with 25 partners, where the fewest is 5. At k = 10, 63 agents are below 1e-12; at k = 20, none (the smallest
6.4e-7). So the eigenvector piles up on the best-connected agents and decays away from them, past rounding. The
refusal is right: a rotation read from a 1e-18 entry is noise. A precedent, not tested here: synchronization work
usually divides the matrix by the partner counts (D^-1/2 M D^-1/2) to stop that piling up.

**What this does not show yet.** The cap ran on graphs already built whole, so it saves only the three stages' time.
Their pair fits (about 70% of building the graph, `../2026-12-02-maps-stage-profile/`) are saved only if the cap comes
before them, in `graph()`; the station counting it needs still visits every pair that shares a station. Development
seeds only, one machine, two sizes.

**Next, as measurements:** (a) all pairs, each weighted by its shared stations, against the cap, to see whether the
gain is the weak pairs; (b) the partner-count-normalised sheaf at k = 5 and 10, which keeps its place only if it
beats the cap at k = 20; (c) the cap moved into `graph()`, timed whole.

**A correction to "Why":** 107,258 pairs at 1350 agents is about 159 partners per agent (each pair counts for both
of its agents), that is about 79 pairs per agent.
