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
