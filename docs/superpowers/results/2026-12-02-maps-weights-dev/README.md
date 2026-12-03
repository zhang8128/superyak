# Weighting each pair by how well its shared stations fix it (development run)

Written 2026-12-02 (UTC) by Serenity, before any number below exists. Development seeds 9320-9322 only, the same
cases as `../2026-12-02-maps-partners-dev/`; no claim.

## Why

In the partners run, keeping each agent's 20 partners with the most shared stations gave a smaller sync error than
all pairs in 11 of 12 cases. My reading was that the sync stages weigh every pair alike, so a pair fitted from 2 or
3 noisy stations pulls as hard as one fitted from 20. If that is the cause, weighting each pair should do at least
as well as the cap while keeping every pair. Rio Grande (b41db10c) pointed out that the number of stations is not
what sets a pair's accuracy: their spread is. Two stations far apart fix a rotation better than six close together.

## The weight, derived from the world

`world.nested` adds complex Gaussian noise of one size in each agent's own frame, and frames differ in scale by up to
3 times. The pair fit maps far onto near, near = u far + v. To first order, the variance of u's angle, and of
log |u|, is proportional to 1/S_near + 1/S_far, where S is the shared stations' spread about their mean, sum |p -
mean p|^2, in each agent's own frame. ~~The far frame's spread alone counts only the near side's noise.~~
**Corrected after review** (Rio Grande, 147dff00, measured on the Pi; I rederived it and agree): in u's angle
and log |u|, 1/S_near carries the near side's noise and 1/S_far the far side's. The struck sentence is true of
u itself, not of these, and the weight is unchanged. So the
inverse-variance weight is **w = 1 / (1/S_near + 1/S_far)**. The noise's size is the same for every pair, so it
drops out. This derivation is mine and untested; arm C below tests it against the count.

## What it does

The same 12 cases, built as before with `drive.setup`. The rotations and scales stages take a weight per pair.
- The rotations are the top eigenvector of the sheaf matrix with each entry multiplied by its weight, read by the
  same rule as the registered stage (`_unit_rotations`).
- The scales are the weighted least squares of log |u| over the pairs (the weighted Laplacian).
- The offsets are `offsets_global_pairs`, unchanged. It already sums over every shared station.

Unweighted, these are the registered rotations and scales. A check in the script will hold them to the registered
stages within 1e-9.

The arms, each scored by `fits.error` on the evaluated agents:
- **A**: all pairs, unweighted (sync as it stands).
- **B**: all pairs, each weighted by its number of shared stations.
- **C**: all pairs, each weighted by w above.
- **D**: the cap from the partners run, k = 20 by shared stations, unweighted.
- **E**: the cap at k = 20, choosing partners by w, unweighted.
- **F**: at k = 5 and 10 with 1350 agents (refused unweighted), the count cap with B's weights and with C's.

It also records Spearman's rank correlation between the count and w over each case's pairs.

## Predictions (before running)

1. **The deciding comparison (Rio Grande's):** C's error is at most D's in at least 9 of 12 cases. If so, the cap
   is for speed only, and the accuracy belongs to the weights.
2. **The spread beats the count:** C's error is below B's in at least 8 of 12 cases. B's error is below A's in at
   least 10 of 12.
3. **The count and w rank pairs alike:** Spearman's correlation is at least 0.8 in every case. So E's error is within
   5% of D's in at least 10 of 12 cases.
4. **Weighting doesn't stop the piling up:** every F case is still refused. The weighted partner sums are at least
   as uneven as the partner counts.
5. **Rule for keeping a structure:** C (or B) earns a stage of its own only if its error is below A's by at least 5%
   in at least 10 of 12 cases. Otherwise the difference is written down as a tie.

## Results (written after the run)

`weights_dev.py` wrote `weights_dev.jsonl` (12 rows) on one thread on the Mac, in 121 s with a peak of 490 MB.
**Control:** unweighted, the script's rotations and scales equal the registered stages exactly (gap 0) in 12 of 12.
Errors below are each arm's over A's, all pairs unweighted.

| arm | what | error / A's, over 12 cases |
|---|---|---|
| B | all pairs, weighted by shared stations | 0.795 to 0.942 |
| C | all pairs, weighted by w | 0.664 to 0.904 |
| D | the count cap, k = 20 | 0.733 to 1.028 |
| E | the cap by w, k = 20 | 0.658 to 0.939 |

**The predictions:**
1. **Held: the accuracy belongs to the weights.** C's error was at most D's in 10 of 12 cases. The two exceptions
   were seed 9322 at 1350 agents, by 1.8% and 2.2%.
2. **Held.** C's error was below B's in 12 of 12 (the spread beats the count), and B's below A's in 12 of 12.
3. **Half held.** The count and w rank the pairs alike (Spearman's 0.907 to 0.919, 12 of 12), but **the "so" was
   wrong**. E was within 5% of D in only 6 of 12, and E's error was below D's in all 12 (0.898 to 0.995 of it). Ranked
   over all pairs, the two orders agree. Each agent's top 20 is a different question, and there w chose better.
4. **Held.** With either weighting, every F case was still refused (24 of 24: 6 cases, k = 5 and 10, two
   weightings), and so was the unweighted control (12 of 12). Weighting made the partner sums more uneven, not less.
   The largest over the smallest at k = 5 was 5.0 to 8.4 unweighted, 24.7 to 54.2 by count, and 84.4 to 446.8 by w.
5. **C passes the rule:** its error was at least 5% below A's in 12 of 12 (the smallest gain 9.6%). B passes too (12
   of 12), but C beat B in every case. So the weight w keeps its place, on development seeds only.

**Not predicted: C and E are close.** Weighting every pair by w and capping by w without weights: neither won
consistently. C had the smaller error in 5 of the 12 cases and E in 7 (E 0.658 to 0.939 of A, C 0.664 to 0.904). The
cap by w keeps 0.7% to 7.6% more pairs than the count cap, which took the three stages 4x faster at 1350 agents in
the partners run. So it should keep most of that speed, but this run timed nothing. Neither weighting fixes the
refusals at k = 5 and 10.

**Next:** a confirmatory run on fresh seeds, pre-registered before it runs, of A against C, E and the two together
(cap by w and weight by w). After that, w becomes a stage only through test-first work. It changes the answer, so it
would be a new fit beside sync, not a second implementation of sync's stages.
