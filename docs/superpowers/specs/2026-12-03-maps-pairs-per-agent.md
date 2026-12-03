# Pairs per agent: the maps glue toward 100k agents

Draft 2, 2026-12-03 (UTC), by Serenity, on `serenity/maps-scale` (from main at 4a8a3874; rebased onto 16fa819d). A
fresh reviewer read draft 1 (c66869ac) and approved it with two required changes, taken here with its five
suggestions; see "Review". It approves in Andy's place (station law, section 3), and Andy can veto it.

**It depended on the weighted fit** for `pair_weights`. Rio Grande merged that to main as 16fa819d (2026-12-03, 04:11
UTC), and this branch was rebased onto it, so every commit id this spec gave before that changed; the old ids were
never pushed. Before the rebase, then after: draft 1 c66869ac, 4997c114; the scale run 97be7a4d and 8f02dc2f,
abe1cb4c and ce4bb688; draft 2 e10b3b65, 2cec0707; steps 1-2 RED 18e42378, 145e635e, and GREEN 8b21f8c8, a0f9a0eb;
MAP up next da23b00f, 09efb192. The room's posts give the old ones.

## Why

Andy, timeloop section 5: "if you ask one person to draw a world map it will be kinda shitty, but 100k gets you a
pretty good world map". The maps glue can't reach 100k agents as it stands, because it builds every pair. The scale
development run (`../results/2026-12-03-maps-scale-dev/`, ce4bb688) measured the pairs multiplying by 9.07 and 8.99
per tripling of the agents, to 965,146 pairs at 4050 agents, with the graph taking 6.44 s and a 638 MB peak. At that
square, 100k agents is about 610 times the 4050 row: about 65 minutes and a few hundred GB for the graph alone.

The weighted-fit confirm run (`../results/2026-12-02-maps-weights-confirm/`) sent a cap here: keeping each agent's
20 partners with the largest w, with the sync fit unweighted (arm E), had at most 0.95 of the error of sync on all
pairs (arm A) in 39 of 40 cases, and less in all 40, median 0.791. Weighting those kept pairs as well (arm G) was
not reliably better: median 0.798, and better than E in 24 of 40. The cap was chosen from the full graph, which is
the thing that can't be built at 100k. This spec is about where an agent's partners come from instead.

## The mechanism (my reasoning, before any measurement)

- **What an agent knows** is its own map: about 19 station ids, with positions in its own frame (18.7 to 18.8 per
  agent in the scale run). It doesn't know its centre. A partner is another agent holding 2 or more of the same
  stations.
- **Holder lists** (station to the agents holding it) take one pass over the maps: 19 entries per agent, about 1.9
  million at 100k, and no pairs.
- **Candidates:** for each agent and each station it holds, draw m of that station's other holders. An agent that
  shares s stations with me can be drawn at each of them, so its chance of being drawn grows with s, roughly as
  1 - (1 - m/h)^s for a station with h holders. The draw leans toward the partners that overlap most. Those are the
  ones whose shared stations spread widest, so the ones with the largest w. That is the reason to expect it to work.
  It gives at most 19m candidates per agent, and its work is about 19 m n intersections of two small sets.
- **Cap:** among an agent's candidates sharing 2 or more stations, keep the k with the largest w. A pair is kept when
  either agent keeps it (the rule the partners and weights runs used).
- **Placement** is unchanged: the anchor's breadth-first order over the kept pairs.
- **A precedent, second and labelled:** approximate nearest-neighbour graphs are built the same way, from a sample of
  candidates rather than all pairs (NN-descent, Dong, Charikar and Li, 2011). It is not the reason; the reason is
  the draw's lean above.
- **Checked by the reviewer, by simulation** on committed code (1350 agents, seed 777001): across 108,836 pairs,
  Spearman(s, w) = 0.896, and the draw's recall of each agent's true top 20 by w rose with m: 0.37, 0.59, 0.84 and
  0.97 at m = 2, 4, 8 and 16, against 0.06 for a uniform draw as large as m = 8's.

## Decisions

1. **Candidates from the holder lists,** m per station held, drawn without replacement and never the agent itself,
   by a generator seeded from (seed, agent), so a graph is repeatable. m is measured, not chosen here: the
   development run tries 2, 4, 8 and 16.
2. **The cap is the confirm run's:** w by `pair_weights`' formula on the pair's shared stations, k = 20. k is not
   tuned again here. w only chooses the pairs.
3. **One fit scores every arm: sync, unweighted,** by its sparse stages: `rotations_sheaf_sparse`, `scales_log` and
   `offsets_global_pairs`, as the partners run used them. The arms differ only in their pairs: **A**, all pairs;
   **E**, the exact cap (the top 20 by w from the full graph); **S(m)**, the sampled cap. Weighting the kept pairs is
   out, since arm G earned nothing over E. So the 100k path needs no weighted sheaf, dense or sparse.
4. **A second graph builder,** `graph_capped(maps, anchor, k, m, seed, similarity)`, returns the same `Graph`. Its
   `pairs` and `shared` hold the kept pairs only. It never calls `shared_counts`. `st.graph` and the registered grid
   don't change.
5. **One agent at a time.** Candidates are drawn, intersected and cut to k for one agent before the next, so the
   working set is one agent's 19m candidates plus the pairs kept so far.
6. **Python first.** The candidate loop is about 1.5e7 small intersections at 100k with m = 8. If the Pi's measured
   time makes it the bottleneck, a Rust port is its own later step (Andy, 11-21: new components in Rust where
   practical), held to the Python's output exactly.
7. **The sampled cap keeps its place only by measurement** (below). A tie is written down.

## Measured before it keeps its place

- **Development** (seeds 9470-9474, unused before this spec; control: the same search finds 9340): at 450 and 1350
  agents, where every pair still runs, arms A, E and S(m) for each m. Recorded: the error on the evaluated agents,
  pairs kept, whether they join every agent, time and exact peak. Its README, written before the run, fixes in
  numbers what counts as S(m) beating A, and as S(m) tying E or A, and how m is chosen.
- **Confirm** on fresh seeds with that m, pre-registered as the weights confirm was.
- **Scale:** 4050 agents on the Mac with all three arms (A fits there: 638 MB in the scale run), then 12,150, 36,450
  and 100,000 on the Pi, one seed each, under the memory watchdog: time, peak, joined, and the evaluated agents'
  error. A runs on the Pi while it fits in memory. Andy's picture says the error falls as the agents grow. That is
  measured for S, not assumed.

## Risks named now

- **No baseline past about 14,000 agents.** All pairs can't be built there (the scale run's square puts 8 GB near
  14,000), so S's gain over A is measured only up to the largest size A runs at. Past it, the results say S runs
  and what its error is, not that it beats A.
- **The top eigenvector can localize.** At k = 5 and 10 the partners run's 1350-agent cases were all refused as "the
  sheaf's top eigenvector vanishes at an agent". k = 20 ran at 1350, but the sampled cap is sparser in a different
  way. Counted in every row; if it bites, the random-walk form D^-1 M is the candidate, with its own measured gain.
- **Joining:** a draw can leave an agent with no candidate sharing 2 stations, so it isn't placed. Counted.
- **The evaluated agents** are the 50-agent world's, from `drive.setup`. If one is not placed in an S(m) graph, that
  row records it as a failure of S(m) at that size, and m is not changed within a run.
- **Memory** (my estimate, measured in every row): about 2 million kept pairs at 100k, with about 8 shared stations
  each, under 4 GB in Python, with decision 5's working set on top.

## How it is built (test-first)

1. `holders(maps)`: station to holders, in one pass; a hand case.
2. `candidates(maps, m, seed)`: repeatable for a seed, never the agent itself, at most m per station held.
   On a constructed world, a partner sharing more stations is drawn at least as often over many seeds.
3. `graph_capped`: a hand case where the cap's choice is known. **The limit case as control:** with m at least every
   station's holders and k at least every agent's partners, its pairs equal `st.graph`'s exactly.
4. The arms' fit on a capped graph runs through the port suite's conformance, as every stage's does.
5. The hostile-input pass and a mutant run of every guard and constant, each in its own process, before review.
6. The development run (its README's predictions first), then the confirm, then the scale runs.

## Found in building

- **Steps 1 and 2** (RED 145e635e, GREEN a0f9a0eb): `swarm/maps/partners.py` and `tests/swarm/test_maps_partners.py`, 32
  tests.
- **The interface changed in one place.** `candidates(maps, m, seed)` builds the holder lists itself, where the spec
  had them handed in: holder lists from outside could fail to match the maps, and it would have to check that. It
  yields (agent, candidates) one agent at a time (decision 5).
- **The draw is numpy's choice without replacement,** by measurement. I first wrote Floyd's algorithm by hand,
  believing choice shuffled all of a station's holders, about 4,750 per station at 100k agents. Timed on the Mac
  (numpy 2.4.3), choice of 8 took 2.2 to 2.4 us whether from 10 or from 10 million, and the hand-written draw's one
  call took 2.2 us before its Python loop: no gain, so the plain method stays.
- **A guard went:** skipping a station only the agent holds. Its mutant survived, and it was equivalent: an empty
  draw leaves the stream where it was (300 of 300 seeds the same, where the draw differs between seeds in 270,
  checked again after the change to choice), so the guard was removed.
- **Mutants:** on the first version, 18, each in its own pytest process; 15 killed by the tests written first. Two
  survivors were gaps, each closed by a test written after the code and run alone with -k against its mutant (killed;
  the original passes): a generator of maps passed the checks, since all() used it up and the holder lists came back
  empty; and one stream for every agent passed, since nothing checked that agents draw apart. The third was the guard
  above. On the version with choice, all 17 of its mutants were killed, drawing with replacement and forgetting to
  leave the agent out among them.
- **Suite, steps 1-2:** tests/swarm, 1,652 passed on the Mac.
- **Step 3** (RED 4c9951dc, then GREEN): `graph_capped`, 21 tests. A candidate is weighed by `_weigh`, the per-pair
  body of `pair_weights` moved out unchanged, so the sampled cap and the exact cap weigh a pair alike and refuse
  alike; the placement is `_place`, st.graph's breadth-first placement moved out. A hand case worked by hand
  (identity frames, w half the spread), the limit case (m and k past everything give st.graph's pairs, placement and
  tree exactly), and m past every holder giving the weights runs' exact cap at k = 20, with a control that the cap
  dropped pairs.
- **Step 3's mutants:** 18 on the first version, 16 killed. The two survivors were equivalent, and both lines went: a
  check that both ends of a kept pair are placed (one is whenever the other is), and putting the pair's sides in
  index order before weighing (w adds 1/S for each side, and floating point addition commutes). On the version
  without them, 17 of 17 killed, among them the code moved into `_weigh` and `_place`. One kill was hollow: reversing
  the tie order also made every kept index negative, so it failed on that. A mutant reversing only the tie order
  survived; a hand case with exact ties now kills it (run alone with -k; the original passes).
- **Suite, step 3:** tests/swarm, 1,774 passed on the Mac.
- **Step 4:** `tests/swarm/test_maps_ports.py`, 21 tests. Every rotations, scales and offsets stage keeps its port's
  contract on graph_capped's graphs, arm E (every holder drawn) and arm S(4), at k = 20 from each case's anchor,
  cases 9200, 9201 and 9203. And arm E is the weights runs' exact cap: the same agents, anchor, pairs and shared, and
  the arms' one fit (decision 3) gives the same z, w and error bit for bit. No code was needed, so the tests passed
  on their first run. What they reach: at 150 agents E keeps 1,292 of 1,334 pairs and S(4) 1,268, a different set; at
  450, E 5,449 of 11,918 and S(4) 5,685 (the sampled cap keeps more pairs than the exact one, since the agents'
  sampled tops agree less); at 50, k = 20 keeps every pair, so the test's k - 1 control can't bite there (its escape
  clause), and the graphs differ from st.graph's only in dropping the 19 pairs that share one station. Four mutants
  of graph_capped, run against these tests alone, were killed, each read by its failure lines: a pair's ends swapped
  (refused, no entry in g.shared), a shared station dropped (the offsets' optimality), the anchor at index 0 (the
  tree stages' anchor contract), and pairs that don't join the agents (a singular solve).
- **Found in step 4, older than this branch:** on a graph whose pairs and shared edges split into islands (the tree
  still joining them), `offsets_global` and `offsets_global_pairs` return NaN offsets with only a MatrixRankWarning,
  and `scales_log` refuses with a message about floating point range, not the split. No builder makes such a graph
  (st.graph and graph_capped place only agents their pairs join), and a fit computes its rotations first, which
  refuse it; so no result holds such a NaN. But the ports promise a PortError, never a NaN: fixed test-first, below.
- **Suite, step 4:** tests/swarm, 1,795 passed on the Mac.
- **The islands refusal** (1849553b, test first, then the fix): `_joined` in stages.py, called by each stage that
  reads the pairs or the shared edges just before its solve, after its own checks of what it reads, so their messages
  don't change. A graph whose edges leave an agent apart from the anchor is refused with "the graph's pairs (or
  shared edges) don't join every placed agent to the anchor: k of the n lie apart from it". 21 tests, the 7 stages on
  3 hand cases (two islands; the last agent alone; the anchor alone), each with the same graph, every link kept, as
  its control. The sparse stage's branch for a graph with no pairs went, since the check refuses it first; so
  `test_agents_with_no_pairs_are_refused` now matches the new message instead of "repeated" (six agents, no pairs: 5
  of the 6 lie apart). Mutants: 11 of 11 killed, each read by its failure lines, after two first survived (the
  anchor's piece read as agent 0's, and a refusal only for 2 or more apart), which the second and third cases now
  kill. Without its call, the sparse stage met the islands as ARPACK's error -9. Cost, my arithmetic from timing one
  pairs check and one shared check: about 4 to 5% of the sparse sync fit (1.9 ms of 38 ms at 450 agents, 15 ms of 348
  ms at 1350). tests/swarm: 1,816 passed on the Mac.
- **Step 5, the hostile-input pass of graph_capped,** each case beside st.graph on the same maps. Every bad position
  (the string "1", None, np.str_, a list, 10**400 at both signs, NaN, 1e308(1+i)) is refused with PortError, since
  `_weigh` checks a pair's positions before anything uses them (wrong for a station only one agent holds, which is
  never weighed: Rio Grande's review, below). One gap: shared stations of kinds that don't compare (a str, a lone
  surrogate, a tuple or None beside ints) raised sorted's TypeError. Now `_shared` refuses them by name: 4 tests,
  written first and failing for that reason; mutants: catching ValueError instead, and naming the wrong kinds, were
  killed; a third, the catch removed, was a SyntaxError (hollow), and the first stands for it. Accepted as they are:
  a position True (a number, as every stage takes it); a NaN float station key, which sorts without an error though
  floats with NaN have no total order (no world makes one; untested); and the similarity hook and a Mapping whose
  iteration raises, which are code, not data, and fail as st.graph fails. tests/swarm: 1,820 passed on the Mac.
- **Found in step 5, in st.graph on main:** it doesn't refuse a bad position. The string "1", None and 10**400 give
  numpy's UFuncTypeError, a NaN gives LinAlgError ("SVD did not converge") with LAPACK's "illegal value" lines on
  stderr, and 1e308(1+i) returns a Graph. tests/swarm/test_maps_refusals.py's docstring says graph() refuses a NaN or
  infinite position before any pair is made; for a NaN it doesn't. Its mixed station kinds raise the same TypeError.
  The fix is the next step, held to the registered rows: a refusal only, so no honest output changes (true of every
  world; not of maps whose stations can't be put in order where none is shared, which main answered: Rio Grande's
  review, below).
- **st.graph's refusals** (test first, then the fix): `_checked_maps`, before any pair is made, refuses a position
  that isn't a finite number (the file's own NOT_POSITIONS: NaN, inf, the string "1", None, a list, an array, a value
  whose repr raises, 10**400 at both signs) and stations of kinds that don't compare. 13 tests, failing first with
  numpy's cast and SVD errors and sorted's TypeError; test_maps_refusals.py's docstring now says what holds. Mutants,
  4 of 4 killed: the call removed (13 failed), the position check off (9), catching ValueError (4), sorting by repr
  so nothing fails (4). The 1e308(1+i) case isn't a gap: its positions are finite, and its pair (0, 1) gets u =
  5e-309(1-i), below the smallest normal float, which every stage's ratio check refuses. Cost, one run each: 0.9 ms
  of st.graph's 147 ms at 450 agents, 2.7 ms of 1,327 ms at 1350. The registered rows of seed 6000 still reproduce
  (test_maps_ports). tests/swarm: 1,833 passed on the Mac.
- **Rio Grande's review of maps-scale at 453642ba (63a3848c): NOT YET, four fixes, all made test-first.** (1)
  graph_capped now calls `st._checked_maps` first, so a bad position at a station only one agent holds (NaN, inf, the
  string "1", None, 10**400 at both signs), which it never weighed and `fits.error` then crashed on, is refused by
  name: 6 tests, failing first with DID NOT RAISE. (2) The draw walks each map's stations in sorted order, so equal
  maps draw alike whatever their key order: world 9480 at 150 agents with its keys reversed now draws the same
  candidates (m 2) and gives the same graph (k 5), where it drew others (agent 0's among them). In all 90 worlds the
  development and confirm runs built, every map's keys were already ascending (55,500 maps; the same check flagged
  450 of 450 reversed), so those runs stand (serenity/maps-pairs-dev, the confirm's README). (3) partners.py's
  docstring cites ce4bb688, not the unpushed 8f02dc2f. (4) One rule for every builder: `_stations_in_order`, split
  out of `_checked_maps`, refuses stations of kinds that don't compare whether or not one is shared, in st.graph,
  graph_capped and candidates (whose draw sorts). Main answered such maps when the odd station wasn't shared; no
  world makes one. 8 tests (4 kinds, shared or one agent's), replacing `_shared`'s 4; `_shared` no longer catches,
  since nothing reaches it unchecked. Mutants, 5 of 5 killed: graph_capped's check removed (7 failed), candidates'
  check removed (8), the draw unsorted (1), st.graph's order check removed (12), catching ValueError (12).
  tests/swarm: 1,844 passed on the Mac.

## Out of scope

- Tuning k; weighting the kept pairs; a world whose noise differs between agents; changing `FITS` or the grid.
- A Rust port, until the Pi's times call for it (decision 6).

## Review

A fresh reviewer read draft 1 (c66869ac, now 4997c114) on 2026-12-03 and approved it with changes. Its verdict is
posted whole in the room (fc83e341). Taken:
- **Required:** the dependency on `serenity/maps-weighted-fit` is now stated at the top.
- **Required:** one fit for every arm. Draft 1 said "the sync_w fit" for the sampled cap and left the others open.
  The confirm run's arm G (the cap, weighted) earned nothing over E (the cap, unweighted), so every arm is scored by
  unweighted sync. That also drops draft 1's sparse weighted sheaf, and with it suggestion 7, its missing name.
- **Suggested, taken:** the tie is fixed in numbers in the development README before the run (decision 7); no
  baseline past about 14,000 agents is now a risk; the working set while drawing is decision 5; an unplaced
  evaluated agent is recorded as a failure of that row.

The reviewer also simulated the draw on committed code and found it leans as the spec reasoned (Mechanism, last
item), and checked every number and commit id against the committed files, and the seeds' freshness.
