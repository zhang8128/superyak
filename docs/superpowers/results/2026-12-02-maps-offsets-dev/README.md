# Why A4 lost to the chain: tree offsets that don't compose (development, 2026-12-02)

Development after the registered grid (`../2026-12-02-maps-glue-grid/`), on seeds 9200 to 9204, which are neither
reserved (6000-6019) nor spent (3000-3304). Nothing here changes a registered claim, fit or result.

## The question

In the grid, A4 (sheaf rotations, log scales, tree offsets) had a larger error than the plain chain in all 9 cells,
though its rotations and scales are the better ones. `stages.offsets_tree` sets `w[child] = w[parent] + z[parent] * v`,
where v is the edge's translation, fitted together with the edge's own u. With the chain's frames,
`z[child] = z[parent] * u` exactly and the two agree. With sheaf and log frames, `z[child] = z[parent] * u * (1 + e)`
for some small e, and every point of the child is moved by `z[parent] * u * e * p`, in proportion to its distance from
the child's local origin, and the move is carried down the tree. So `offsets_tree` composes only with tree rotations
and scales: the registration's "an ablation is a different tuple, not new code" assumed stages that compose.

`stages.offsets_tree_refit` refits each child's offset to the frames it is given, at the stations it shares with its
parent. On the chain's own frames it is `offsets_tree` (tested to 1e-12); A4r is A4 with it.

## Predictions, written and committed before any run of compose.py

From the mechanism above, my judgement:
1. A4 is again worse than the chain in every cell here (the grid's pattern, on fresh seeds).
2. A4r's geometric mean error is smaller than the chain's in every cell.
3. A4r's is larger than sync's in every cell: tree offsets still add up along the tree, where global ones average.
4. No prediction for A4r against A3 (tree rotations and scales, global offsets).

If 2 fails, the mechanism above is not the cause, or not all of it.

## Results (run at 20:39 UTC, after the commit 3774863580d2 that holds the predictions above)

`compose.py` on the Mac under the watchdog, one maths thread: 45 runs, 9.7 s, 128 MB at peak, exit 0. `rows.jsonl`
holds every run. Geometric mean error per cell over the 5 seeds, and how many seeds went each way:

| agents | noise | chain | A4 | A4r | A3 | sync | A4r below chain | A4r above sync |
|---|---|---|---|---|---|---|---|---|
| 50 | 0.0001 | 1.79e-03 | 3.85e-03 | 1.06e-03 | 1.41e-03 | 8.91e-04 | 5 of 5 | 5 of 5 |
| 50 | 0.001 | 1.70e-02 | 3.52e-02 | 1.03e-02 | 1.34e-02 | 8.52e-03 | 5 of 5 | 5 of 5 |
| 50 | 0.01 | 1.26e-01 | 1.92e-01 | 8.68e-02 | 9.84e-02 | 7.52e-02 | 5 of 5 | 5 of 5 |
| 150 | 0.0001 | 2.72e-03 | 5.71e-03 | 8.30e-04 | 1.32e-03 | 4.99e-04 | 5 of 5 | 5 of 5 |
| 150 | 0.001 | 2.70e-02 | 5.58e-02 | 7.42e-03 | 1.28e-02 | 4.16e-03 | 5 of 5 | 5 of 5 |
| 150 | 0.01 | 1.98e-01 | 2.46e-01 | 4.19e-02 | 1.28e-01 | 2.57e-02 | 5 of 5 | 5 of 5 |
| 450 | 0.0001 | 3.16e-03 | 7.08e-03 | 4.65e-04 | 1.46e-03 | 2.99e-04 | 5 of 5 | 5 of 5 |
| 450 | 0.001 | 3.10e-02 | 6.56e-02 | 4.22e-03 | 1.37e-02 | 2.55e-03 | 5 of 5 | 5 of 5 |
| 450 | 0.01 | 2.17e-01 | 2.52e-01 | 2.98e-02 | 1.29e-01 | 1.97e-02 | 5 of 5 | 5 of 5 |

**Predictions:** 1, 2 and 3 hold in all 9 cells, and 2 and 3 on every seed. For 4, with no prediction: A4r is better
than A3 in all 9 cells.

What it shows, on 5 development seeds and not as a tested claim:
- **The mechanism is the cause, or most of it.** Refitting the tree offsets to the frames turns A4 from 2.2 to 15.6
  times worse than A4r into A4r, 1.4 to 7.4 times better than the chain.
- **Global offsets earn less than claim 5 measured.** Against tree offsets that compose, sync is better by 1.15 to 1.79
  times (A4r / sync). The grid's claim 5 measured 2.6 to 23 times against `offsets_tree`. Claim 5 holds as registered,
  since sync does beat A4 as defined; most of its size is the mismatch, not tree against global offsets.
- **The rotations and scales carry most of the gain, not the offsets.** A4r (sheaf rotations, log scales, tree offsets)
  beats A3 (tree rotations and scales, global offsets) in all 9 cells, by 1.13 to 4.33 times. This corrects my reading
  of the grid's secondary rows ("the fits with global offsets beat the chain"), which came from the mismatch.
- **For the modules:** a stage has to say what it assumes. `offsets_tree` assumes the tree's frames, so swapping only
  the rotation and scale stages is not the ablation it looks like. Making `OFFSETS["tree"]` the refit would change no
  chain result (they are equal on the chain's frames) and would change A4; the registered fits name the old one, so
  that is a decision for a later spec, and a registered A4r against sync would need fresh seeds.
