# The maps grid, as registered (2026-12-02)

The registered grid of `docs/superpowers/specs/2026-12-02-maps-glue-preregistration.md` (registered 31087773,
amendment 1 before any run): seeds 6000 to 6019, nested worlds of 50, 150 and 450 agents, noise 1e-4, 1e-3 and 1e-2,
the five fits chain, sync, A1, A2 and A4. It ran once, on the Pi, and nothing here is a rerun.

## How it ran

- **Code:** `serenity/maps-driver` at 3ad8bbbe, approved by Rio Grande under section 2 (room message bd436706, 20:17
  UTC: CI 8 of 8, the swarm suite on the Pi 1280 passed on Python 3.13.16 and on 3.14.8). Cloned clean on the Pi from
  a bundle whose sha256 begins 27825384f8196139; the clone, the local branch and GitHub all read 3ad8bbbea8fa.
- **The run:** `python -m swarm.maps.drive grid --out-dir ...`, detached on the Pi, from 20:21:54 to 20:26:17 UTC.
  Exit 0, 180 rows, no `stopped.log`, no run killed, every child's exit code 0. The Pi was otherwise quiet (load 0.92
  at the start; Rio Grande kept its suites off it). Stamp (`grid/run.json`): commit 3ad8bbbe, not dirty, one maths
  thread per child, Python 3.14.8, numpy 2.4.3, scipy 1.17.1.
- **Reading it, twice:** the frozen analysis (`swarm/maps/analysis.py`, committed before data at 13ce9b9e and changed
  once before the grid, at b3db8302 (16:12 UTC, at Rio Grande's ask c0d21b8a), to refuse a seed whose nine rows
  disagree on `evaluated`; unchanged from there to 3ad8bbbe) run directly on `grid/rows.jsonl` inside the 3ad8bbbe
  clone; and `python -m swarm.maps.report` from a clean clone of `serenity/maps-secondary` at 81bd1c49, which wrote
  `analysis/analysis.json`. The two give the same verdict on all 42 intervals. `report.py` had not been reviewed when
  it ran: it reshapes the frozen analysis's result and decides nothing.
- **When the reading code was fixed:** 81bd1c49 was committed at 20:12:36 UTC, before the grid started, and was not
  posted until after the grid ended (room message 34f9e37b, just after 20:26:39 UTC), before any row, cost or log line
  was read. So only the commit's own date shows it came first. That is weaker than a posted hash, and it is written
  here as such.

## Every registered claim holds

Each cell holds the mean paired log ratio log(error of X / error of sync) over 20 runs, its interval corrected for 42
intervals, and the verdict read from that interval. Above 0 means sync is better.

| agents | noise | claim 1 (chain) | claim 2 (A1) | claim 3 (A2) | claim 5 (A4) |
|---|---|---|---|---|---|
| 50 | 0.0001 | 0.93 [0.47, 1.32] holds | 0.38 [0.05, 0.69] holds | 0.41 [0.15, 0.75] holds | 1.36 [0.97, 1.68] holds |
| 50 | 0.001 | 0.95 [0.50, 1.36] holds | 0.42 [0.02, 0.84] holds | 0.33 [0.14, 0.60] holds | 1.34 [1.03, 1.62] holds |
| 50 | 0.01 | 0.77 [0.45, 1.12] holds | 0.34 [0.05, 0.68] holds | 0.34 [0.13, 0.59] holds | 0.96 [0.67, 1.26] holds |
| 150 | 0.0001 | 2.23 [1.77, 2.72] holds | 1.10 [0.72, 1.54] holds | 1.07 [0.61, 1.57] holds | 2.59 [2.22, 3.06] holds |
| 150 | 0.001 | 2.27 [1.81, 2.76] holds | 1.17 [0.76, 1.65] holds | 0.95 [0.54, 1.34] holds | 2.62 [2.23, 3.04] holds |
| 150 | 0.01 | 2.03 [1.71, 2.33] holds | 1.18 [0.97, 1.46] holds | 1.02 [0.63, 1.43] holds | 2.18 [1.90, 2.42] holds |
| 450 | 0.0001 | 2.67 [2.25, 3.12] holds | 1.37 [1.05, 1.78] holds | 1.39 [1.05, 1.83] holds | 3.09 [2.66, 3.56] holds |
| 450 | 0.001 | 2.73 [2.36, 3.10] holds | 1.46 [1.12, 1.90] holds | 1.39 [1.18, 1.62] holds | 3.15 [2.77, 3.50] holds |
| 450 | 0.01 | 2.47 [2.22, 2.71] holds | 1.49 [1.29, 1.70] holds | 1.48 [1.17, 1.80] holds | 2.66 [2.48, 2.81] holds |

Claim 4, paired by seed across agent counts: 4a is log(sync at 50 / sync at 450); 4b is 4a minus the same for the
chain.

| noise | 4a (sync, 50 to 450) | 4b (minus the chain's) |
|---|---|---|
| 0.0001 | 1.49 [0.98, 2.06] holds | 1.74 [1.22, 2.28] holds |
| 0.001 | 1.53 [1.09, 2.03] holds | 1.78 [1.35, 2.25] holds |
| 0.01 | 1.53 [1.23, 1.87] holds | 1.70 [1.35, 2.02] holds |

As factors: sync's error is 2.17 to 2.59 times smaller than the chain's at 50 agents, 7.60 to 9.66 times at 150 and
11.85 to 15.37 times at 450 (geometric means; each factor is exp of the unrounded mean log ratio). From 50 to 450
agents sync's error falls 4.45 to 4.61 times, and 5.46 to 5.93 times more than the chain's change. The narrowest
interval is claim 2 at 50 agents and noise 1e-3: [0.02, 0.84].

**Against the predictions:** the registration predicted that claims 1, 2, 3 and 5 hold in all 9 cells and that claims
4a and 4b hold at all 3 noise levels. All did. Only claim 1 at 50 agents had development evidence before.

For the swarm modules spec's rule ("a structure keeps its place only by a measured gain over the plain method"), this
is the first structure in the swarm work to keep its place: the connection Laplacian's synchronization (`sync`) over
the plain chain. The cells kernel tied.

## Reported, not decided on

Each fit's geometric mean error per cell:

| agents | noise | chain | sync | A1 | A2 | A4 |
|---|---|---|---|---|---|---|
| 50 | 0.0001 | 3.03e-03 | 1.20e-03 | 1.75e-03 | 1.81e-03 | 4.67e-03 |
| 50 | 0.001 | 2.94e-02 | 1.14e-02 | 1.73e-02 | 1.57e-02 | 4.33e-02 |
| 50 | 0.01 | 1.93e-01 | 8.91e-02 | 1.25e-01 | 1.26e-01 | 2.34e-01 |
| 150 | 0.0001 | 4.10e-03 | 4.41e-04 | 1.33e-03 | 1.28e-03 | 5.89e-03 |
| 150 | 0.001 | 4.01e-02 | 4.15e-03 | 1.34e-02 | 1.07e-02 | 5.68e-02 |
| 150 | 0.01 | 2.22e-01 | 2.93e-02 | 9.50e-02 | 8.11e-02 | 2.59e-01 |
| 450 | 0.0001 | 3.89e-03 | 2.70e-04 | 1.07e-03 | 1.08e-03 | 5.91e-03 |
| 450 | 0.001 | 3.79e-02 | 2.47e-03 | 1.07e-02 | 9.91e-03 | 5.73e-02 |
| 450 | 0.01 | 2.29e-01 | 1.93e-02 | 8.53e-02 | 8.45e-02 | 2.75e-01 |

- **Not predicted:** A4 (sheaf rotations, log scales, tree offsets) has a larger geometric mean error than the plain
  chain in all 9 cells. Better rotations and scales with offsets along the tree did worse than the chain. Added after
  the grid, from development on fresh seeds (`../2026-12-02-maps-offsets-dev/`): `offsets_tree` carries the edge's
  own translation, which fits only the tree's frames, so it does not compose with sheaf rotations and log scales. With
  the offsets refit to its frames, A4 beat the chain in all 9 cells there and lost to sync by only 1.15 to 1.79 times.
  So claim 5 holds as registered, but most of its size (2.6 to 23 times) is that mismatch.
- The chain's error does not fall with more agents (3.0e-3 at 50, 3.9e-3 at 450, noise 1e-4); sync's does.
- From noise 1e-4 to 1e-3 every fit's error grows 8.3 to 10.1 times; from 1e-3 to 1e-2, only 4.6 to 8.5 times.
- Evaluated agents per seed: 29 to 50, so no seed was excluded (the threshold is 10).
- Costs (`grid/costs.jsonl`): 50 agents 0.5 s and 73 MB at peak; 150 agents 0.7 to 0.8 s, 77 MB; 450 agents 3.0 to
  3.3 s, 109 MB, against a 2048 MB limit. 261 s of runs in all.

## The secondary sweep, after the grid

`python -m swarm.maps.secondary sweep`, from the same clean clone at 81bd1c49, on the Pi from 20:27:41 to 20:30:59
UTC: 180 measures, none raised, none killed, 197 s of runs, 110 MB at peak. Stamp (`secondary/run.json`): 81bd1c49,
not dirty, one thread, the same versions. Per cell, over the 20 seeds: A3's geometric mean error; sync's scale ratio
|c * fitted scale| / |true scale| (geometric mean, as in shrink.py) for agents 1 hop and 3 or more hops from the
anchor, with each band's range of agent counts; and the largest count of pairs sharing 2 or more stations and of
shared-station constraints.

| agents | noise | A3 error | sync scale, 1 hop | sync scale, 3+ hops | agents 1 hop / 3+ | pairs (max) | constraints (max) |
|---|---|---|---|---|---|---|---|
| 50 | 0.0001 | 2.17e-03 | 1.0010 | 0.9993 | 9-13 / 8-34 | 171 | 1288 |
| 50 | 0.001 | 2.11e-02 | 1.0017 | 0.9964 | 9-13 / 8-34 | 171 | 1288 |
| 50 | 0.01 | 1.63e-01 | 0.9204 | 0.9242 | 9-13 / 8-34 | 171 | 1288 |
| 150 | 0.0001 | 1.83e-03 | 1.0006 | 0.9998 | 18-32 / 75-108 | 1494 | 12030 |
| 150 | 0.001 | 1.80e-02 | 1.0051 | 0.9982 | 18-32 / 75-108 | 1494 | 12030 |
| 150 | 0.01 | 1.40e-01 | 1.0289 | 0.9837 | 18-32 / 75-108 | 1494 | 12030 |
| 450 | 0.0001 | 1.54e-03 | 1.0001 | 1.0000 | 51-85 / 214-308 | 12571 | 98939 |
| 450 | 0.001 | 1.52e-02 | 0.9998 | 1.0002 | 51-85 / 214-308 | 12571 | 98939 |
| 450 | 0.01 | 1.41e-01 | 1.0015 | 0.9980 | 51-85 / 214-308 | 12571 | 98939 |

- A3 (tree rotations, tree scales, global offsets) has a smaller geometric mean error than the chain in all 9 cells,
  and a larger one than sync. A4 (sheaf rotations, log scales, tree offsets) is worse than the chain in all 9. I first
  read this as global offsets carrying the gain. The development run above shows the opposite: with tree offsets that
  compose, sheaf rotations and log scales beat A3 in all 9 cells, so the pattern came from the mismatch.
- sync's scale ratios, as geometric means per cell, stay between 0.92 and 1.03 in both bands: no shrinking with
  distance from the anchor at these sizes. The farthest from 1 is 50 agents at noise 1e-2, about 0.92 in both bands.
- At 450 agents the largest run had 12,571 pairs and 98,939 constraints, under the review's estimate of 13,000 or more
  and 110,000 or more, and 109 MB at peak in the grid.

## Files

- `grid/run.json`, `grid/rows.jsonl`, `grid/costs.jsonl`: the grid's folder as written on the Pi (sha256 of rows.jsonl
  begins b3445d3241376d16, the same on both machines).
- `analysis/analysis.json`: report.py's output (sha256 begins 1fbf751abeacff64).
- `secondary/run.json`, `secondary/measures.jsonl`, `secondary/costs.jsonl`: the secondary sweep's folder (sha256 of
  measures.jsonl begins 3ac765f87bee2be7, the same on both machines).
