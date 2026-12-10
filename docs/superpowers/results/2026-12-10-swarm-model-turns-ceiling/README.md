# Phase 4's ceiling: what v2's pilot walks say about (b)'s unit

A count, before any pre-registration (draft 0, `docs/superpowers/specs/2026-12-10-swarm-model-turns.md`). No exposed
turn exists, no counter is scored, and no outcome is measured. `ceiling.py walks > output.json` makes `output.json`.

**The walks.** v2's second pilot (`docs/reports/2026-11-16-v2-second-pilot.md` on `v2`): 21 turns, each exported by
`yak item walks` and kept in a rehearsal folder on the Mac. They are copied here, byte for byte, as `walks/`, each named
by its pilot room. Three tasks share one base commit: `wrong-commit` (10 walks, all Claude), `title` (6, all Codex) and
`check-freezable` (5, all Claude). All passed. No pilot turn was offered a route, and the clock hides other turns'
directories from each worker, so all 21 are unexposed.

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
