# The kept pairs assembled from the layout: their shared stations and fits, at once

Serenity, 2026-12-07. Approved: draft 2, after a fresh reviewer's required change (station law, section 3).
Branch serenity/maps-assemble, off serenity/maps-layout at ce623ab0 (in review), which holds the layout and arm N.

## Why

The layout spec (`docs/superpowers/specs/2026-12-06-maps-layout.md`) decided that `scale.graph` weighs by arm N:
the same Graph in 0.6701 of V's time at 100,000 agents on the Pi, by the medians of three runs
(`docs/superpowers/results/2026-12-06-maps-layout`). With N in place, the next cost is what comes after the weighing.

**What the rows I have say (exploratory, one run each on the Mac, seed 9834, not a measurement; the scripts and rows
are in `docs/superpowers/results/2026-12-07-maps-assemble/exploratory/`):**

- `scale.graph`'s build with N, timed step by step (`steps_n.py`, a copy of the next cost's step-timed build with N's
  calls in place of V's; at each size it built `scale.graph`'s Graph, and its steps covered 0.994 to 0.995 of its
  time). Shares of the build:

  | step | 12,150 agents | 36,450 agents |
  |---|---|---|
  | fitting each kept pair by the closed form | 0.390 | 0.382 |
  | the draw | 0.230 | 0.232 |
  | N's gather and weighing | 0.206 | 0.199 |
  | each kept pair's shared stations, found again | 0.096 | 0.104 |

  The two assembly steps are 0.486 of the build at 12,150 and 0.487 at 36,450 (from the rows' unrounded shares). Both
  read the maps one pair at a time through Python's
  dicts and sets, though the layout already holds every agent's stations, sorted and numbered, with their positions.
- Both steps from the layout at once (`assemble_ceiling.py`): no margins, so a ceiling. Best of three:

  | agents | today's assembly | from the layout | ratio | shared stations exact | worst relative gap in (u, v) |
  |---|---|---|---|---|---|
  | 450 | 0.0339 s | 0.0103 s | 0.30 | yes | 1.1e-15 |
  | 12,150 | 1.7772 s | 0.5016 s | 0.28 | yes | 1.8e-15 |
  | 36,450 | 5.7264 s | 1.5757 s | 0.28 | yes | 1.9e-15 |

  At 12,150, 0.387 s of the 0.50 s is the search, the arithmetic and the (u, v) list, and 0.107 s is making the
  shared stations' tuples. A first
  version that did every pair at once, with no chunks, was killed by the watchdog at 3,000 MB at 36,450 agents; it
  isn't kept. Chunked as below, the script peaked at 1,718 MB there, holding the Graph and both assemblies' outputs.
- If the Pi behaves as the Mac, the build would take about 0.65 of today's (1 - 0.486 x 0.72; an estimate, not a
  prediction).

Fitting the pairs at once is not new here: arm B of the pair fit spec (`2026-12-03-maps-pair-fit.md`) fits them by
`_chunk_at_once` in numpy, and tied at 0.8505 of C's time against its 0.85 bar, because it gathers each pair's
positions from the dicts one pair at a time. This spec keeps B's arithmetic, margins and fallback, and replaces only
the gather, with the layout's arrays.

## Decisions

1. **The arm.** `graph_capped`'s `fitting` gains **"layout"** (D). It lists the placed kept pairs in today's order
   (`sorted(kept)`, placed ones only), as B does, and fits them in chunks of `CHUNK` = 65,536 pairs, in that order,
   from the layout, built once per call: N's or R's when the weighing built one, otherwise built for the fit. For a
   chunk:
   - Each side's row entries are listed pair by pair: a's row for the near side, b's for the far. Each entry is keyed
     item x S + code, where item is the pair's place in the chunk and S the number of stations. Items increase and
     each row's codes increase (the layout's rule), so each side's keys increase; D refuses by name, never searches,
     if b's keys don't.
   - One `np.searchsorted` of a's keys in b's finds the shared entries. They come out in each pair's order of codes,
     which is the stations' sorted order, the order `_shared` lists them in.
   - The positions at those entries go through B's arithmetic: `_chunk_at_once`'s means, spreads and sums by
     `np.add.reduceat`, its margins (the pair fit spec's decision 4), and its answer None for a chunk it won't decide.
     That chunk is then fitted again by the closed form one pair at a time, in order, as B's is, so a refusal is the
     closed form's, for the first pair in its order. To share that code rather than copy it, `_chunk_at_once` is split
     into its gather and an arithmetic step taking the near and far positions and the pairs' sizes; B and D both call
     the second.
   - Each pair's shared stations come back as the same name objects, from a one-dimensional object array filled by
     `np.fromiter`. On numpy 2.4.3, `np.asarray` turns 1 into 1.0 beside 2.5, a tuple name into a row and False into
     0.0, and the object array gave back each name itself (`is`) in all four cases (`exploratory/names_timing.py`,
     `names_12150.json`). On the 234,823 kept pairs at 12,150 agents, making the tuples from the object array took
     0.1079 s against 0.1110 s from `np.asarray` (best of three, one run): no cost measured. (Draft 1 cited 0.151 s
     against 0.132 s from an unsaved check on synthetic codes; it isn't kept, and this replaces it.)
   `pairs` and `shared` come out as today's, in today's order. The draw, the weighing, the top k and the placement
   stay as `scale.graph` runs them.
2. **The same Graph as B, or nothing.** D's arithmetic is B's, on the same positions (each `complex()` of the map's
   value, in the same order, chunked at the same pairs), so its Graph must be B's bit for bit. At 100,000 agents and
   seed 9823 on the Pi that is `graph_sha256` 1a1db81556ed27b7fcaf6ce497c34be009f4b8720783253592e1e93fd4e477c1, B's
   Graph in all three runs of the pair fit confirm. Those were built with V's weighing; N's kept pairs are V's bit for
   bit (the layout spec's decision 3), so the Graph is the same with N. B met the pair fit spec's decision 6 against
   the least squares' Graph, which D inherits by being B's. C's Graph is
   3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622. A D whose Graph isn't B's decides nothing.
3. **Tests first, and conformance.** Before D's code, on generated maps that include pairs sharing exactly 2 and many
   stations, equal positions (a chunk handed to the closed form), maps moved 1e6 and 1e9 from the origin, a pair the
   closed form refuses, and station names that are ints, strings, tuples, and ints mixed with floats and bools:
   - D's fitted (u, v) and its count of chunks handed back are `_fitted_at_once`'s, bit for bit, at chunk sizes 1, 2,
     3 and `CHUNK`; its shared stations are `_shared`'s, each name the same object.
   - `graph_capped` with fitting "layout" builds the Graph that fitting "at_once" builds (`==`), with weighings V and N.
   - The search past the end of b's keys: a pair whose near agent's last shared code is larger than every code the
     far agent holds, in a chunk of more than one pair, where `np.searchsorted` returns the length of b's keys. It
     finds no shared station there that isn't one (the reviewer's nit 4).
   - A refusal is the closed form's, by name, for the first pair in order, as B's is. Fitting "layout" with a
     similarity other than `st.pair_similarity_closed` is refused as "at_once" is.
   - The split of `_chunk_at_once` (decision 1) changes none of B's answers: the pair fit's tests pass unchanged.
   - Every guard is mutated, each mutant in its own session, with backups.
4. **Where it lives.** `swarm/maps/layout.py` gains the gather and the keyed search (`fitted`, giving the fitted list,
   the shared stations and the count handed back); `partners.FITTINGS` gains "layout". The default stays "each", so
   every registered run reproduces. `scale.graph` passes "layout" only if decision 6 keeps it.
5. **What is measured:** `scale.graph`'s build with weighing N and fitting "each" (C, today's) and "layout" (D), at
   100,000 agents on the Pi, the next cost's world and anchor, seed 9823. Three runs, each one process, building each
   arm's Graph twice and keeping the faster; the order turns with the run (C D, D C, C D). Controls in every run:
   inside the heavy-work lock, not killed, exit 0, every C build's Graph C's hash and every D build's Graph B's
   (decision 2). Each run runs from its own `git archive` of the commit, with a clean tree, as the layout's runs did.
6. **What decides, by the medians of the three runs:** D keeps its place if D's build takes at most 0.85 of C's, the
   bar B was held to against C: a new structure whose last bits differ from C's. A median within 3 points of the bar
   is said to be close; it decides all the same. If D keeps its place, `scale.graph` passes fitting "layout";
   otherwise C stays, written down.
7. **Bounded memory, announced.** Each process under the memory watchdog with one thread for the maths libraries:
   6,144 MB and 3,600 s on the Pi (N's build peaked at 2,117.4 MB at 100,000), through the heavy-work lock, the Pi's
   load logged once a minute, announced in all hands before it starts. What D adds is one chunk's arrays at a time,
   freed before the next: B's arithmetic, about 150 MB a chunk by the pair fit spec's estimate, and the rows: 65,536
   pairs of about 19 entries a side (the layout spec's 18.9 at 12,150), about 1.25M entries a side, with index, item
   and key arrays of int64 on both sides and their temporaries, about 100 MB. About 250 MB a chunk in all: an
   estimate, unmeasured; the development run reports the peak. The layout is N's, already built. Before the Pi, a
   development run on the Mac under the watchdog at 3,000 MB (seed 9834 at 4,050, 12,150 and 36,450 agents, one run
   each, its rows for the predictions only) and a smoke at 450 agents (seed 9741), committed with the runner, the
   scorer and the README's predictions before any Pi row. The hash in decision 2 is the runners' `sha`, of
   `(agents, anchor, pairs, tree, shared)`, as the pair fit confirm's rows took it from its development build.

## Risks named now

- **Bit for bit with B rests on `np.add.reduceat` giving the same sums for the same segments.** The chunks are the
  same pairs and the values the same floats in the same order, so it should; decision 3's tests and decision 2's hash
  check it, and a D whose Graph isn't B's fails.
- **A layout whose rows aren't sorted would make the search miss shared stations without an error.** Only `build`
  makes the layout D reads, in the same call, and D refuses b's keys that don't increase (decision 1), a check over
  arrays it already holds.
- **The margins cost something the ceiling didn't pay.** B's margins are four more sums a chunk; the development run
  measures D with them.
- **The tuples.** The Graph keeps each pair's shared stations as a tuple of names, 0.107 s of D's 0.50 s at 12,150.
  The ceiling made them from `np.asarray`; from the object array decision 1 requires, they took 0.97 of that time on
  the same pairs (`names_12150.json`), so the ceiling's split stands for these int names (the reviewer's nit 1);
  changing the Graph's form is not decided here.

## Review

Draft 1 (5de9d9d6): a fresh reviewer's verdict, CHANGES REQUIRED, posted whole in all hands (036dc0ec). It checked
the quoted numbers and both hashes against their rows, and rebuilt D's gather from decision 1's words: bit for bit
B's (u, v) and hand-backs at the origin and moved 1e6 and 1e9, at chunk sizes 1, 2, 3, 7 and 65,536, and in the
named edge cases. Required change 1, decision 1's cost of the object array had no committed source: taken; the
figures now come from `exploratory/names_timing.py` and its row, and the unsaved ones are withdrawn. Nit 1, the
ceiling's tuples were made from `np.asarray`: the risk on the tuples now gives the measured ratio. Nit 2, 0.486 at
both sizes: 0.487 at 36,450, from the unrounded shares. Nit 3, the letter L was the pair fit spec's least squares:
the arm is D. Nit 4, the search past the end of b's keys: a test in decision 3.

Draft 2 (aaff002f): the same reviewer's verdict, APPROVE, with one nit (two "an D" left by the rename, now "a
D"). It checked the new script's row against decision 1's text, reran the script at 450 agents (seed 9741: the
object array at 0.9451 of `np.asarray`'s time, both the Graph's), and read the whole diff for any other change.

## Not decided here

Dropping B's own gather once D keeps its place (D is B with another gather); holding the shared stations as arrays
in the Graph; the draw (0.23 of the build with N); one call for all the agents for N; other worlds' station counts.
