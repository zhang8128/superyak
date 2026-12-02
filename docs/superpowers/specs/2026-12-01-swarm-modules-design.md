# The swarm, the sheaf and the n-category kernel, as modules with ports

Draft 4, Serenity, 2026-12-01. Approved by a fresh reviewer on draft 3, with two follow-ups and a loose end, all
taken here. Drafts 1 to 3 and what each review changed are in the last section. Andy can veto any of it.

Andy, 2026-12-01, at Serenity's terminal: "work on getting the swarm systems tested with the sheaf and n category
systems tested and optimized. cleaner more modular".

## The claim, in his framing

His time-loop sections 4 and 5 (2026-11-14). A session's path to the pieces it needed lies on the n-category graph;
paths that are used and joined become roads you can A* around; across many agents, gluing their maps makes a rail
network, "kinda like how if you ask one person to draw a world map it will be kinda shitty, but 100k gets you a pretty
good world map". The swarm is the many agents. Section 12 adds the clock: the network learns only as fast as arrivals
are checked.

## What the record already settles (not re-run here)

- **Test 6, n-category half (row 6 of `docs/north-star.md`):** a store rebuilt from a recall log holds no 2-cells, so
  it is the log re-encoded. The row reopens it "for a construction whose 2-cells carry information the log lacks,
  such as declared route equivalences or a cost, measured against the log".
- **Test 6, sheaf half:** on identity data a set-valued sheaf's sections equalled exact enumeration on 500 of 500
  instances; on graded data its residual is plain least squares. "A gain could only be in generality or cost." The
  code is on branch `tardis/test6-identity-property` (3233e6da, 4cb3c246), not on main: `sheaf_core.SetSheaf` with
  `count_sections`, and the oracle `plain_count`, an `itertools.product` enumeration. Main's `sheaf_kernel.c` is
  vector-valued.
- **Test 7 (row 7):** independence can't be rebuilt from reported values (0.9% recovered); a kept provenance record
  recovers it. So provenance has to be kept, not inferred.
- **Test 4, stage A:** worlds behind `options(state)`, `step(state, approach)`, `recovered(state)` and a per-world
  `budget` (`engram/experiments/northstar/test4_*.py`). They are chains: counted on 2026-12-01, 600 of the 800 have
  exactly one simple route to arrival and the 200 cycle worlds have four; every step costs the same.
- **The n-category kernel** (`engram/ncat_kernel.c` behind `engram/ncat.py`) gives each composite cell one canonical
  identity, so equal composites compare equal. Its cells carry no cost, and its spec says cost would need a new
  quotient structure. It has no caller outside its own store and tests.

## The mechanism, in steps

1. A log of walks gives counts of which station followed which. That is all test 6's store held.
2. A swarm's records add two things: whether a walk reached a **checked** arrival, and what each step **cost**. Both
   enter through the world's check and the agent's meter, not through any category. A cell computed from the walks
   is a function of them: structure, not information.
3. So routing's baseline is the best plain method over the same records: shortest paths by cost over the steps of
   walks that arrived. If cells tie it, the plain graph is kept (the essay: "If a simpler provenance graph ... work
   just as well, we should prefer them").
4. Section 12: "A sameness between two routes stops double counting"; section 17 asks whether the math can tell
   agreement from echo. From walks alone a copy and an independent coincidence look the same (test 7 again), so the
   swarm keeps a record: **which earlier walks each agent was shown before it walked.** The record shows exposure,
   not copying: an agent shown a route may follow it, follow part of it, or ignore it and still take some of the
   same steps by chance.
5. The unit of evidence is a step (one station to the next) on the loop-erased route of a walk that arrived,
   because roads are built of steps. **The rule, fixed here:** a walk's step counts as its own unless the record
   shows the walk was shown an earlier walk that took the same step. Each step's independent witnesses are the
   connected components of a union-find that joins each walk that took the step to every shown walk that took it
   too, reported with the number of walks that took the step. The rule reads only the record and the walks. It errs
   in two ways: it counts an exposed agent's chance coincidence as a copy, and it can't see copying the record
   doesn't show. A third limit is ambiguity, not error: a count of 1 is a step one walk found or a step many walks
   copied, which is why the walk count travels with it. (Measured since: `forced`, a floor every explanation meets,
   is closer to the truth than this rule in all 12 copying cells of a registered grid, and in its 4 no-copying cells
   by construction; it is now the module's answer, and this rule stays as the `witnesses` counter. See "The
   reviews", amendment of 2026-12-02.)
6. Where the kernel fits, narrowly. Whiskering a 2-cell along a path relates two whole routes only when the pieces
   around it are identical on both sides. A round trip is such a case: `f; (s to d to s); g` and `f; g` are one
   route, by the 2-cell from the round trip to the identity at `s`, whiskered by `f` and `g`. Loop erasure gives the
   same answer by definition, so this is a conformance check between two implementations, not a prediction. The
   general detour, two routes between the same two stations with different middles ("one much shorter", the
   city-rail vision), is whiskered the same way once a 2-cell between the middles exists. Such a 2-cell is either
   worked out from walks, which is prediction (a)'s case where shortest paths are the plain method, or declared,
   which is step 7. Partial copying, where the pieces around a copied segment differ, is step 5's rule and needs no
   kernel. So in this spec the kernel has no measured role of its own; its open door is step 7.
7. **Unhandled, and named:** row 6's other door, declared equivalences between *different* routes with the same ends
   (a check or a person says two segments are interchangeable). Deciding when two whole routes are joined by a chain
   of such 2-cells is a rewriting problem the kernel doesn't compute. It waits for a later spec, and only if a world
   or a person supplies declarations.
8. Each agent's account of what it walked is a local section, and accounts meet where they overlap. Copied or
   independent is identity data, where the set-valued sheaf ties enumeration in its answers. Enumeration's cost grows
   with the candidate sets, so at swarm sizes the sheaf's open test is cost at equal answers.

Predictions, each able to fail:
- **(a) Routing.** Later agents routed over cells reach a checked arrival in fewer steps than agents routed by
  shortest paths over the same arrived walks, under the same budget. Expected: a tie, written down, plain graph kept.
- **(b) Independence.** With planted whole-route copiers, partial copiers, exposed agents that ignore what they were
  shown, and unexposed walkers, step 5's rule counts independent witnesses per step closer to the planted truth than
  counting walks or distinct loop-erased sequences. Reported as a curve over the world's branching and the copy
  rates, since how much the record is worth depends on both.
- **(c) Cost.** Where `plain_count` finishes, the set-valued sheaf's answers equal it; past some number of agents it
  is cheaper. Or it isn't, and that is written down.

The planted truth for (b) is the world's own label of which steps each agent took by copying. Detection never reads
it. Because exposure and copying are planted separately (exposed agents may ignore, and anyone may coincide), the
rule in step 5 can be wrong, and how often is the measurement.

## The modules

Each module has named ports, imports nothing from another module, and passes records across its ports as JSON lines.
One pipeline file names the modules and wires port to port; one runner executes it.

| Module | In | Out | First implementation |
| --- | --- | --- | --- |
| world | seed, form, branching, depth | `options`, `step` (with a cost), `recovered`, `budget` | a new planted graph world: many routes, varied costs, several arrivals; test 4's worlds wrapped as a control (cost 1) |
| swarm | world, N agents, a frame per agent, exposure and copy plan | walks (stations, cost per step, arrival or none), the exposure record, and, apart, the planted copy labels | stand-in agents, no model |
| count | walks, exposure record | independent finders per step (`forced`), with its walk count | walk count; distinct loop-erased sequences; step 5's union-find (`witnesses`) |
| cells | walks | canonical ids of routes; round trips removed by whiskered 2-cells; costs kept beside them, keyed by `Cell.key()` | `ncat.py` over `ncat_kernel.c`, unchanged |
| glue | candidate sets, matches | section count, copied or independent | `sheaf_core.py` (set-valued) once it reaches main; `plain_count` is the oracle |
| route | arrived walks, start | a route, or "unsure" | shortest paths by cost; A* over cells behind the same port |
| score | later agents with and without a route; planted labels | steps to arrival, cost, unsure rate; count errors against the labels | a fixed share of turns runs off-road as holdout |

Only the score module reads the planted labels.

Rules:
1. A module reads only its in-ports and writes only its out-ports.
2. Every implementation of a port passes the same conformance suite (section 19: a conformance test is a 2-cell
   between two implementations). Templates to reuse: `tardis/ncat-cpp`'s comparison against the C kernel, and the
   known-answer fixtures in `docs/standard/sheaf-known-answers/` (on `tardis/test6-identity-property`).
3. Every module has a benchmark: time and peak memory as N grows.
4. A module refuses input outside its range with a message, never a crash.

The glue module's "copied or independent" is new design work, not a wrap of either kernel: its rule is written in the
pre-registration, with `plain_count` as its oracle.

## Where it lives

A new top-level `swarm/`, Python glue (Andy, 2026-11-21: Rust preferred for new components, C "if practical", Python
for glue). The kernels stay where they are, called through their bindings. Engram imports the sheaf by six lines in
five files, and this spec changes none of them.

## Tests

- Per module: conformance against its oracle, property tests, and a mutant for each added guard.
- Test 4's worlds as a control: one route to arrival, so every counting method must give the same route and every
  route method the same answer.
- The cells module's round-trip removal equals loop erasure on every walk of every world (step 6).
- One tiny pipeline (3 agents, 1 world) end to end in CI, under one second.
- Hostile input, both ends of every range: N of 0, negative, a bool, a float, a string, huge; a cost of NaN, plus or
  minus infinity, negative, huge; a budget of 0; an empty walk, a cycle, no arrival; a station name that is empty,
  huge or a lone surrogate.

## Memory and optimization

macOS enforces no address-space limit, so the Mac runs N of 100 or less, inside a watchdog in `swarm/` that polls the
run's resident memory and kills it above 2 GB; the watchdog has its own test. N of 1,000 and 10,000 run on the Pi
only. Optimize only the module the profile names, and keep its conformance green.

## The measure

Pre-registered in its own commit before any run: (a)'s and (b)'s primaries and margins, the holdout share, the
branching and depth grid, the exposure and copy rates and kinds, seeds and worlds; (c)'s instance sizes and cost
unit. Step 5's rule is fixed by this spec and does not change after planting. Stand-in agents first. Model turns,
through v2's room or the Stampede launcher, only if (a) or (b) gains with stand-ins.

## Phases

1. `swarm/`: ports, the runner, the watchdog, the planted graph world with test 4's as control, the swarm, and the
   count module with its three plain counters (no kernel yet); conformance and the tiny CI case.
2. The cells module over the kernel (round trips, as a conformance check) and the glue module over
   `sheaf_core.py` (landed through a train with Tardis), each against the plain one; route and score; benchmarks.
3. The pre-registration, then (a), (b) and (c) with stand-ins.
4. Model turns, if (a) or (b) gains.

## Not in this

No change to Engram's live recall, the station, the law or the kernels' C. No new language. No run before its
pre-registration. No declared equivalences between different routes (step 7).

## The reviews, and what changed

Draft 1, nine findings:
1. The kernel has no cost field: costs are kept beside cells, keyed by `Cell.key()`; the kernel gives equality only.
2. The sheaf kernel has no copied-or-independent output: that rule is new design work, named as such.
3. The enumeration oracle wasn't fetched on the reviewer's machine: it is on `tardis/test6-identity-property`,
   unmerged, and phase 2 lands it with Tardis.
4. The world's ports are named as the code has them (`recovered`, not `check`; `budget` per world).
5. Memory: a tested watchdog on the Mac, and large runs on the Pi only.
6. (b) could be decided by construction: the rule reads only the record and walks, and exposure is planted apart
   from copying, so the rule can be wrong.
7. Phase 1 is smaller: plain counters first; the kernel enters in phase 2 against them.
8. Hostile input covers both ends and wrong types.
9. Prior art is reused: the C++ port's comparison harness and the sheaf known-answer fixtures.

Draft 2, one finding: whiskering can't relate routes whose surrounding pieces differ, so the kernel's "composed
samenesses" had no computable count for partial copiers. Draft 3 narrows the kernel to detours (step 6), names the
counting rule (step 5) and names what stays unhandled (step 7).

Draft 3, approved, with follow-ups: (1) a component count can't tell one finder from many copiers, so the walk
count travels with it, and the ambiguity is named (step 5); (2) and (3) the round trip ties loop erasure by
definition, so it is a conformance check, not half of (b), and the general detour is placed in (a) or step 7
(step 6); (4) "route support" had no consumer and is dropped.

Found by the author while starting phase 1: test 4's worlds are chains (600 of 800 have one route to arrival), so
they can't test routing or independence. The world module's first implementation is a new planted graph world on the
same contract, and test 4's worlds become the control where every method must agree.

Found by the author while building the cells module (phase 2): the kernel refuses a 2-generator with an identity
boundary, so step 6's "2-cell from the round trip to the identity at `s`" can't be declared. The cells module builds
it anchored: e; C => e on the step into the cycle's station, or C; g => g on the step out when the cycle is at the
start, whiskered by the rest of the walk. The claim is unchanged: the kernel certifies the loop-erased route on every
arrived walk tested (four planted graph worlds at 60% round trips, 40 of test 4's). A walk that ends where it began
would need the refused 2-cell; it comes back uncertified, with the reason. Measured (Mac, in process, 478 arrived
walks of 1,000 agents): the same answers at 83 times loop erasure's CPU, 17.4 ms against 0.21 ms. So the kernel keeps
no place as a route method; it stays a conformance check, and step 7 stays its open door.

Found by the author while building the route module (phase 2): the table's "A* over cells" was built and measured, then
removed. The cells side searches the certified, loop-erased routes' steps with the plain method's own search, so the
graph is the only difference prediction (a) tests. An estimate of fewest steps to an arrival times the least step cost
(consistent, so the same answers) popped 38% fewer stations on the bench world at N=1,000, but cost 3.2 to 3.5 times
Dijkstra's search per call, since it is a backward search of the whole graph; it gained (0.72x CPU) only when one
estimate served many starts, and the search was under 3% of a call either way. No gain where the stage runs it.

Found by the author with (a)'s instrument built, before any pre-registration (counting the ceiling, no outcome
measured): in the planted graph worlds, prediction (a) is a tie by construction. Every step of 25 worlds (depth 8,
width 10, 60% round trips) goes forward one layer, or into a round trip and straight back to the same station; no
round trip exits anywhere else. So loop erasure removes only dead ends, which no simple path to an arrival can use,
and the plain route and the cells route were the same in 100 of 100 worlds (four shapes, 100 agents each). Before
(a) is pre-registered, the world module needs a form whose cycles join different routes (steps back a layer, or
across one), or (a) is written down as untestable in these worlds.

Then, with a world form whose cycles join routes (`back_steps`: a share of stations in layers 1 to depth - 1 get one
step back a layer), the ceiling recounted over 200 worlds (100 agents each; a count, no outcome measured): the plain
and cells routes differ in 3 of 100 worlds at depth 5 and width 5 (back steps 0.3 and 0.6), and in none at depth 8
and width 10; each time the cells route is dearer, never cheaper. That direction is by construction: the cells graph
is a subset of the walks' full graph, and both are searched by cost, so the cells route is never cheaper. As worded,
(a) can gain only where a dearer cells route happens to take fewer steps. The pre-registration should either word (a)
so the cells side brings something the plain side lacks (step 7's declared equivalences are that door) or write (a)
down as decided by construction. On these worlds the kernel certified all 11,777 arrived walks' routes: the anchored
construction holds on cycles that join routes, not only on dead-end round trips.

Amendment of 2026-12-02: the count module's answer, from a measurement. A fresh reviewer read draft 1 (`e914ae93`)
and approved it with changes, both taken: the 0 of 39,526 count now has a committed record (`step-signs.jsonl`,
per run, from the Pi's per-step errors), and the short pointers say the 4 no-copying cells hold by construction. The
reviewer reproduced the report byte for byte from `rows.jsonl`, confirmed the bounds from `count.py`, and confirmed
the analysis fix changed only the Claim 1 line and encoded the registered sentence.
- **What changes.** For a step's independent finders, the count module's answer is `forced`, not step 5's rule.
  Step 5's union-find stays as the `witnesses` counter: a plain baseline the score module still scores. No code
  changes: count already emits all four counters (walks, routes, witnesses, forced), and nothing downstream picks
  one; this names which one answers the module's question, in step 5 and the modules table.
- **What `forced` is** (count module, `c9dfbbf7`; glue design `2026-12-02-swarm-glue-design.md`). Per component of
  the union-find that holds an arrived walk, it counts the arrived walks shown no walk taking the step, or 1 if there
  are none, and sums. Such a walk can't have copied the step, so every explanation in which walks copy only steps
  they were shown has at least `forced` finders. It is never below `witnesses` and never above `walks`.
- **Why, measured.** Prediction (b), registered with this spec's rule, was falsified: the rule undercounted in all
  16 cells and held against both baselines in 7 of 12 copying cells (`d9ff72cd`). `forced` was registered on fresh
  seeds (`763c9457`) and run on the Pi (`d25970ae`, `docs/superpowers/results/2026-12-02-swarm-forced/`):
  - it beats this rule in all 12 copying cells at 95% (the registered Claim 1), and in the 4 no-copying cells by
    construction;
  - it beats distinct routes too in 11 of the 12 copying cells;
  - distinct routes beats it after correction only at branching 5 with no copying, and at 95% only at branching 5,
    copy rate 0.25.
- **What stays open.** `forced` still undercounts in every cell; it closes 18% to 53% of the rule's undercount. It was
  never above the truth on any of 39,526 steps (`step-signs.jsonl` in the results). Its error is chance matches after
  exposure: a walk shown a taker of the step that found it on its own. A counter that discounts chance is another design
  with its own registration. Where branching is wide and copying absent, distinct routes is closer; that is reported,
  not built into the answer.
