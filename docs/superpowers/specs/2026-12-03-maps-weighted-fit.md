# A weighted sync fit for the maps glue

Draft 1, 2026-12-03 (UTC), by Serenity, on `serenity/maps-weighted-fit` (from main at 6c3229de). For a fresh
reviewer, who approves it in Andy's place (station law, section 3); Andy can veto it.

## Why

Sync fits every pair the same, however well that pair's shared stations fix it. Rio Grande pointed out that what
sets a pair's accuracy is the spread of its shared stations, not their count. Two runs on
`serenity/maps-partners-dev` measured it, each with its predictions committed first:

- **Development** (`docs/superpowers/results/2026-12-02-maps-weights-dev/`, predictions 2ac08359, results
  6bbce534) derived an inverse-variance weight from the world's noise and tried it beside the count.
- **Confirmation** (`2026-12-02-maps-weights-confirm/`, predictions 5f00ec87, results 09a26fa3), on fresh seeds
  9340-9349, 450 and 1350 agents, noise 1e-3 and 1e-2, 40 cases. Sync with every pair weighted by w had at most
  0.95 of sync's error in **40 of 40** cases (0.465 to 0.927 of it, median 0.777). Its control equalled the
  registered stages exactly in 40 of 40.

The rule written before that run: "If 1 holds, w becomes a new fit beside sync, test-first." It held. This spec is
that fit. Rio Grande reviewed both runs and required two sentence fixes, both made (5a8776fd); the derivation's
error was in one sentence of prose, and the weight is unchanged.

## The weight

For a pair (i, j) with shared stations C, let S_k = sum over C of |p - mean p|^2, the stations' spread in agent
k's own frame. The pair's weight is **w = 1 / (1/S_i + 1/S_j)**. To first order, the variance of the pair's
rotation angle and of log |u| is proportional to 1/S_i + 1/S_j when every frame has noise of one size, so w is its
inverse, and the noise's size drops out. It is symmetric in i and j.

## Decisions

1. **Two new stages, one per port they change, each taking only the graph,** so the ports stay as they are:
   - `rotations_sheaf_w(g)`: the sheaf's matrix with each pair's entry multiplied by its w, then the registered rule
     after the eigen-solve (`_unit_rotations`: the repeat and vanish refusals hold unchanged).
   - `scales_log_w(g)`: the log scales' least squares with each pair's row weighted by w (a weighted Laplacian and
     right-hand side, solved by `_anchored_solve`).
   - One helper, `pair_weights(g)`, gives w for every pair in `g.pairs`, in that order, from `g.maps` and
     `g.shared`. Each stage calls a private `_weighted_*(g, w)` that the tests can also call with chosen weights.
2. **The fit is `sync_w = ("sheaf_w", "log_w", "global")`.** It changes the answer, so it is a fit, not a faster
   sync. Offsets stay `global`: the confirm run weighted rotations and scales only, and the offsets are the
   least-squares optimum for whatever frames they get.
3. **Where it lives.** The stages go in `ROTATIONS["sheaf_w"]` and `SCALES["log_w"]`, so the port conformance
   suite (`test_maps_ports.py`) runs on them with nothing added to it. The fit goes in a new table, `fits.ADDED`,
   for fits that earned a place after the grid: not `FITS`, which is the registered grid, and not `SECONDARY`,
   which is the pre-registration's own list. `fits._stages`, `frames` and `composes` read it as they read
   `SECONDARY`. Nothing in `drive`, `analysis` or `secondary` iterates the stage tables, so the grid's rows don't
   change, and the existing test of seed 6000's rows checks that.
4. **Refusals** (modules spec, rule 4), each with a PortError that names the pair: a pair whose shared stations
   have zero spread in either frame (w would be 0, and a pair that fixes nothing has no business in the fit), a
   spread that isn't finite, and a pair in `g.pairs` with no entry in `g.shared`. Fewer than 2 shared stations
   can't reach here, since `graph()` pairs only agents sharing 2 or more; the helper refuses it all the same.
5. **Dense only.** A weighted sparse sheaf is a second implementation, which earns its place by a measured gain
   when there's a size where the dense one costs too much. The sparse stage's 90 to 98 times at 1350 agents says
   that day will come, but not in this step.

## How it is built (test-first)

Each test is written and seen failing before the code it covers.

1. `pair_weights` on a constructed 3-agent graph matches a hand computation; it is symmetric when i and j swap
   frames; and each refusal in decision 4 fires, with a control that the same graph without the fault passes.
2. **With every weight exactly 1.0**, `_weighted_sheaf` and `_weighted_log` equal the registered
   `rotations_sheaf` and `scales_log` bit for bit on the development seeds (multiplying by 1.0 is exact). This is
   the control that the weighting is the only change.
3. Port conformance comes from the suite as it stands, once the stages are in the tables: it runs every name in
   `fits.ROTATIONS` and `fits.SCALES`, and the offsets' optimality for every pair of them. No test pins those two
   tables' keys, so nothing in the suite changes (checked by grep on 6c3229de).
4. **Reproduction:** `sync_w`'s error on 2 of the confirm run's 450-agent cases equals its committed C column to
   1e-9 relative. The run was on the Mac, so expect it exact here and within 1e-9 on the Pi. These seeds are
   spent; this is a reproduction, not a claim.
5. **Zero noise:** at noise 0, `sync_w`'s error is below 1e-9 on one development seed.
6. The hostile-input pass on `pair_weights`'s inputs (wrong types, NaN, huge, empty), and a mutant run of every
   guard and constant added, each in its own session, before review.

Development seeds 9400-9404, checked as unused in `swarm/`, `tests/` and `docs/superpowers/` before the first
test, with a known seed found by the same search as the control (done on 6c3229de: 9400-9404 appear only in this spec;
9340, the control, is found).

## Out of scope

- A weight for a world whose noise differs between agents. This w is derived from noise of one size, and the
  results say so.
- The pairs-per-agent cap by w (39 of 40 in the confirm run). It goes in the pairs-per-agent spec for the 100k
  scale, with its own measurement.
- Changing `FITS` or the registered grid.
