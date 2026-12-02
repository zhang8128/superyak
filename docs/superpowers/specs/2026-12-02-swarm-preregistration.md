# Pre-registration: the swarm modules' predictions (a), (b) and (c)

Draft 1, 2026-12-02 (UTC), by Serenity, on `serenity/swarm-phase-2` at `fcdc5d94`. Its spec is
`2026-12-01-swarm-modules-design.md` ("The measure": pre-registered in its own commit before any run). A fresh
reviewer approves it in Andy's place (station law, section 3), and the approved text is committed alone before any
run of (b). After that commit nothing here changes, except by an amendment committed before the run it governs that
says what changed and why. No outcome of (b) has been seen: the only counts made so far are listed under "Seen before
this" and touch no counter's error.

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
on its own; the number of such finders. Detection never reads the labels.

**Grid.** 16 cells, 20 runs each, 320 runs:
- World: `graph`, depth 6, width 10, arrivals 2, round_trips 0.2, back_steps 0; branching 1, 2, 3 or 5.
- Swarm: 1,000 agents, shown 3, segment 2; copy rate c of 0, 0.25, 0.5 or 0.75, as kinds own (1 - c)/2,
  ignores (1 - c)/2, whole c/2, partial c/2.
- Seeds: for run s = 0 to 19 of a cell, world seed s and swarm seed 1000 + s.
- Where: the Pi, each run under the watchdog at 2 GB and 600 s.

**Per run.** The count stage's steps and the score stage's errors; for each counter, its mean absolute error over the
run's scored steps (`summary[counter]["mean_abs"]`).

**Primary.** In each cell and for each plain counter X (walks, routes): D_X = MAE(X) - MAE(witnesses), one value per
run; its mean over the cell's 20 runs and a 95% percentile bootstrap interval (10,000 resamples of the runs, seed 0).
- (b) **holds** in a cell when both intervals lie above 0;
- (b) **fails** in a cell when either interval lies below 0 (a plain counter is closer);
- otherwise the cell is **undecided**.

**Headline.** The number of the 12 copying cells (c > 0) where (b) holds, with the full 16-cell table of both
differences and intervals. Predicted: (b) holds in all 12. The c = 0 row is reported as the rule's cost when nobody
copies; predicted there: (b) fails against walks, which is then exact, while the rule counts an exposed agent's chance
match as a copy (my judgement from the mechanism, not a count).

**Secondary, reported and not decided on.** Each counter's bias and exact share per cell; the sign of the witness
rule's bias, against its two named errors (a chance match after exposure counts low; copying the record doesn't show
counts high).

**Exclusions.** A run with no scored steps is reported and left out of its cell (none expected: see below). A run
the watchdog kills is reported and its cell marked incomplete; no run is repeated with other settings.

**Analysis code.** Written after this commit, tested on synthetic rows with known answers, and committed before the
run; it reads its settings from a JSON block it shares with this file's grid, and its output is posted whole.

## (c) Cost: pre-registered later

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

Earlier, on one 12-agent pipeline run (`cf01e5de`, posted dee2ad44): the three counters' errors, a first look the
grid above doesn't reuse (other world, other seeds, other N).

## Not in this

Model turns: the spec runs them only if (a) or (b) gains with stand-ins; that decision follows the (b) result and has
its own pre-registration. No change to the kernels, to Engram, or to main.
