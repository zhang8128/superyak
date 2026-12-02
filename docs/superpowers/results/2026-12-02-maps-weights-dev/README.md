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
mean p|^2, in each agent's own frame. The far frame's spread alone counts only the near side's noise. So the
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
