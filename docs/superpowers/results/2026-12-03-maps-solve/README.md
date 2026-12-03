# The iterative solve against the direct one, toward 100,000 agents (pre-registered)

Written 2026-12-03, before any row of this run. Branch serenity/maps-solve.

## Why

The pairs-per-agent scale runs (docs/superpowers/results/2026-12-03-maps-pairs-scale/, on serenity/maps-pairs-dev)
fit S(4)'s graph with the direct solve. On the Pi, at 36,450 agents, that fit ran out of its hour (3600.1 s, 6103.8
MB). (Added after the run, 2026-12-03: that was the loaded run. The quiet run, finished after this was written,
fitted 36,450 in 3,309.9 s, the fit 3,091.5 s, and neither run finished 100,000 within the hour.) The diagnosis
(posted in the room, 7ebc1d37) put the superlinear cost in one place: the direct solve's factorization (spsolve,
SuperLU) inside scales_log and offsets_global_pairs. swarm/maps/solve.py now holds CG, an iterative solve: conjugate
gradients with a Jacobi preconditioner, vouching for each answer by its true residual. The rule (Andy, 2026-12-01): a
structure keeps its place only by a measured gain over the plain method, and a tie is written down. Here the plain
method is the direct solve, and for the preconditioner it is CG without it.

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

Written 2026-12-03 at 11:22 UTC. Rows: `solve_confirm_mac.jsonl` (24: seeds 9701 and 9702, 450 to 12,150, 8903c0f1)
and `solve_confirm_pi.jsonl` (16: seed 9701, 450 to 100,000, 10:37:15 to 11:13:39 UTC, from an archive of dc8b9e45
inside Rio Grande's heavy-work lock, every row "locked": true). Beside them, `solve_confirm_pi-load.log`: the Pi's
`/proc/loadavg` once a minute, 37 samples, one-minute load mean 2.26, min 1.22, max 3.00. `score_solve.py`, as it
stood at b12e4134 before any Pi row was read, scored them (its 21 cases as expected); the list gives its output in
words. **All seven held,** and no key was run more than once.

- **1 HELD.** In 24 pairs where D and a CG arm both fitted, the largest |error / error_D - 1| is 2.34e-10.
- **2 HELD.** Every C and C0 row fitted on both machines, 100,000 included: 56 recorded calls, the largest relative
  residual 9.89e-12.
- **3 HELD.** At 4,050 C's fit took 0.2634 s against D's 0.6365 s (seed 9701) and 0.2593 s against 0.5701 s (9702);
  at 12,150 D's fit_s / C's was 6.445 and 6.946.
- **4 HELD.** At 12,150 C's peak was 0.329 and 0.336 of D's.
- **5 HELD.** C's iterations at 4,050 were 89 and 95, and at 100,000 102 and 106: 1.146 and 1.116 times.
- **6 HELD.** C's fit_s / graph_s on the Pi: 0.052 at 4,050, 0.053 at 12,150, 0.059 at 36,450 and 0.071 at 100,000
  (loads at the rows' starts 1.91, 2.76, 2.41, 2.27).
- **7 HELD.** C took fewer iterations than C0 in 14 of 14 rows; C's fit_s / C0's was 0.956 and 0.952 at 12,150 on the
  Mac and 0.892 at 100,000 on the Pi (loads 2.27 and 2.10).
- **NO DIRECT ANSWER** (the scorer's description where the Pi has no D row, its rule written after the Mac rows and
  before any Pi row; described, not predicted): C and C0 agree within 1e-8, |C0 / C - 1| 1.13e-10 at 36,450 and
  2.11e-11 at 100,000.

**What it decides,** by the section above, written before the run:

- **CG becomes the solve of the fit at scale,** since 1, 2 and 3 held: the S(4) path toward 100,000 calls scales_log
  and offsets_global_pairs with solve=CG, and the stages' default stays the direct solve. That wiring is a later
  commit, not this one.
- **Jacobi did not earn its place.** At 100,000 on the Pi C's fit took 42.89 s and C0's 48.07 s: 0.892 of it, a gain
  of 10.8% where the rule asked for 15%. So the tie is written down here, and CG's default becomes jacobi=False,
  though prediction 7 held. Jacobi took fewer iterations in every row (at 100,000, 102 and 106 against 153 and 273);
  fewer iterations alone is not a gain in time.

**Also described, not predicted.** On the Pi at 12,150 (seed 9701) D's fit took 45.06 s and C's 3.85 s (11.70 times),
and C's peak was 0.404 of D's. At 100,000 C's run took 662.7 s: the graph 606.8 s (0.916 of it), the fit 42.9 s
(0.065), at a peak of 1,693.5 MB. For scale only, since the seeds differ: pairs per agent's direct fit at 36,450
(seed 9501, the quiet run's row in `../2026-12-03-maps-pairs-scale/pairs_scale_pi-quiet.jsonl`) took 3,091.5 s at
6,087.6 MB, and C's here (seed 9701) took 12.9 s at 661.0 MB. C's error on seed 9701 falls from 450 to 36,450 (each
step 0.880 to 0.999 of the one before) and is 1.0008 of that at 100,000: 0.990 of its error at 1350, where pairs per
agent's prediction 5 asked for at most 0.9 on its own seed. From 12,150 to 100,000 it stays within 0.12% on this seed
(0.31% from 4,050).

**What follows** (my judgement, not registered): at 100,000 the graph is now the cost, 0.916 of C's run and 0.909 of
C0's, the arm that is now the default. That reopens what pairs per agent's results set aside while the fit took 0.934
of the run: a Rust port of the candidate loop (its spec's decision 6).
