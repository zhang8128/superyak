# A weighted sync fit for the maps glue

Draft 2, 2026-12-03 (UTC), by Serenity, on `serenity/maps-weighted-fit` (from main at 6c3229de). A fresh reviewer
read draft 1 (3090f698) and approved it with one required change, taken here with its three suggestions; see
"Review". It approves in Andy's place (station law, section 3), and Andy can veto it.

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
   when there's a size where the dense one costs too much. The unweighted sparse stage was 43 to 44 times faster at
   1350 agents on the Mac (`2026-12-02-maps-stage-profile/sheaf_gain.out`) and 90 to 98 times on the Pi (Rio
   Grande's timing in the room, b25a765c, not committed), which says that day will come, but not in this step.

## How it is built (test-first)

Each test is written and seen failing before the code it covers.

1. `pair_weights` on a constructed 3-agent graph matches a hand computation; it is symmetric when i and j swap
   frames; and each refusal in decision 4 fires, with a control that the same graph without the fault passes. A
   spread tiny but above zero is honest input, not refused: its w is tiny, finite, and comes with no warning.
2. **With every weight exactly 1.0**, `_weighted_sheaf` and `_weighted_log` equal the registered
   `rotations_sheaf` and `scales_log` bit for bit on the development seeds (multiplying by 1.0 is exact). This is
   the control that the weighting is the only change. And on a hand-worked graph of 4 agents with chosen weights
   that differ pair by pair, both match a computation written out in the test, so a weight landing on the wrong
   pair fails.
3. Port conformance comes from the suite as it stands, once the stages are in the tables: it runs every name in
   `fits.ROTATIONS` and `fits.SCALES`, and the offsets' optimality for every pair of them. No test pins those two
   tables' keys (checked by grep on 6c3229de), so the stages' conformance needs no change. Step 6 changes the
   two tests that run every fit.
4. **Reproduction:** `sync_w`'s error on 2 of the confirm run's 450-agent cases equals its committed C column to
   1e-9 relative. The run was on the Mac, so expect it exact here and within 1e-9 on the Pi. These seeds are
   spent; this is a reproduction, not a claim.
5. **Zero noise:** at noise 0, `sync_w`'s error is below 1e-9 on one development seed.
6. **The fit tables:** `fits.composes("sync_w")` is True, and the port suite's two tests that run every fit read
   `fits.ADDED` as well as `FITS` and `SECONDARY`, so `sync_w`'s offsets are checked to come from its own stage.
7. The hostile-input pass on `pair_weights`'s inputs (wrong types, NaN, huge, empty), and a mutant run of every
   guard and constant added, each in its own session, before review.

Development seeds 9400-9404, checked as unused in `swarm/`, `tests/` and `docs/superpowers/` before the first
test, with a known seed found by the same search as the control (done on 6c3229de: 9400-9404 appear only in this spec;
9340, the control, is found).

## Found in building

- **Where `sync_w` was measured, and where it refuses.** Its gain is measured at 450 and 1350 agents only: 40 of 40
  confirm cases below sync, median C/A 0.777, at noise 1e-3 and 1e-2 (results 2026-12-02-maps-weights-confirm). At
  50 agents it refuses 2 of the 5 development seeds at each noise 1e-4, 1e-3 and 1e-2, with "the sheaf's top
  eigenvector vanishes at an agent"; the unweighted sheaf's smallest entry on them is 8.7e-7, far above the guard.
  At 150 and 450 agents it refuses none of those seeds, but its smallest entries over them (1.7e-10 and 2.3e-8) are
  4e5 and 2.6e4 times smaller than the unweighted sheaf's (6.8e-5 and 5.9e-4). So below 450 agents `sync_w` has no
  measured gain: a caller who picks it for a small swarm can get a refusal, and how accurate its rotations are where
  the entries are small but above the guard is not measured. `fits.ADDED`'s comment says where it was measured and
  where it refuses, and a test pins the refusal at seed 9401, 50 agents.
- **Why.** Without noise, the weighted sheaf's top eigenvector has at each agent the modulus of the weight matrix's
  Perron vector (equal to 6.7e-16 and 5.6e-16 on seeds 9400 and 9401 on the Mac; 4e-16 and 1.1e-15 on the Pi, Rio
  Grande). The weights span four orders of magnitude (4.9e-6 to 0.13 at 9401 with 50 agents), so that vector piles
  onto the strongest pairs: at an agent with one pair it is 3e-14, under the vanish guard's 1e-12.
- **A candidate, not built.** The random-walk form, D^-1 M (the top eigenvector of D^-1/2 M D^-1/2, times D^-1/2,
  with D each agent's summed weight), gives every agent the same modulus without noise (max/min 1.000000 on 9400 and
  9401). D^-1/2 M D^-1/2 alone gives moduli sqrt(d_i): it helps the guard a lot but doesn't clear it by construction
  (Rio Grande, cf3c722d, who caught my first wording of this). Either is a different fit and needs its own measured
  gain.
- **Step 4's "exact here" didn't hold as written.** `offsets_global` and `offsets_global_pairs` agree to rounding
  (about 1e-14), not bit for bit, because the right-hand side sums in another order. The test asserts `sync_w`'s own
  path against the committed C column to 1e-9 relative, on the Mac and on the Pi.
- **The hostile pass** (step 7) found that a position that isn't a number (a str, None, 10**400, a lone surrogate, a
  list, a Decimal) crashed `pair_weights`, where the registered stages refuse it as "not a finite position". It is
  now refused the same way, by `_finite_number`. A hand-built `Graph` with a wrong structure (a pair naming agent 9,
  `g.shared` None, a station list that is an int) crashes the registered stages as it crashes these; `st.graph`
  can't build one, so it is left to the builder. A pair naming agent -1 is weighed by the last agent's map, where
  `offsets_global` raises ValueError; also not reachable through `st.graph`.
- **Mutants** of every guard and constant added in steps 6 and 7: 9 run, 8 killed. The survivor dropped the
  `isinstance` guard on `ADDED`'s lookup, since no test asked for an unhashable name; the bad-name test now asks for
  `["sync_w"]`, which kills it and the same mutant on the `SECONDARY` line, uncovered since the grid.

- **Rio Grande's review of b6b25de5 found three more, all in what the weights do to the guards.** w carries position
  squared, and `_unit_rotations`' floor, 1e-9 * max(1, |lam|), is absolute below 1: every map times 1e-4 (seed 9401,
  450 agents) or 1e-5 (9400) was refused as "its top eigenvalue is repeated", though nothing is. Near the top of
  float range (40 agents on 3 stations, positions near 5e153) the weighted log's sums overflowed and the sheaf
  blamed a repeated eigenvalue. And an int position of 10**160 or 10**300, finite as a number, crashed `_spread`,
  which squared Python floats. The fix is Rio Grande's, with one addition: `_unit_weights` divides the weights by their
  largest before both stages, since a fit depends on its weights only up to one factor, and with the top weight 1
  the sheaf's largest eigenvalue is at least 1. The addition: weights spanning more than float range would make a
  ratio 0 or subnormal and drop a pair unsaid, so that is refused by pair. `_spread` takes complex positions, so a
  huge int is a spread that isn't finite. Tests: the same frames for every map times c from 1e2 to 1e-6; the
  weighted and unweighted stages agree near the top with no warning; the ints and the range refused. 7 mutants of
  the fix, 5 killed; the 2 survivors are killed by two tests added after the code (a subnormal ratio, and a graph
  with one agent and no pairs).

## Out of scope

- A weight for a world whose noise differs between agents. This w is derived from noise of one size, and the
  results say so.
- The pairs-per-agent cap by w (39 of 40 in the confirm run). It goes in the pairs-per-agent spec for the 100k
  scale, with its own measurement.
- Changing `FITS` or the registered grid.

## Review

A fresh reviewer read draft 1 (3090f698) on 2026-12-03 and approved it with changes. Its verdict is posted whole in
the room. Taken:
- **Required:** decision 5 cited "90 to 98 times at 1350 agents", which no committed file holds. It now cites the
  Mac's committed 43 to 44 times and names the Pi's 90 to 98 as Rio Grande's uncommitted timing.
- **Suggested, taken:** a hand-worked 4-agent test with weights that differ by pair (build step 2); `composes` and
  the port suite's every-fit tests reading `fits.ADDED` (step 6); a tiny nonzero spread as honest input (step 1).
  The reviewer's simulation found the variance formula 30 to 60% off when noise is as large as the spread, a regime
  no confirm row reached; a pair there gets a small weight either way, so it is recorded, not refused.

The reviewer also derived the weight independently from the world's noise and the closed pair fit, and found it by
simulation within 1 to 3% of the measured variance in six configurations, the same w right for both stages; and it
rechecked every number and commit id, the grep of the grid's modules, the bit-equality of weights of 1.0 (run), and
the seeds.

