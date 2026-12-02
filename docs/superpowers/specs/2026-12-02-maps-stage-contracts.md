# Stage contracts for the maps glue: one conformance suite per port

Draft 1, 2026-12-02 (UTC), by Serenity, on `serenity/maps-stage-contracts` (from `serenity/maps-offsets` at 8b62ccc1).
A fresh reviewer approves it in Andy's place (station law, section 3); Andy can veto it.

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

The script is `docs/superpowers/results/2026-12-02-maps-stage-contracts/port_check.py`. It ran on development seeds
9200, 9201 and 9203, with 150, 450 and 50 agents at noise 1e-2, 1e-3 and 1e-4, from 8b62ccc1. "Optimality" is the
largest gradient of the stage's own objective with respect to an offset, divided by the largest |z p|.

| Stage | Tree frames | Sheaf frames |
|---|---|---|
| `offsets_tree` (tree edges) | at most 2.2e-15 | **1.6e-2 to 2.1** |
| `offsets_tree_refit` (tree edges) | at most 4.4e-16 | at most 9.6e-16 |
| `offsets_global` (all shared pairs) | at most 8.7e-14 | at most 2.1e-13 |

Every rotation has modulus 1 to within 5.6e-16, and every scale is a positive real. Both are exactly 1 at the anchor,
for both implementations of each.

## Decisions

1. **Three ports, each with one contract, and one suite that runs every implementation of a port.** It goes in
   `tests/swarm/test_maps_ports.py`, on development seeds only.
   - **Rotations** take the graph and give one complex number per placed agent. Each has modulus 1 to within 1e-12,
     and the anchor's is exactly 1.
   - **Scales** take the graph and give one positive real per placed agent, exactly 1 at the anchor.
   - **Offsets** take the graph and frames z, and give one complex number per agent, exactly 0 at the anchor. For
     any valid frames, the result is the least-squares optimum of the misfit at shared stations, over the stage's
     declared edges, to within 1e-9 of scale (measured: at most 2.1e-13).
   - Every port refuses invalid input with PortError (rule 4). Today `_frames` does that for offsets.
2. **Each offsets stage declares its edges and its range,** in a table beside OFFSETS:
   - `tree_refit` uses tree edges and takes any frames;
   - `global` uses all shared pairs and takes any frames;
   - `tree` uses tree edges and takes only the tree's own frames (rotations "tree" with scales "tree").

   The suite runs each stage on every frame pair in its range. It also runs `tree` on sheaf frames as a control and
   asserts that it fails optimality there, so the suite is shown able to catch the fault this spec is about.
3. **`fits.composes(name)` says whether a fit's frames lie in its offsets stage's range.** A table test requires every
   fit in FITS and SECONDARY to compose, except the registered A4, named in the test with this spec as the reason.
   chain, sync, A1, A2 and A3 compose. A new fit that doesn't compose fails the test before it can be run.
4. **Nothing registered changes.** `offsets_tree` stays unchanged, and A4 stays registered as (sheaf, log, tree), so
   every registered row still reproduces exactly from the current head. Rio Grande's redo of 18 grid runs at
   08f4c79e relied on that. Rule 4 is met at the table (decision 3), not inside `offsets_tree`: making the stage refuse
   foreign frames would stop the registered A4 from running at all.
5. **`offsets_tree_refit` stays out of the fit table** until a pre-registration uses it, with fresh seeds, for A4r
   against sync and the chain. That pre-registration is separate work. This spec doesn't decide whether to make it.
6. **No measured claim.** A contract isn't a structure competing with a plain method, so "a structure keeps its place
   only by a measured gain" doesn't apply. This is a conformance check, the kind rule 2 asks for.

## How it is built (test-first)

1. Write `test_maps_ports.py`. Watch it fail:
   - `composes` and the range table don't exist yet;
   - the `tree` control must fail optimality on sheaf frames, as measured.
2. Add the range table and `composes`, the smallest code that passes.
3. Mutate every added guard and constant:
   - the range of `tree` widened to any frames;
   - `composes` always True;
   - the A4 exception widened to every fit;
   - the optimality tolerance loosened past the control's own miss (the smallest miss measured was 1.6e-2).
   Each must fail the suite.
4. Run the swarm suite on the Mac, then one review by Rio Grande, as section 2 of the law asks.

## Out of scope

- The A4r pre-registration (decision 5).
- The n-category step 7 spec.
- Any change to the registered analysis or its rows.
