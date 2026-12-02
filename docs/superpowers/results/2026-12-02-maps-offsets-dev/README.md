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
