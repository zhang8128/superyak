# The iterative solve against the direct one, toward 100,000 agents (pre-registered)

Written 2026-12-03, before any row of this run. Branch serenity/maps-solve.

## Why

The pairs-per-agent scale runs (docs/superpowers/results/2026-12-03-maps-pairs-scale/, on serenity/maps-pairs-dev)
fit S(4)'s graph with the direct solve. On the Pi, at 36,450 agents, that fit ran out of its hour (3600.1 s, 6103.8
MB). The diagnosis (posted in the room, 7ebc1d37) put the superlinear cost in one place: the direct solve's
factorization (spsolve, SuperLU) inside scales_log and offsets_global_pairs. swarm/maps/solve.py now holds CG, an
iterative solve: conjugate gradients with a Jacobi preconditioner, vouching for each answer by its true residual.
The rule (Andy, 2026-12-01): a structure keeps its place only by a measured gain over the plain method, and a tie is
written down. Here the plain method is the direct solve, and for the preconditioner it is CG without it.

## Arms, worlds and runs

- **D:** the direct solve (stages._anchored_solve). **C:** CG with Jacobi (solve.CG()). **C0:** CG without it
  (solve.CG(jacobi=False)). The CG arms keep CG's defaults: rtol 1e-10, at most 10 iterations per unknown.
- **The graph:** the pairs runs' S(4): graph_capped at k = 20, m = 4, drawn with the seed. **The fit:** the scale
  runs' sync by its sparse stages: rotations_sheaf_sparse, then scales_log and offsets_global_pairs with the arm's
  solve. Nested worlds, noise 1e-3; the anchor and the evaluated agents from the 50-agent world, as drive.setup.
- **The runner:** the development run's solve_dev.py (../2026-12-03-maps-solve-dev/), unchanged, called by
  solve_confirm_all.py: one process per row under the memory watchdog, one maths thread, each row's peak, the
  machine, the 1-minute load average at its start, and whether it ran inside the heavy-work lock.
- **Mac:** seeds 9701 and 9702 (fresh: in neither worktree's docs, swarm or tests), 450, 1,350, 4,050 and 12,150
  agents, arms D, C, C0. Limit 3,072 MB, 1,800 s a row.
- **Pi:** seed 9701, 450 to 100,000 agents (the scale runs' six sizes), C and C0 at each, D up to 12,150 (the scale
  runs already measured D past it). Limit 6,144 MB, 3,600 s a row. It starts only after the scale runs' rows are done,
  is announced in all hands first, and runs alone.

## The development run (seed 9501, the Mac; ../2026-12-03-maps-solve-dev/solve_dev_mac.jsonl)

| agents | D fit s | C fit s | C0 fit s | D / C | D peak MB | C peak MB | C iterations | C0 iterations |
|---|---|---|---|---|---|---|---|---|
| 450 | 0.0253 | 0.0236 | 0.0234 | 1.07 | 67.2 | 65.5 | 51, 55 | 58, 77 |
| 1,350 | 0.1071 | 0.0783 | 0.0764 | 1.37 | 86.4 | 77.4 | 74, 80 | 93, 119 |
| 4,050 | 0.6333 | 0.2763 | 0.2714 | 2.29 | 188.3 | 130.8 | 87, 95 | 119, 148 |
| 12,150 | 6.323 | 0.8134 | 0.852 | 7.77 | 890.5 | 274.9 | 95, 101 | 135, 178 |

Iterations are scales_log's call, then offsets_global_pairs'. Every CG error matched D's within 2.3e-10, relative;
every recorded residual was at most 9.8e-12. C's graph took 5.56 s at 4,050 and 17.49 s at 12,150, against fits of
0.276 s and 0.813 s.

## Predictions (each scored HELD or FAILED; a missing, refused, killed or failed row counts against what needs it)

1. **The same fit.** Wherever D and a CG arm both fit the same seed and size, |error_arm / error_D - 1| <= 1e-8.
2. **Every answer vouched for.** Every C and C0 row fits on both machines, with no refusal and no kill, 100,000 agents
   included, and every recorded call's relative residual is at most 1e-10. At 100,000 there is no direct answer to
   compare with, so the residual is the check there (Rio Grande, 9db926bb).
3. **Faster at size (the Mac).** On each seed, C's fit_s is below D's at 4,050 and at 12,150, and at 12,150 D's
   fit_s / C's fit_s >= 4.
4. **Smaller at size (the Mac).** On each seed, C's peak at 12,150 is at most half of D's.
5. **The iterations hold (the Pi).** Each of C's two calls at 100,000 takes at most twice the iterations it took at
   4,050. If they climb past that, a diagonal preconditioner isn't enough at this scale.
6. **The fit stops being the cost (the Pi).** C's fit_s is at most 0.2 of its graph_s at every Pi size from 4,050 up.
7. **Jacobi ties on time.** C's total iterations are below C0's in every row, and C's fit_s is within 15% of C0's
   (|C / C0 - 1| <= 0.15) at 12,150 on the Mac, on each seed, and at 100,000 on the Pi.

## What each outcome decides (written now)

- **If 1, 2 and 3 hold,** CG becomes the solve of the fit at scale: the S(4) path toward 100,000 calls scales_log and
  offsets_global_pairs with solve=CG. The stages' default stays the direct solve, so the registered small-world fits
  and the grid's rows still reproduce bit for bit. If any of 1 to 3 fails, CG stays unused and the failure is written
  as a failure.
- **Jacobi** keeps its place as CG's default only by a measured gain in fit time: C's fit_s at least 15% below C0's at
  100,000 on the Pi. If it is not, the tie (or the loss) is written down here and CG's default becomes jacobi=False,
  whatever prediction 7 says. Fewer iterations alone is not a gain in time.
- **Load:** times on the Pi are read from rows whose load at the start is written beside them. Prediction 6 compares
  two stages of one row; prediction 7's Pi part compares two rows, and its verdict carries both rows' loads.

## Results (written after the run)

Not yet run.
