# The swarm, the sheaf and the n-category kernel, as modules with ports

Draft 2, Serenity, 2026-12-01. Draft 1 was read by a fresh reviewer the same day: "approve with named changes", four
must-fix and five advisory findings, all taken here (listed at the end). Andy can veto any of it.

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
- **Test 4, stage A:** planted worlds behind `options(state)`, `step(state, approach)`, `recovered(state)` and a
  per-world `budget`, with policies built blind to them (`engram/experiments/northstar/test4_*.py`).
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
4. Dimension 2's own job (section 12: "A sameness between two routes stops double counting"; section 17: telling
   agreement from echo). Ten agents that each found their own route are ten witnesses; ten that replayed one route are
   one. From walks alone a copy and an independent coincidence look the same, which is test 7's finding again. The
   information has to be kept: **the swarm records which earlier walks each agent was shown before it walked.** That
   record is the "declared" information row 6 asked for.
5. Copying is partial in practice: an agent replays one segment it was shown and walks the rest itself. Whether a
   route is an independent witness then depends on its segments, and a sameness between segments has to carry into
   the routes that contain them. In the kernel that is composition (whiskering a 2-cell along a path). The plain
   alternative is a provenance graph over segments with union-find. Which one is right is the test.
6. Each agent's account of what it walked is a local section, and accounts meet where they overlap. Copied or
   independent is identity data, where the set-valued sheaf ties enumeration in its answers. Enumeration's cost grows
   with the candidate sets, so at swarm sizes the sheaf's open test is cost at equal answers.

Predictions, each able to fail:
- **(a) Routing.** Later agents routed over cells reach a checked arrival in fewer steps than agents routed by
  shortest paths over the same arrived walks, under the same budget. Expected: a tie, written down, plain graph kept.
- **(b) Independence.** With planted whole-route copiers, partial (segment) copiers and independent walkers that
  coincide by chance, counts from the kept record come closer to the planted number of independent witnesses than
  counts from walks alone (walks, distinct sequences). Then, against each other on the same record: the kernel's
  composed samenesses against the plain segment provenance graph. A tie keeps the plain graph.
- **(c) Cost.** Where `plain_count` finishes, the set-valued sheaf's answers equal it; past some number of agents it
  is cheaper. Or it isn't, and that is written down.

The rule that decides "same witness" is fixed in the pre-registration before any world is planted. It reads only the
record and the walks, never the planting labels, and the pre-registration says why detection and planting are not
the same rule (the trap test 4 stage A named: "properties of the definitions, not evidence").

## The modules

Each module has named ports, imports nothing from another module, and passes records across its ports as JSON lines.
One pipeline file names the modules and wires port to port; one runner executes it.

| Module | In | Out | First implementation |
| --- | --- | --- | --- |
| world | seed, form | `options`, `step`, `recovered`, `budget` | test 4's planted worlds, wrapped |
| swarm | world, N agents, a frame per agent, copy plan | walks (stations, cost per step, arrival or none) and the record of walks each agent was shown | stand-in policies, no model |
| count | walks, record | independent witnesses per arrival | walk count; distinct sequences; plain segment provenance graph; later the kernel |
| cells | walks, record | canonical ids of routes and composed samenesses; costs kept beside them, keyed by `Cell.key()` | `ncat.py` over `ncat_kernel.c`, unchanged |
| glue | candidate sets, matches | section count, copied or independent | `sheaf_core.py` (set-valued) once it reaches main; `plain_count` is the oracle |
| route | arrived walks, start | a route, or "unsure" | shortest paths by cost; A* over cells behind the same port |
| score | later agents with and without a route | steps to arrival, cost, unsure rate | a fixed share of turns runs off-road as holdout |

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
- One tiny pipeline (3 agents, 1 world) end to end in CI, under one second.
- Hostile input, both ends of every range: N of 0, negative, a bool, a float, a string, huge; a cost of NaN, plus or
  minus infinity, negative, huge; a budget of 0; an empty walk, a cycle, no arrival; a station name that is empty,
  huge or a lone surrogate.

## Memory and optimization

macOS enforces no address-space limit, so the Mac runs N of 100 or less, inside a watchdog in `swarm/` that polls the
run's resident memory and kills it above 2 GB; the watchdog has its own test. N of 1,000 and 10,000 run on the Pi
only. Optimize only the module the profile names, and keep its conformance green.

## The measure

Pre-registered in its own commit before any run: the same-witness rule, (a)'s and (b)'s primaries and margins, the
holdout share, the copier rates and kinds, seeds and worlds; (c)'s instance sizes and cost unit. Stand-in agents
first. Model turns, through v2's room or the Stampede launcher, only if (a) or (b) gains with stand-ins.

## Phases

1. `swarm/`: ports, the runner, the watchdog, and the world, swarm and count modules with the plain counters only
   (no kernel yet); conformance and the tiny CI case.
2. The cells module over the kernel and the glue module over `sheaf_core.py` (landed through a train with Tardis),
   each against the plain one; route and score; benchmarks.
3. The pre-registration, then (a), (b) and (c) with stand-ins.
4. Model turns, if (a) or (b) gains.

## Not in this

No change to Engram's live recall, the station, the law or the kernels' C. No new language. No run before its
pre-registration.

## The review of draft 1, and what changed

1. The kernel has no cost field: costs are kept beside cells, keyed by `Cell.key()`; the kernel gives equality only.
2. The sheaf kernel has no copied-or-independent output: that rule is new design work, named as such.
3. The enumeration oracle wasn't fetched on the reviewer's machine: it is on `tardis/test6-identity-property`
   (checked on GitHub, 2026-12-01), unmerged, and phase 2 lands it with Tardis.
4. The world's ports are named as the code has them (`recovered`, not `check`; `budget` per world).
5. Memory: a tested watchdog on the Mac, and large runs on the Pi only.
6. (b) could be decided by construction: the same-witness rule is fixed before planting and reads only the record;
   and from walks alone copy and coincidence look alike, so the swarm now keeps the record of what each agent saw.
7. Phase 1 is smaller: plain counters first; the kernel enters in phase 2 against them.
8. Hostile input covers both ends and wrong types.
9. Prior art is reused: the C++ port's comparison harness and the sheaf known-answer fixtures.
