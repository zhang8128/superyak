# Phase 4's ceiling: what v2's pilot walks say about (b)'s unit

A count, before any pre-registration (draft 0, `docs/superpowers/specs/2026-12-10-swarm-model-turns.md`). No exposed
turn exists, no counter is scored, and no outcome is measured. `ceiling.py walks > output.json` makes `output.json`.

**The walks.** v2's first pilot, its stage 2 (`docs/reports/2026-11-15-v2-stage-2-pilot.md` on `v2`, 2026-11-15):
21 turns, each exported by
`yak item walks` and kept in a rehearsal folder on the Mac. They are copied here, byte for byte, as `walks/`, each named
by its pilot room. Three tasks share one base commit: `wrong-commit` (10 walks, all Claude), `title` (6, all Codex) and
`check-freezable` (5, all Claude). All passed. Each turn had a room of its own, "one turn, nothing offered" (that
report), so all 21 are unexposed.

**The unit.** (b)'s unit is a step on the loop-erased route of a walk that arrived. Here a walk's stations are the files
its steps name, in order; its route is them loop-erased; its steps are the route's pairs. For each walk, p is the share
of the same task's other walks that take the same step, or name the same file.
"Files p >= 0.5" is the median walk's share of its files with p of at least one half.

| Task | Walks | One file | End at start | Route lengths | No step | Steps (by one walk) | Files p >= 0.5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| wrong-commit | 10 | 4 | 8 | 1 (8 walks), 2 (2) | 8 | 1 (0) | 0.5 |
| title | 6 | 0 | 0 | 2, 2, 3, 4, 5, 5 | 0 | 11 (9) | 0.7738 |
| check-freezable | 5 | 2 | 3 | 1, 1, 1, 3, 3 | 3 | 2 (0) | 0.75 |

**What it shows.**
- **(b)'s unit mostly isn't there for Claude's walks.** 11 of its 15 walks have no step on their route: a walk reads the
  task's check, edits a file, and runs the check again, so loop erasure cuts it back to the check.
- **Codex's walks have routes, and their steps are seldom shared.** 9 of the 11 distinct steps are taken by one walk;
  the median step's p is 0.
- **Files are shared.** The median walk's files are named by at least half its twins for 50% to 77% of its files.

**What follows for the pre-registration (my judgement).** The prediction depends on the unit, so the unit is fixed
before any turn. With files, unexposed twins converge, so an exposed walk naming a shown file likely found it itself,
and `forced` undercounts: counting walks is likely closer. With steps, twins seldom agree, so an exposed walk taking a
shown step is more likely a copy, and `forced` may be close; but most of Claude's walks have no step. Draft 0's
mechanism held only at the file level, which it did not say.

**Limits.** 21 walks over three tasks; each task is one model family, so task and family are confounded. The tasks
point at their places through their tests (v2's own finding). Tasks that don't, as v2's design C would need, could
give other shares.

## The sham uptake: the baseline an exposed arm must beat

`sham.py walks > sham.json`, from the same 21 unexposed walks. For each ordered pair of a task's walks (i, j), j is
taken as if i had been shown it. j's rare files are those it names that fewer than half of the task's other walks
(neither i nor j) name. The sham uptake is the share of those files that i names, though i was shown nothing: chance.

| Task | Walks used for each p | Shown walks with 0 / 1 / 2 / 3 rare files | Rare files named by chance | Sham uptake |
| --- | --- | --- | --- | --- |
| wrong-commit | 8 | 36 / 45 / 9 / 0 of 90 | 14 of 63 | 0.2222 |
| title | 4 | 10 / 13 / 2 / 5 of 30 | 12 of 32 | 0.375 |
| check-freezable | 3 | 8 / 6 / 0 / 6 of 20 | 14 of 24 | 0.5833 |

A shown walk has a median of one rare file, so an exposed turn gives about one observation, and the shown walk must be
drawn from those with one. With three walks to judge by, check-freezable's "rare" includes a file one of three name.

**What v2's room can show, unchanged.** Its shuffled arm lists the paths an offer names, each once, in a drawn order.
An offer's paths (`named()` in `v2/crates/room/src/offer.rs` on `v2`) are its goals, the files its chosen turns
changed, and the stations on the roads to them: not every file a walk named. So an offer made from one walk shows
that walk's changed files and its route to them. The sham uptake above counts every file; the one a pre-registration
uses counts only what the arm would show.

## What the arm would show, and the sham over it

`shown.py walks > shown.json` runs v2's own route store (`engram/ncat_routes.py` at `048df32b`, its pure layer; the
kernel modules stubbed, never called) on an offer made from each pilot walk alone. Here a walk takes a file if it
names it or changes it. Summed over the walks, 11 changed files were never named (4 in check-freezable, 7 in
wrong-commit; changed by a shell command), and counting only named files made them look rare.

| Task | Files shown per walk | Pairs with a rare shown file | Taken by chance |
| --- | --- | --- | --- |
| wrong-commit | 1 to 3 | 27 of 90 | 6 of 27 (0.2222) |
| title | 2 to 6 | 5 of 30 | 0 of 5 |
| check-freezable | 2 to 3 | 0 of 20 | none to count |

**What it shows (my judgement).** On these tasks, what the arm shows of one walk is almost all files its twins take
anyway: a rare shown file in 32 of 140 pairs, none in check-freezable. So (b) with model turns, run here, would be
mostly decided by the twins, as (a) and (c) were decided by construction: counting walks near the truth, `forced`
undercounting by the exposed share. Copying can be seen only in the 32 pairs, about one file a turn. Where it could
matter more are tasks whose tests don't name their places (v2's design C), which don't exist yet.

**For a new turn shown one walk** (`walks_with_a_rare_shown_file` in `shown.json`: j's shown files that fewer than half
of all the task's other walks take): 4 of the 21 walks have one. Three at wrong-commit share one file,
`v2/crates/yak/tests/cli.rs`; one at title has `v2/crates/room/tests/common/mod.rs`. Each is a test file one walk
chose to add to. The 32 pairs above count those few files again and again.
