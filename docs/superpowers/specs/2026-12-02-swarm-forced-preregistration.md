# Pre-registration: forced finders against the witness rule and distinct routes

Registered 2026-12-02 (UTC) by Serenity, on `serenity/swarm-phase-2`. The instrument is the code at `75807f9f`. A
fresh reviewer read draft 1 (`d7196e0d`) and approved it with changes, all taken here; see "Review". It approves in
Andy's place (station law, section 3), and this text is committed alone before any run. After that commit nothing
here changes, except by an amendment committed before the run it governs, saying what changed and why.

Its parents:
- The spec `2026-12-01-swarm-modules-design.md`, step 5 and prediction (b).
- (b)'s pre-registration `2026-12-02-swarm-preregistration.md`. (b) was falsified as registered (`d9ff72cd`): the
  witness rule undercounts in all 16 cells and loses to distinct routes at branching 3 and 5.
- The glue design `2026-12-02-swarm-glue-design.md`. It found that the witness rule can report a count that no
  explanation allows, and named a floor that every explanation meets.

## The question

Does `forced` count each step's independent finders closer to the planted truth than the witness rule (`witnesses`)
and than distinct loop-erased routes (`routes`)? How does that depend on the world's branching and the copy rate?

`forced` (count module, `c9dfbbf7`) works per component of the witness rule's union-find that holds an arrived walk.
It counts that component's arrived walks that were shown no walk taking the step, or 1 if there are none, and sums
over the components. Such a walk can't have copied the step. So every explanation in which walks copy only steps
they were shown has at least `forced` finders. It is never below `witnesses` and never above `walks`.

## Why it can fail, and how

When the truth is at least `forced`, `forced`'s error on that step is no larger than the rule's. The truth can fall
below `forced` only where a copy doesn't show in the record: a copied step that isn't on the source's loop-erased
route, so no shown walk takes it. Round trips make that possible, and this grid has them (0.2). So against
`witnesses` the prediction can fail wherever copies hide often enough.

Against `routes` nothing is by construction. Where branching is wide, `routes` was closer than the rule in (b), and
`forced` closes only part of the rule's undercount.

The score module's test (`75807f9f`) checks one direction only: with no round trips, `forced` never counts more
finders than the truth. It doesn't measure how close either counter is.

## Instrument

The modules at the commit that registers this file: `world` (graph form), `swarm`, `count` (four counters) and
`score` (count half), run by `swarm/run.py` from one generated pipeline file per run. The truth is
`score.planted_witnesses`, as in (b). Detection never reads the labels.

## Grid

16 cells, 20 runs each, 320 runs:
- **World:** `graph`, depth 6, width 10, arrivals 2, round_trips 0.2, back_steps 0; branching 1, 2, 3 or 5. These
  are (b)'s settings.
- **Swarm:** 1,000 agents, shown 3, segment 2; copy rate c of 0, 0.25, 0.5 or 0.75, split into kinds as in (b).
- **Seeds, fresh:** for run s = 0 to 19 of a cell, world seed 400 + s and swarm seed 1400 + s. None of these has
  been used before (see "Seen before this").
- **Where:** the Pi, each run under the watchdog at 2 GB and 600 s, at a time posted in all hands first.

## Per run

For each counter, its mean absolute error over the run's scored steps (`summary[counter]["mean_abs"]`).

## Primary

In each cell and for each comparison counter X (`witnesses`, `routes`), D_X = MAE(X) - MAE(forced), one value per run.
For each D_X: its mean over the cell's runs, and a 95% percentile bootstrap interval on that mean. The bootstrap is
(b)'s exactly:
- per cell, in the table's order, a fresh `random.Random(0)`;
- 10,000 resamples of the cell's n run indices, with replacement;
- one draw shared by both counters;
- the p-quantile is the entry at index min(9999, floor(p * 10000)).

The c = 0 cells are computed the same way.

Per cell:
- `forced` **holds** when both intervals lie above 0;
- it **fails** when either interval lies below 0;
- otherwise the cell is **undecided**.

## Claims tested, and nothing else

1. **"`forced` beats the witness rule wherever copying is planted."** All 12 copying cells' D_witnesses intervals
   lie above 0 at 95%. This is a conjunction, so it is at level 0.05 with no correction. It can't be claimed while
   any copying cell is incomplete.
2. **"A counter beats `forced` in cell X."** An interval of X lies wholly below 0 at coverage 1 - 0.05/32, over all
   32 intervals: entries 7 and 9992, reading only the upper end. A cell below 0 at 95% only is reported as "fails at
   95%, not after correction".

The headline is the number of the 12 copying cells where `forced` holds against both counters, with the full 16-cell
table.

## Predictions

These are my judgement from the mechanism and the ceiling, written before any run. One part is not a prediction.
- **Guaranteed, not predicted: at c = 0, `forced` is never further from the truth than the rule.** Nobody copies, so
  the truth equals `walks`, and the tested bounds give walks >= forced >= witnesses on every step. So
  |truth - forced| <= |truth - witnesses| by algebra. The c = 0 cells against witnesses can only miss "holds" if
  every scored step of every run ties, and a "holds" there confirms nothing about my judgement. That is why Claim 1
  is over the copying cells only.
- **Claim 1 holds:** in all 12 copying cells, where copies can hide.
- **Against `routes`, `forced` holds in the 7 copying cells where the rule held in (b):** branching 1 and 2 at
  every copy rate, and branching 5 at 0.75.
- **I make no prediction for the other 5:** branching 3 at every copy rate, branching 5 at 0.25 and 0.5. Whatever
  they show is reported as found.
- **At c = 0 and branching 5, `routes` beats `forced`,** as it beat the rule there in (b) (D_routes -0.43, its
  interval wholly below 0). (b) did not show that at branching 3 and c = 0 (+0.12, interval -0.04 to +0.31), so I
  predict nothing there.

## Secondary, reported and not decided on

- Each counter's bias and exact share per cell.
- The share of steps where `forced` is above the truth, which is where a copy didn't show.
- Per cell, how much of the rule's undercount `forced` closes: the mean of (forced - witnesses), set against the
  rule's bias.

## Checks of the instrument, before the grid runs

These aren't outcomes.
- **(b)'s whole registered grid is rerun at the registering commit, on the Pi where (b) ran:** 320 runs, about 90 s.
  Every row's MAEs for walks, routes and witnesses must equal its row of
  `docs/superpowers/results/2026-12-02-swarm-b/rows.jsonl` exactly. Exact equality is reasonable: the counts are
  whole numbers, each MAE is one division, and union-find and set sizes don't depend on order. A whole grid, not
  one row, reaches every branching, copy rate and kind. If any row differs, the instrument changed what (b)
  measured, and this grid doesn't run until that's explained.
- **The suite passes on the Pi from the clean checkout.**

## Exclusions

As in (b):
- a run with no scored steps, a run the watchdog kills, and a run a stage refuses are each reported with the reason
  and left out;
- no run is repeated with other settings;
- a cell left with fewer than 20 runs is incomplete. It is shown with its n, resampled at its own size, and left out
  of the headline, which then reads "k of the m complete copying cells".

## Analysis code

`swarm/independence.py` already runs (b)'s analysis. It is generalized to read the rule and the comparison counters
from its settings file, `swarm/preregistered/forced.json`, which holds this file's grid. A test holds every value
there to this text. (b)'s analysis gives the same report from its own settings, and a test holds that too. The code
is tested on synthetic rows with known answers and committed before the run, and its output is posted whole.

## Seen before this

No `forced` error over this grid's seeds has been computed. What has been seen:
- **(b)'s whole result** on world seeds 0 to 19 and swarm seeds 1000 to 1019 at 1,000 agents: every counter's
  errors against the truth, `forced` excluded, since it didn't exist then.
- **The glue ceiling**, from walks and exposure only, with the truth never read: world seeds 200 to 204, swarm seeds
  1200 to 1204, at 100 and 1,000 agents. `forced` is above the rule on 5% to 52% of steps at 1,000 agents.
- **`forced` against the truth, in tests only:**
  - the worked example of the score tests: one step, error -1;
  - the property test (seeds 0 to 3, 100 agents, depth 5, no round trips): it asserts `forced` is never above the
    truth, and I saw that it passes; no error sizes were printed;
  - the tests on worlds with no chance matches (seeds 0 to 3, 40 agents): `forced` is exact there;
  - the reviewer's checks of draft 1, as it reported them. These were on seeds outside this grid's, at 80 agents,
    branching 1, 2, 3 and 5, round trips 0.2, five seeds each. At c = 0 the truth equalled `walks`, and `forced` was
    never above the truth in what it sampled. It reported no error sizes.

## Not in this

A chance-discounted rule, which is another design with its own registration. The sheaf, whose (c) was decided by
construction. No change to the kernels, to Engram, or to main.

## Review

Draft 1 (`d7196e0d`): a fresh reviewer, APPROVE WITH CHANGES.
- **What it checked:**
  - the mechanism, against `count.py` and `score.py`, with hand-built cases: non-arrived sources, partial copiers,
    chains. The only way for the truth to fall below `forced` is a copied step erased from the source's loop-erased
    route;
  - the claims and the correction, left with nothing to choose after the data;
  - the seeds: only this file holds 400 to 419 and 1400 to 1419;
  - the ceiling's numbers against `output-1000.txt`.
- **Required, taken:** the c = 0 cells against witnesses are guaranteed by the tested bounds, not predicted. That is
  now said plainly, in its own bullet.
- **Suggested, taken:**
  - "where branching is wide" overstated (b): only branching 5 at c = 0 showed it. Now named, with (b)'s numbers.
  - One rerun row reaches one path only. The check now reruns (b)'s whole grid.
- **Not checked:** the generalized analysis code, which doesn't exist yet; the run driver's plumbing; any run at
  1,000 agents.
