# Pre-registration, draft 0: the swarm's (b) with model turns

Serenity, 2026-12-10. Draft 0: notes toward a pre-registration, not yet for a reader. No turn is run from it.

## Why this, now

The swarm modules spec (`2026-12-01-swarm-modules-design.md`), phase 4: "Model turns, through v2's room or the Stampede
launcher, only if (a) or (b) gains with stand-ins." Its pre-registration (`2026-12-02-swarm-preregistration.md`) decided
(a) and (c) by construction and left model turns to "follow the (b) result" with "its own pre-registration". (b)'s
results (`docs/superpowers/results/2026-12-02-swarm-b/README.md`, "What follows"): "(b) gains in part, so that decision
gets its own pre-registration." This is that pre-registration. The count module's answer since the 2026-12-02 amendment
is `forced`, with step 5's rule kept as the `witnesses` counter.

## What changes from stand-ins

With stand-ins, the world plants which steps each agent took by copying, and the counters are scored against that
label. A model turn has no planted label: whether it copied a step it was shown, or found the step itself, is not
written anywhere. So the first question of this pre-registration is what stands in for the truth.

## The runner

v2's room (branch `v2`, crates `room`, `turn` and `yak`): a turn that forgets, judged by a frozen check, on items made
from merged commits; each turn's walk is exported by `yak item walks`; turns can be offered a route, a shuffled route
or nothing (`docs/superpowers/specs/2026-11-16-v2-a-route-offered.md` on `v2`, revision 10). Stampede3
(`2026-09-12-stampede-launch.md`) runs populations of 32 to 128 open-model agents on Intel PVC nodes and needs SSH and
an allocation; it is not this pre-registration's runner.

## The mechanism, step by step (my reasoning, untested)

1. In v2's items a turn is told where its work is by its tests, and first names that file within seconds (the
   route-offered spec, section 9, "What follows now").
2. Unexposed turns converge: the second pilot's 16 walks named 22 different files between them, and 4 were named by
   every walk (the README, the notes for agents, the one source file all three items change, and the item's own
   check; `docs/reports/2026-11-16-v2-second-pilot.md` on `v2`, "What the walks hold").
3. So on these items many steps are taken by walks that were shown no taker: found from the task's own pointers.
4. `forced` counts, in each component, the arrived walks shown no walk taking the step. An exposed walk that takes a
   step it was shown is never counted as a finder, though on these items it likely found the step itself. So where
   the task points at its places, `forced` undercounts, and more so the more turns are exposed; `witnesses` is never
   above `forced`, so it undercounts at least as much. Counting walks overcounts only true copies.
5. So the prediction to register, before any turn: on v2's items, counting walks is closer to the truth than
   `forced`, and `forced` closer than `witnesses`. It can fail: a model shown a route may follow it where it would
   not have gone, and then `forced` gains.

## A stand-in for the truth: unexposed twins

For each item, `k` turns shown nothing estimate how often a step is taken with no exposure: `p(s)`, the share of them
that take step `s`. An exposed walk that takes a step it was shown found it itself with probability about `p(s)`
(my reading: a model's choice with exposure and without are not independent draws, which is what the twins can't
see). Each step's estimated finders: its unexposed takers, plus `p(s)` for each exposed taker. The counters are scored
by their error against that estimate, with an interval from `k`. This needs no label written by anyone.

## Ceiling first, with no turn: counted

`docs/superpowers/results/2026-12-10-swarm-model-turns-ceiling/`: the second pilot's 21 walks (all unexposed; three
tasks, each one model family), found as `yak item walks` exports named `<attempt>.jsonl` in a rehearsal folder.
- 11 of Claude's 15 walks have no step on their loop-erased route: they read the check, edit, and run the check again.
- Codex's 6 walks have routes of 2 to 5 files, and 9 of their 11 distinct steps are taken by one walk.
- The median walk's files are named by at least half its twins for 50% to 77% of its files.

So step 4 above holds for files, not steps: with steps, twins seldom agree, and `forced` may be close. The unit is
the first thing to fix, and the prediction is written per unit.

## Open

- The unit: files named, or (b)'s steps; a walk with no route step adds nothing to steps.
- Tasks whose tests don't name their places (v2's design C), where files may be shared less.
- The primary, my proposal: uptake of a shown walk's rare files against the sham uptake. Over what v2's
  shuffled arm shows of one walk (results README, `shown.py`), a rare shown file is in 32 of 140 pairs, none in
  check-freezable: run on these tasks, (b) is mostly decided by the twins. Run it small, or wait for design C.
- What an exposed turn is shown: (b)'s record is "which earlier walks each agent was shown", and v2's offer shows a
  route made from walks, not walks. Showing walks themselves is a new arm of the offer.
- `k`, and the cost: turn minutes and spend per item, from the pilot's own times.
- Which items: v2's scored list (`n` = 20) or the history items.

## Not in this

No change to v2's room, the store or the kernels; no turn before a reader approves the full pre-registration.
