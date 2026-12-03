# The weighing's development run: P, A and V on the Mac

The second measurement of `docs/superpowers/specs/2026-12-03-maps-graph-weighing.md` ("Measured before it keeps its
place", item 2), written with its runner before any of its rows ran (2026-12-03, UTC, by Serenity). It decides
nothing by itself: decision 8 reads the confirm on the Pi. It says which arms go to that confirm.

## What it measures

The capped graph's build (`partners.graph_capped` at k = 20, m = 4) with each arm of its `weighing`:

- **P**, the build as it stands: `stages._weigh`, its station checks, then the spreads and w;
- **A**, the same arithmetic without the station checks (`stages._weigh_checked`), after `_checked_maps`;
- **V**, one agent's candidates weighed at once in numpy, by A again for an agent V would refuse.

On the ceiling's world (`../2026-12-03-maps-weigh-ceiling/`): `world.nested` at noise 1e-3, the anchor from the
50-agent world of the same seed. Fresh seeds 9811 and 9812; 1,350, 4,050 and 12,150 agents; every position shifted by
0, 1e6 (1 + i) or 1e9 (1 - i) in each agent's own frame (decision 6). That is 18 cells, and 3 arms in each, each arm
in its own process under the memory watchdog, one thread for the maths libraries.

Each process builds twice and keeps the faster (`graph_s`), and both times (`builds_s`). Each row hashes its Graph
(`graph_sha256`: agents, anchor, pairs, tree and shared, every float to its last bit). P runs first in each cell, and
A and V get its hash: `same_as_p` must be true (decision 5). A row whose Graph differs builds P again, untimed, and
reports how many kept pairs differ, the largest difference in u and v, and, for an unshifted world, the fit's error
beside P's (the solve runs' fit, rotations then the anchored solve D). A shifted world's fit error is not computed:
this runner doesn't shift the world's truth.

## What it decides

An arm goes to the confirm on the Pi (36,450 and 100,000 agents, seed 9813, the spec's item 3) unless:

- any of its rows builds a Graph other than P's in the same cell (decision 5), or
- at 12,150 agents, unshifted, its build is no faster than the arm it would replace (A against P; V against A) in
  both seeds.

## A smoke run first, and what it showed

Before writing the predictions, I ran the smoke plan (`weigh_dev_all.py smoke`: seed 9701, 450 agents, all three
shifts; its rows are not kept) to see the scripts run, and one cell with a wrong hash to see the difference report.
Every A and V row had P's hash, and P kept 5,668 pairs, as the ceiling's smoke run did. The faster builds, unshifted:
P 0.2968 s, A 0.2637 s, V 0.1511 s (A / P 0.89, V / A 0.57). Shifts moved no arm's build by more than 2%. These
informed the predictions below.

## Predictions

1. Every A row has `same_as_p` true (by construction: the same arithmetic in the same order).
2. Every V row has `same_as_p` true too, at every shift. The risk, named in the spec: a last-bit difference at the
   cap's boundary. At the 1e9 shift V's w can differ from P's by a few parts in 1e10 (measured in GREEN, c451d9ae).
3. Every row's two builds give the same hash (`builds_agree`).
4. At 12,150, unshifted, A / P is between 0.80 and 0.95 in both seeds. Whether it clears the spec's 10% bar is close
   to even, in my judgement: the smoke's 0.89 sits right at it.
5. At 12,150, unshifted, V / A is between 0.45 and 0.70 in both seeds, clearing the 15% bar.
6. No shift moves any arm's build by more than 10% from the same arm's unshifted build at the same seed and size.
7. Every row's peak is under 1,000 MB (the ceiling's P at 12,150 peaked at 344.9 MB).

Not predicted, reported: the pairs kept at each size for these seeds, and how A / P and V / A move with the size.

## Running it

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-dev/weigh_dev_all.py mac

Rows go to `weigh_dev_mac.jsonl`, appended, one per process, in the order of the plan.

## Results, run 1 (V as at 15fd4e42)

Run 2026-12-03 (UTC), 14:09:07 to 14:20:47, on the Mac (1-minute loads 1.62 to 3.32), 54 rows in
`weigh_dev_mac.jsonl`, every process exiting 0 and none killed. The faster build of two, in seconds:

| agents | seed | P (0, 1e6, 1e9) | A (0, 1e6, 1e9) | V (0, 1e6, 1e9) | pairs |
|---|---|---|---|---|---|
| 1,350 | 9811 | 1.370, 1.379, 1.380 | 1.208, 1.184, 1.187 | 0.648, 0.637, 0.642 | 21,268 |
| 1,350 | 9812 | 1.451, 1.434, 1.447 | 1.239, 1.241, 1.236 | 0.660, 0.655, 0.671 | 21,246 |
| 4,050 | 9811 | 5.125, 5.204, 5.172 | 4.399, 4.454, 4.434 | 2.324, 2.333, 2.355 | 73,881 |
| 4,050 | 9812 | 5.307, 5.315, 5.359 | 4.526, 4.540, 4.556 | 2.399, 2.399, 2.399 | 73,859 |
| 12,150 | 9811 | 16.825, 16.934, 17.016 | 14.475, 14.413, 14.528 | 7.641, 7.729, 7.701 | 235,349 |
| 12,150 | 9812 | 17.012, 17.089, 17.293 | 14.478, 14.693, 14.701 | 7.707, 7.782, 7.890 | 235,003 |

Against the predictions:

1. Held: every A row has P's Graph.
2. Held: every V row has P's Graph, at every shift.
3. Held: every row's two builds agree.
4. Held: A / P at 12,150, unshifted, is 0.860 (9811) and 0.851 (9812), inside 0.80 to 0.95, and under the 10% bar's
   0.90 on the Mac. Across all 18 cells it is 0.850 to 0.882.
5. Held: V / A at 12,150, unshifted, is 0.528 and 0.532, inside 0.45 to 0.70. Across all cells, 0.524 to 0.543.
6. Held: the largest move from a shift is 2.4%.
7. Held: the largest peak is 489.4 MB.

**V as run here has a fault,** found by Rio Grande's read of 15fd4e42 (0f3cca89), not by this run: it weighs a pair
that P refuses when a side's stations sit on one point. No such pair is in these worlds, so every V row still has
P's Graph, but run 1 is not a run of the V that may keep its place. 7644032e fixes V (it decides alone only inside a
band, and sends any other agent to A); run 2 below runs the whole plan again on it. Which arms go to the Pi is read
from run 2.

## Run 2, after the fix (7644032e), written before it runs

The same plan, as `weigh_dev_all.py mac2`, its rows in `weigh_dev_mac2.jsonl`. P and A are unchanged since run 1;
V now sends an agent to A when any of its spreads is outside [1e-300, 1e300] or at most 1e-24 of its own sum of
|p|^2. My reasoning, not measured: near the origin and at 1e6 no spread here comes near either edge, but at 1e9 two
shared stations a few thousandths apart give a spread about 1e-24 of that sum, so some agents there go to A.

1. Predictions 1, 3, 4 and 7 again, and prediction 2 for the fixed V.
2. V / A at 12,150, unshifted, is within 5% of run 1's in each seed.
3. Unshifted and at 1e6, V's build moves by at most 10% from run 1's in each cell.
4. At 1e9, V's build is between 0% and 30% slower than its unshifted build in the same run, seed and size.

## Results, run 2

Run 2026-12-03 (UTC), 14:31:35 to 14:43:21, on the Mac (1-minute loads 1.61 to 4.93), 54 rows in
`weigh_dev_mac2.jsonl`, every process exiting 0 and none killed, nothing else of mine running beside it (the mutants
of 7644032e ended at 14:31:15). The faster build of two, in seconds:

| agents | seed | P (0, 1e6, 1e9) | A (0, 1e6, 1e9) | V (0, 1e6, 1e9) | pairs |
|---|---|---|---|---|---|
| 1,350 | 9811 | 1.396, 1.389, 1.406 | 1.219, 1.214, 1.215 | 0.653, 0.652, 0.679 | 21,268 |
| 1,350 | 9812 | 1.457, 1.453, 1.451 | 1.249, 1.253, 1.244 | 0.680, 0.671, 0.710 | 21,246 |
| 4,050 | 9811 | 5.106, 5.151, 5.184 | 4.392, 4.409, 4.394 | 2.327, 2.362, 2.417 | 73,881 |
| 4,050 | 9812 | 5.197, 5.259, 5.289 | 4.475, 4.468, 4.513 | 2.385, 2.378, 2.508 | 73,859 |
| 12,150 | 9811 | 17.224, 17.108, 17.142 | 14.496, 14.634, 14.472 | 7.660, 7.867, 7.988 | 235,349 |
| 12,150 | 9812 | 17.090, 17.113, 17.511 | 14.570, 14.570, 15.044 | 7.832, 7.828, 8.367 | 235,003 |

Against run 2's predictions:

1. Held: every A and V row has P's Graph (and every Graph's hash is run 1's in the same cell); every row's two builds
   agree; A / P at 12,150, unshifted, is 0.842 and 0.853; the largest peak is 490.1 MB.
2. Held: V / A at 12,150, unshifted, is 0.528 and 0.537, against run 1's 0.528 and 0.532: changes of 0.1% and 1.0%.
3. Held: unshifted and at 1e6, V's build moves by at most 3.0% from run 1's.
4. Held: at 1e9, V's build is 3.8% to 6.8% slower than its unshifted build. That fits some agents going to A there;
   how many did is not counted in these rows.

**For the confirm:** neither arm is ruled out. No row's Graph differs from P's, and at 12,150, unshifted, A is faster
than P (A / P 0.84 to 0.86 over both runs) and V faster than A (V / A 0.53 to 0.54) in both seeds and both runs. Both
go to the Pi at 36,450 and 100,000 agents, seed 9813, where decision 8's bars decide: A at least 10% faster than P, V
at least 15% faster than A. On the Mac both clear them by a margin, A by 4 to 6 points and V by over 30.
