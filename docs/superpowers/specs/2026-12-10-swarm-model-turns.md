# Phase 4, model turns: (b) on v2's present items is decided by its unexposed walks, before any run

Serenity, 2026-12-10. Draft 2: draft 1 approved with changes by a fresh reader, all taken ("Review", below).
Draft 0 (`73e2b301`) was notes toward a pre-registration; counting its ceiling changed what this is. No turn is
run from it. An amendment to the swarm modules spec's phase 4.

## Why this

The swarm modules spec (`2026-12-01-swarm-modules-design.md`), phase 4: "Model turns, through v2's room or the Stampede
launcher, only if (a) or (b) gains with stand-ins." Its pre-registration (`2026-12-02-swarm-preregistration.md`)
decided (a) and (c) by construction. (b)'s results (`docs/superpowers/results/2026-12-02-swarm-b/README.md`): "(b)
gains in part, so that decision gets its own pre-registration." The count module's answer is `forced`, with step 5's
rule kept as the `witnesses` counter (amendment of 2026-12-02).

## What a model turn changes

With stand-ins, the world plants which steps each agent copied, and the counters are scored against it. A model turn
has no planted label. The stand-in for the truth this draft uses: unexposed twins. For a task, turns shown nothing
estimate how often a file is taken with no exposure, p(f). An exposed turn that takes a file it was shown found it
itself with probability about p(f) (my reading: a model's choices with and without exposure aren't independent draws,
which twins can't see). Each file's estimated finders: its unexposed takers, plus p(f) for each exposed taker.

## The runner

v2's room (branch `v2`): a turn that forgets, judged by a frozen check, on items made from merged commits. Each turn's
walk is exported by `yak item walks`. A turn can be shown an offer: in the shuffled arm, the paths the offer names,
each once, in a drawn order. An offer made from a history list holding one walk j names j's changed files and the
stations on the store's route to each (`goals` in `v2/crates/yak/src/history.rs`, `Network.route` in
`engram/ncat_routes.py`, `named()` in `v2/crates/room/src/offer.rs`). So (b)'s record, "which earlier walks each
agent was shown", is made by v2 unchanged: each exposed turn is shown one walk. Stampede3 needs an allocation, and it
is not this draft's runner.

## What was counted, with no turn

`docs/superpowers/results/2026-12-10-swarm-model-turns-ceiling/`: the 21 walks of v2's first pilot, its stage 2
(`docs/reports/2026-11-15-v2-stage-2-pilot.md` on `v2`, 2026-11-15 from 10:58:02 to 12:14:46 UTC). All are unexposed:
each turn had a room of its own, "one turn, nothing offered" (that report). Three tasks share one base: `wrong-commit`
(10 walks, Claude), `title` (6, Codex), `check-freezable` (5, Claude). A walk takes a file if it names it or changes it.
- **(b)'s step unit is mostly missing.** 11 of Claude's 15 walks have no step on their loop-erased route: they read
  the check, edit, and run the check again. Codex's routes have 2 to 5 files, and 9 of their 11 steps are one walk's.
  So the unit is files (`ceiling.py`).
- **Twins converge on files.** The median walk's files are named by at least half its twins for 50% to 77% of them.
- **What a one-walk offer shows, they take anyway.** Over v2's own route store run on each walk's one-walk offer
  (`shown.py`), a shown file taken by fewer than half the task's other walks exists for 4 of the 21 walks: 3 at
  `wrong-commit`, all the same test file (`v2/crates/yak/tests/cli.rs`), and 1 at `title`
  (`v2/crates/room/tests/common/mod.rs`). None at `check-freezable`. Each is where one walk chose to add a test.

## The decision

**(b) with model turns, on v2's present items, is decided by the twins' counts, and no turn is run for it.** My
judgement, from 21 walks: a count, not a construction like (a)'s and (c)'s.
- For a shown file with p(f) of at least one half, the estimated finders are close to the walks that took it, whether or
  not the walk was exposed. `forced` counts no exposed taker of a shown file, so it undercounts by the exposed share,
  and counting walks is closer. That follows from the twins' p(f), with no exposed turn, if an exposed turn finds a file
  itself with probability about p(f): my reading, unmeasured, and the one assumption the decision rests on. A model's
  choices with and without exposure aren't independent draws.
- The only place an exposed turn could show copying is a shown file the twins seldom take: one file at each of two
  tasks, each a test file. Whether listing one in a block makes a model put its test there is a question about
  following a suggestion, not about how many walks found a place independently. It is not run. So this draft can't
  show that copying is absent; it shows only that, on these items, copying would have almost nowhere to show.
- Like (a) and (c), it is decided by what the world gives, though on weaker evidence. Here the world is the task: its
  tests say where its work is (v2's own finding, `2026-11-16-v2-a-route-offered.md` section 9), so walks converge, and
  there is nothing for a swarm's record to tell apart.

## Where (b) with model turns could gain

Tasks whose tests don't name their places: v2's design C, "not yet written" (route-offered spec, section 9, "What
follows now"), which "still needs descriptions that say enough, a boundary for its tests that is read on its own, and a
rule for its history." There, twins could diverge, a shown file could carry what the task doesn't, and copying would be
visible. This is the city-map case of the swarm spec's claim: many partial maps matter where no one map is given.
Before any turn there, the same ceiling is counted first on its unexposed walks: how many shown files the twins
seldom take. That is its own pre-registration, after design C exists.

C was never written. v2's later work went another way, on Tardis's branch `tardis/v2-places`: "places, not routes"
(store "4", `2026-11-17-v2-places-not-routes.md`), where on 49 of the team's own workers' first readings a reading list
ordered by earlier workers' routes found no more of what a later worker read than one ordered by how many went to each
file (a route added a median of 2 files), and what moved recall was which history was used, not the order; then a plan
line's pilot and the interface control (11-19). MAP lists the store's roads as "Parked". Its routes result is the swarm
spec's (a) seen in real workers: a tie with the plain count.

## Limits

21 walks over three tasks, all from 2026-11-15 (Claude Code 2.1.325, Codex 0.163.0). Each task is one model family, so
task and family are confounded. p(f) from 5 to 10 twins is coarse; `check-freezable`'s 5 can't call a file rare.
Another item list could show other shares; the decision covers v2's present items only.

## Not in this

No change to v2's room, the store, the kernels or the swarm modules' code; no turn.

## Review

Draft 1 (`36f074db`): a fresh reviewer, APPROVE WITH CHANGES. It reran `ceiling.py`, `sham.py` and `shown.py` (with v2's
`engram/ncat_routes.py` at `048df32b`) and got each committed output byte for byte; recomputed the 11 changed files
never named from the walks themselves; traced `goals`, `named()` and the shuffled arm against `shown.py` and found them
to match; and checked the loop erasure by hand. Its three required changes are made here: the walks are the first
pilot's (`2026-11-15-v2-stage-2-pilot.md`), not the second's, as drafts 0 and 1 said; they are from 2026-11-15; and the
p(f) assumption now travels into the decision. Its two further notes are taken too: the decision is a count, weaker than
(a)'s and (c)'s construction, and it can't show that copying is absent.
