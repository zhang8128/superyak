# Stage contracts for the maps glue: one conformance suite per port

Draft 2, 2026-12-02 (UTC), by Serenity, on `serenity/maps-stage-contracts` (from `serenity/maps-offsets` at 8b62ccc1).
A fresh reviewer read draft 1 (e72a33bb) and approved it with changes, all taken here; see "Review". It approves in
Andy's place (station law, section 3), and Andy can veto it.

## Why

The registered grid's fit A4 (sheaf rotations, log scales, tree offsets) lost to the plain chain in all nine cells.
The development run after it (`docs/superpowers/results/2026-12-02-maps-offsets-dev/`, predictions committed first at
37748635) found the cause. `stages.offsets_tree` carries each child's offset with the edge's own translation, which
belongs to the edge's own rotation and scale. It is right only for the tree's own frames, and with any other frames
it returns an answer without saying so. That breaks two rules of the modules spec
(`2026-12-01-swarm-modules-design.md`, "Rules"):
- Rule 2 says every implementation of a port passes the same conformance suite.
- Rule 4 says a module refuses input outside its range with a message.

The maps glue has no conformance suite per port yet, so nothing caught it.

## What was measured before writing this

The script is `docs/superpowers/results/2026-12-02-maps-stage-contracts/port_check.py`, run from 8b62ccc1 on
development seeds only. "Optimality" is the largest gradient of the stage's own objective with respect to an offset,
divided by the largest |z p|. It was measured on seeds 9200, 9201 and 9203, with 150, 450 and 50 agents at noise
1e-2, 1e-3 and 1e-4.

| Stage | Tree frames | Sheaf frames |
|---|---|---|
| `offsets_tree` (tree edges) | at most 2.2e-15 | **1.6e-2 to 2.1** |
| `offsets_tree_refit` (tree edges) | at most 4.4e-16 | at most 9.6e-16 |
| `offsets_global` (all shared pairs) | at most 8.7e-14 | at most 2.1e-13 |

Every rotation has modulus 1 to within 5.6e-16, and every scale is a positive real. Both are exactly 1 at the anchor,
for both implementations of each, and every offset is exactly 0 there.

The "range gap" is how far frames are from the tree's own: the largest, over tree edges, of
|z_child - z_parent u| / |z_parent u|. It was measured on those three cases plus seed 9204 (450 agents, noise 1e-4)
and seed 9202 (150 agents, noise 0):
- **Tree frames:** at most 3.7e-16.
- **Foreign frames** (sheaf frames, or tree rotations with log scales) **at noise 1e-4 or more:** at least 1.4e-2.
- **Foreign frames at noise 0:** at most 3.2e-14. There they are the tree's frames up to rounding, and
  `offsets_tree` is right on them.

## Decisions

1. **Three ports, each with one contract, and one suite that runs every implementation of a port.** It goes in
   `tests/swarm/test_maps_ports.py`, on development seeds only.
   - **Rotations** take the graph and give one complex number per placed agent. Each has modulus 1 to within 1e-12,
     and the anchor's is exactly 1.
   - **Scales** take the graph and give one positive real per placed agent, exactly 1 at the anchor.
   - **Offsets** take the graph and frames z, and give one complex number per agent, exactly 0 at the anchor. For
     every frames in the stage's range, the result is the least-squares optimum of the misfit at shared stations,
     over the stage's declared edges, to within 1e-9 of scale (measured: at most 2.1e-13).
   - Every port refuses invalid input with PortError (rule 4). Today `_frames` does that for offsets.
2. **Each offsets stage declares its edges and its range,** in a table beside OFFSETS:
   - `tree_refit` uses tree edges and takes any frames;
   - `global` uses all shared pairs and takes any frames;
   - `tree` uses tree edges and takes only frames within 1e-9 of the tree's own, by the range gap above. As names,
     that is rotations "tree" with scales "tree", which is what `fits.composes` reads.

   The suite runs each stage on frames in its range and checks optimality there. As a control, it also calls `tree`
   unchecked on sheaf frames and asserts that optimality fails, so the suite is shown able to catch this fault.
3. **`fits.composes(name)` says whether a fit's frames lie in its offsets stage's range, by stage names.** The table
   test asserts by value, not by skipping:
   - `composes` is True for chain, sync, A1, A2 and A3, named one by one;
   - `composes("A4")` is False;
   - the set of registered exceptions is exactly {"A4"}.

   A new fit that doesn't compose fails the test before it can be run.
4. **`offsets_tree` refuses frames outside its range, so rule 4 holds inside the stage, for every caller.** It checks
   the range gap on its own tree edges (u is already in `g.tree`) and raises PortError above 1e-9.
   - **The registered A4 keeps running:** `stages.offsets_tree_unchecked`, the current arithmetic without the check,
     is used only through a one-entry table in `fits`, `REGISTERED_EXCEPTIONS = {"A4": ...}`. It is named there with
     this spec as the reason, and `fits.frames` uses it for that name alone.
   - **Nothing registered changes:**
     - FITS keeps A4 as (sheaf, log, tree), and OFFSETS["tree"] stays `offsets_tree`.
     - The chain's own offsets pass the check and compute the same numbers.
     - A4 runs the unchanged arithmetic.
     - A suite test reruns the registered runs of seed 6000 at 50 agents (all three noises, spent seeds, as Rio
       Grande's redo at 08f4c79e did). It requires every fit's error to equal the committed `grid/rows.jsonl`
       exactly on the grid's own setup (Linux aarch64 with the stamp's versions: the Pi), and within 1e-9 relative
       elsewhere (amendment 1).
5. **`offsets_tree_refit` stays out of the fit table** until a pre-registration uses it, with fresh seeds, for A4r
   against sync and the chain. That pre-registration is separate work. This spec doesn't decide whether to make it.
6. **No measured claim.** A contract isn't a structure competing with a plain method, so "a structure keeps its place
   only by a measured gain" doesn't apply. This is a conformance check, the kind rule 2 asks for.
7. **The tolerances are checked only up to 450 agents.** The optimality gradient sums over an agent's edges, so its
   margin (2.1e-13 against 1e-9) can shrink as degrees grow. A run above 450 agents rechecks both margins first.

## How it is built (test-first)

1. Write `test_maps_ports.py`. Watch it fail:
   - `composes`, the range table, `REGISTERED_EXCEPTIONS` and `offsets_tree_unchecked` don't exist yet;
   - `offsets_tree` doesn't refuse sheaf frames yet;
   - the unchecked control must fail optimality on sheaf frames, as measured.
2. Add the smallest code that passes.
3. Mutate production code, one mutant per contract property and per added guard or constant. Each must fail the
   suite:
   - **Rotations:**
     - `rotations_sheaf` without normalising to modulus 1;
     - a rotation stage whose anchor isn't pinned to 1.
   - **Scales:**
     - `scales_log` returning the log instead of the scale (not positive);
     - a scale stage whose anchor isn't pinned to 1.
   - **The range check in `offsets_tree`:**
     - removed;
     - its tolerance loosened past 1.4e-2, the smallest foreign gap measured;
     - tightened below 3.7e-16, so that tree frames are refused.
   - **Declared edges:** `global` declared on tree edges, and `tree_refit` on all shared pairs.
   - **Ranges:** the range of `tree` widened to any frames.
   - **`composes`:** always True.
   - **`REGISTERED_EXCEPTIONS`:**
     - given a second fit;
     - used for every fit.
4. Run the swarm suite on the Mac, then one review by Rio Grande, as section 2 of the law asks.

## Out of scope

- The A4r pre-registration (decision 5).
- The n-category step 7 spec.
- Any change to the registered analysis or its rows.

## Amendment 1 (during the build, before any review of the code)

1. **"Exactly" holds only on the grid's own setup.** On this Mac (Python 3.13.5, numpy 2.4.3, scipy 1.17.1), the
   current head reproduces the committed errors of seed 6000 at 50 agents only to 4.1e-13 relative, even on one
   thread. The grid ran on the Pi (Python 3.14.8, the same numpy and scipy), and another BLAS sums in another order.
   - **So the test asks for exact equality only there,** on Linux aarch64 with the stamp's versions, which makes the
     exact check part of Rio Grande's Pi suite.
   - **Everywhere else it asks for 1e-9 relative.** A changed arithmetic would move an error far more than that;
     A4 through the checked `offsets_tree` would raise.
2. **The range check holds on every edge, not on a maximum.** A hostile-input pass found that Python's `max` skips a
   NaN after the first item, so a NaN u on any edge but the first passed the check, and an infinite or zero u raised
   a RuntimeWarning, not a PortError. `offsets_tree` now refuses on each edge whose z_parent u isn't finite or whose
   child is off by more than the tolerance, with warnings silenced only inside the check. A test covers NaN,
   infinite and zero u on the first and second edges, with u = 1 as the control.
3. **A guard proved redundant.** Mutating it away (u = 0 refused by "z_parent u != 0") survived: the tolerance bound
   already refuses it, since `_frames` refuses a frame of 0. So it was removed.

All 16 mutants run (step 3's list, and the range check's guards for NaN, infinity and warnings) fail the
suite.

## Review

A fresh reviewer read draft 1 (e72a33bb). It reran `port_check.py` and reproduced every number, then cross-checked
A4 against the chain in the grid's table (9 of 9). Verdict: approve with changes. Its findings, and what was done:
1. **The measurements reproduce.** No change needed.
2. **Required:** "rule 4 is met at the table" overstated the fix, because a direct caller of `offsets_tree` still got
   a quiet wrong answer.
   - **Taken, with the reviewer's suggested design:** the stage checks its own range and refuses (decision 4), and
     A4 alone runs unchecked through a named table.
   - **Measured before taking it:** the range gap separates tree frames (at most 3.7e-16) from foreign frames at
     noise 1e-4 or more (at least 1.4e-2).
3. **Required:** the rotations and scales contracts had no mutants. Taken: four production mutants (step 3).
4. **Required:** "composes always True" and "the exception widened" would survive a test that skips A4. Taken:
   decision 3 asserts every value, and `composes("A4")` is False.
5. **Suggested:** a mutant for the declared edges. Taken (step 3).
6. **Suggested:** the tolerances are checked only up to 450 agents. Taken as decision 7.
