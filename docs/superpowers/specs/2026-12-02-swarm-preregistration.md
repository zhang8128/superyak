# Pre-registration: the swarm modules' predictions (a), (b) and (c)

Registered 2026-12-02 (UTC) by Serenity, on `serenity/swarm-phase-2`; the instrument is the code at `4cd0d869`. A
fresh reviewer read draft 1 (`ed26879c`) and draft 2 (`b368d120`) and approved draft 2; its findings are listed under
"Review". Its spec is
`2026-12-01-swarm-modules-design.md` ("The measure": pre-registered in its own commit before any run). A fresh
reviewer approves it in Andy's place (station law, section 3), and the approved text is committed alone before any
run of (b). After that commit nothing here changes, except by an amendment committed before the run it governs that
says what changed and why. No run of this grid has been made: what has been seen, including one earlier look at the
counters' errors on other data, is listed under "Seen before this".

## (a) Routing: decided by construction, not run

The spec's (a): later agents routed over cells reach a checked arrival in fewer steps than agents routed by shortest
paths over the same arrived walks. The cells graph is the loop-erased routes' steps, a subset of every arrived walk's
steps, and both are searched by cost with one search (`swarm/route.py`). So the cells route is never cheaper; it can
take fewer steps only by accident, as a dearer route that happens to be shorter. Counted over 200 planted worlds
(spec history, `fcdc5d94`): the two routes differ in 3 of 100 at depth 5 and none of 100 at depth 8, the cells route
dearer every time. (a) is written down as decided: the plain graph is kept. The instrument (`later`, `score-routes`)
stays for the case that reopens it: step 7's declared equivalences, which give the cells side something the walks
don't hold, in a later spec.

## (b) Independence: the run

**Question.** Does step 5's rule (`witnesses`) count each step's independent finders closer to the planted truth
than counting arrived walks (`walks`) or distinct loop-erased routes (`routes`), and how does that depend on the
world's branching and the copy rate?

**Instrument.** The modules at the commit that holds this file: `world` (graph form), `swarm`, `count`, and `score`
(count half), run by `swarm/run.py` from one generated pipeline file per run. The truth is `score.planted_witnesses`:
each arrived taker's step followed back through the labels, source by source while copied, to the walk that took it
on its own; the number of such finders. Detection never reads the labels. Labels list copied steps without their
places, so the truth refuses a copied step that a walk took more than once (`4cd0d869`): which one was copied is not
recorded. Without back steps that never happens (a station is revisited only through its own round trip, which loop
erasure always removes); a refusal would be an exclusion below.

**Grid.** 16 cells, 20 runs each, 320 runs:
- World: `graph`, depth 6, width 10, arrivals 2, round_trips 0.2, back_steps 0; branching 1, 2, 3 or 5.
- Swarm: 1,000 agents, shown 3, segment 2; copy rate c of 0, 0.25, 0.5 or 0.75, as kinds own (1 - c)/2,
  ignores (1 - c)/2, whole c/2, partial c/2.
- Seeds: for run s = 0 to 19 of a cell, world seed s and swarm seed 1000 + s.
- Where: the Pi, each run under the watchdog at 2 GB and 600 s.

**Per run.** The count stage's steps and the score stage's errors; for each counter, its mean absolute error over the
run's scored steps (`summary[counter]["mean_abs"]`).

**Primary.** In each cell and for each plain counter X (walks, routes): D_X = MAE(X) - MAE(witnesses), one value per
run; its mean over the cell's 20 runs and a 95% percentile bootstrap interval on that mean. Per cell, in the table's
order, `random.Random(0)` is made once and draws 10,000 resamples of the cell's n run indices with replacement (n = 20 unless the cell is incomplete); each resample
gives both counters' mean D, one draw for both. The p-quantile of the 10,000 sorted means is the entry at index
min(9999, floor(p * 10000)); the 95% interval is p = 0.025 and p = 0.975. The c = 0 cells are computed the same way;
they are only left out of the headline.
- (b) **holds** in a cell when both intervals lie above 0;
- (b) **fails** in a cell when either interval lies below 0 (a plain counter is closer);
- otherwise the cell is **undecided**.

**Headline.** The number of the 12 copying cells (c > 0) where (b) holds, with the full 16-cell table of both
differences and intervals. Predicted: (b) holds in all 12. The c = 0 row is reported as the rule's cost when nobody
copies; predicted there: (b) fails against walks, which is then exact, while the rule counts an exposed agent's chance
match as a copy (my judgement from the mechanism, not a count).

**Multiplicity.** Two claims are tested and nothing else; the per-cell table and the tally are descriptive.
- "(b) holds wherever copying is planted": every one of the 24 intervals of the 12 copying cells lies above 0 at
  95%. A conjunction (an intersection-union test), so it is at level 0.05 with no correction. It can't be claimed
  while any copying cell is incomplete.
- "(b) fails in cell X": an interval of X lies wholly below 0 at coverage 1 - 0.05/32, over all 32 intervals:
  p = 0.05/64 and 1 - 0.05/64, which are the entries at indexes 7 and 9992. Only the upper end is read, so each test's
  error is 0.05/64 and the 32 together at most 0.025. A cell below 0 at 95% only is reported as
  "fails at 95%, not after correction".

**Secondary, reported and not decided on.** Each counter's bias and exact share per cell; the sign of the witness
rule's bias, against its two named errors (a chance match after exposure counts low; copying the record doesn't show
counts high).

**Exclusions.** A run with no scored steps (none expected: see below), a run the watchdog kills, and a run a stage
refuses are each reported with the reason and left out; no run is repeated with other settings. A cell left with
fewer than 20 runs is **incomplete**. Its intervals come from the runs it has, and it is shown in the full table with
its n, marked incomplete. It is left out of the headline, which then reads "k of the m complete copying cells".

**Analysis code.** Written after this commit, tested on synthetic rows with known answers, and committed before the
run; it reads its settings from a JSON block it shares with this file's grid, and its output is posted whole.

## (c) Cost: pre-registered later

Amended: (c) is decided by construction, not run. See Amendment 1 below.

(c) waits on the glue module over `sheaf_core.py` reaching main. Its instance sizes, its cost unit (CPU seconds and
peak bytes from `wait4`, per stage, as `swarm.bench` measures them) and its equality check against `plain_count` are
pre-registered in their own commit once the glue module exists, before any (c) run.

## Seen before this

Treatment exposure only, from the labels and walks; no counter was computed or compared with the truth. Five runs per
cell at 100 agents (world seeds 0 to 4, swarm seeds 1000 to 1004), the grid above otherwise:

| branching | c = 0 | c = 0.25 | c = 0.5 | c = 0.75 |
| --- | --- | --- | --- | --- |
| 1 | 45 steps, 0% copied | 43, 51% | 39, 71% | 35, 63% |
| 2 | 54, 0% | 54, 42% | 47, 55% | 46, 65% |
| 3 | 70, 0% | 67, 41% | 59, 51% | 57, 65% |
| 5 | 77, 0% | 77, 40% | 68, 45% | 61, 60% |

Steps are scored steps per run; "copied" is the share of them with at least one arrived taker that copied the step.
Every cell has steps to score, and copying reaches 40% to 71% of steps wherever it is planted.

Earlier, a look at the counters' errors, on other data. Step 5's rule was fixed at `9267df7f` (12-01, 19:25 UTC) and
hasn't changed since (`cf01e5de` only moved loop erasure into ports). After that, two things were seen:
- At `cf01e5de` (posted dee2ad44), on one 12-agent pipeline run (`swarm/pipelines/cells.json`: depth 3, width 3,
  branching 2, swarm seed 7), the witness rule was exact on 8 of 10 steps (mean absolute error 0.2). Walks ran high by
  0.9 on average, and routes low by 0.6.
- The score tests: on four worlds with no chance matches and every copy shown, the witness rule is exact. This is a
  check of its construction.

The prediction "holds in all 12" was written with both in view; this grid shares none of their worlds, seeds or N.
The guard's test (`4cd0d869`) computes the truth alone, on world seeds 100 to 103, and compares no counter.

## Not in this

Model turns: the spec runs them only if (a) or (b) gains with stand-ins; that decision follows the (b) result and has
its own pre-registration. No change to the kernels, to Engram, or to main.

## Review

Draft 1 (`ed26879c`): a fresh reviewer, APPROVE WITH CHANGES. It found (a)'s argument correct, checked by a stress
test that loop erasure's steps are always a subset of the walk's, and found the truth's population the same as the
count module's. Its findings, each applied in draft 2:
1. Required: multiplicity was undecided. Now there are two tested claims, the conjunction and the corrected failure,
   and the rest is descriptive.
2. Required: incomplete cells weren't wired into the headline. Now they are left out of it and shown with their n.
3. Suggested: name the percentiles, the resampling and the c = 0 treatment. All three are named now.
4. Suggested: the truth's set-based copied-step test is unsound if a copied step repeats on a counted route.
   It can't happen on this grid (the reviewer's proof). It is now a refusal in code (`4cd0d869`), not only a
   sentence.
5. Suggested: the first look's chronology was ambiguous. It came after the rule was fixed, and its numbers are now
   disclosed.

Draft 2 (`b368d120`): the same reviewer, APPROVE, with both required findings resolved and nothing left to choose
after seeing data. It checked the intersection-union reading and the indexes 7 and 9992. It left two non-blocking
notes, applied at registration as it resolved them:
- an incomplete cell is resampled at its own size n (the standard bootstrap);
- "1 - 0.05/32" is the interval's coverage. One side is read, so each failure test's error is 0.05/64.

## Amendment 1 (2026-12-02): (c) is decided by construction, not run

**What changed.** (c) is no longer pre-registered for a later run, and no glue module is built over this swarm.

**Why.** The glue design (`2026-12-02-swarm-glue-design.md`, draft 1 at `16fa0c28`, after a fresh reviewer approved
draft 0 with changes) rests on two things, which aren't the same kind of evidence:
- **No constraint links two agents: an argument from the mechanism, my judgement.** It was read against
  `swarm/agents.py` by two fresh readers and not refuted. It was not checked by building and running a glue module.
  In the stand-in swarm, every constraint on an agent's copy story is decided by
  data alone: its own walk, the order of what it was shown, and those walks. A `whole` copier replays the first
  shown walk that arrived; a `partial` copier copies one segment, once, from one shown arrived walk; a source is an
  earlier walk. So each constraint narrows one agent's stalk, and no edge between two agents can fail. A set-valued
  sheaf of explanations therefore has a section count equal to the product of its stalk sizes.
- **Both counters enumerate: measured.** `count_sections` counts sections one at a time, with no factoring over
  disconnected parts. With no edges and two elements per stalk, it returned 2^18 in 0.17 s and refused from 2^19 at
  its 1,000,000-step budget. `plain_count` is an `itertools.product` enumeration. Test 6 shows the two tie on 500
  instances of identity data.

So at equal answers both cost at least the number of sections, and the product is arithmetic. (c) as worded ("past
some number of agents it is cheaper") could at best tie `plain_count`, and would lose to the product. It is written
down as a tie by construction, as (a) was. The sheaf's door in a swarm is a world where agents report their walks in
their own terms, so that reports can disagree around a loop. That is a later spec.

**Seen before this.** No run of (c) was made. The checks above are:
- the sheaf core's cost on synthetic sheaves;
- counts from walks and exposure only, with labels never read, on world seeds 200 to 204 and swarm seeds 1200 to
  1204, outside (b)'s.

**Review.** A fresh reader read this amendment, uncommitted, with the glue design's argument at `16fa0c28`. Verdict:
APPROVE WITH CHANGES.
- It traced the three ways two agents could be coupled: what each is shown, the arrived split, and the finder
  chain. None is an edge.
- It reran `count_sections`: 2^18 in 0.177 s; 2^19 refused.
- It found the diff adds only the pointer and this section.
- Required, and taken: "found" stated the argument as settled fact, so the hedge now travels with it.
