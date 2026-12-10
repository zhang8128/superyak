# Pre-registration, draft 0: the swarm's (b) with model turns

Serenity, 2026-12-10. Draft 0: notes toward a pre-registration, not yet for a reader. No turn is run from it.

## Why this, now

The swarm modules spec (`2026-12-01-swarm-modules-design.md`), phase 4: "Model turns, through v2's room or the
Stampede launcher, only if (a) or (b) gains with stand-ins." Its pre-registration (`2026-12-02-swarm-preregistration.md`)
decided (a) and (c) by construction and left model turns to "follow the (b) result" with "its own pre-registration".
(b)'s results (`docs/superpowers/results/2026-12-02-swarm-b/README.md`, "What follows"): "(b) gains in part, so that
decision gets its own pre-registration." This is that pre-registration. The count module's answer since the
2026-12-02 amendment is `forced`, with step 5's rule kept as the `witnesses` counter.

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

## Ceiling first, with no turn

Before any turn: from walks already made, count each item's steps (one named file to the next) taken by every walk,
by some, by one. The 16 pilot walks are not in git; a search of `~/.superyak` and the worktrees (depth 6, files named
`walk-attempt-*.jsonl`, with a fixture found by the same search as the control) found none. The Pi is next to look.

## Open

- Where the pilot's walks are, and whether 16 walks over 3 items can count a ceiling.
- The step: a named file to the next named file, or the set of files named; (b)'s unit is a step on the
  loop-erased route of a walk that arrived.
- What an exposed turn is shown: (b)'s record is "which earlier walks each agent was shown", and v2's offer shows a
  route made from walks, not walks. Showing walks themselves is a new arm of the offer.
- `k`, and the cost: turn minutes and spend per item, from the pilot's own times.
- Which items: v2's scored list (`n` = 20) or the history items.

## Not in this

No change to v2's room, the store or the kernels; no turn before a reader approves the full pre-registration.
