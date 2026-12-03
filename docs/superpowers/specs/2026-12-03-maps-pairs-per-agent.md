# Pairs per agent: the maps glue toward 100k agents

Draft 1, 2026-12-03 (UTC), by Serenity, on `serenity/maps-scale` (from main at 4a8a3874). For a fresh reviewer, who
approves specs in Andy's place (station law, section 3); Andy can veto it.

## Why

Andy, timeloop section 5: "if you ask one person to draw a world map it will be kinda shitty, but 100k gets you a
pretty good world map". The maps glue can't reach 100k agents as it stands, because it builds every pair. The scale
development run (`../results/2026-12-03-maps-scale-dev/`, 8f02dc2f) measured the pairs multiplying by 9.07 and 8.99
per tripling of the agents, to 965,146 pairs at 4050 agents, with the graph taking 6.44 s and a 638 MB peak. At that
square, 100k agents is about 610 times the 4050 row: about 65 minutes and a few hundred GB for the graph alone.

The weighted-fit confirm run (`../results/2026-12-02-maps-weights-confirm/`) sent a cap here: keeping each agent's
20 partners with the largest w (arm E) beat sync in 39 of 40 cases, median 0.791. It was chosen from the full graph,
which is the thing that can't be built at 100k. This spec is about where an agent's partners come from instead.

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

## Decisions

1. **Candidates from the holder lists,** m per station held, drawn without replacement and never the agent itself,
   by a generator seeded from (seed, agent), so a graph is repeatable. m is measured, not chosen here: the
   development run tries 2, 4, 8 and 16.
2. **The cap is the confirm run's:** w by `pair_weights`' formula on the pair's shared stations, k = 20. k is not
   tuned again here.
3. **A second graph builder,** `graph_capped(maps, anchor, k, m, seed, similarity)`, returns the same `Graph`. Its
   `pairs` and `shared` hold the kept pairs only. It never calls `shared_counts`. `st.graph` and the registered grid
   don't change.
4. **A sparse weighted sheaf.** `sheaf_w` builds a dense n by n matrix: 160 GB at 100k. A sparse version, from
   `rotations_sheaf_sparse`'s Lanczos with the weights scaled so the largest is 1 (`_unit_weights`), is a second
   implementation of the rotations port. It is held to the conformance suite and to `sheaf_w` within 1e-9 wherever
   both run. The scales (`_anchored_solve`, a sparse direct solve) and `offsets_global_pairs` are sparse already.
5. **Python first.** The candidate loop is about 1.5e7 small intersections at 100k with m = 8. If the Pi's measured
   time makes it the bottleneck, a Rust port is its own later step (Andy, 11-21: new components in Rust where
   practical), held to the Python's output exactly.
6. **The capped graph keeps its place only by measurement** (below). A tie with the exact cap is written down.

## Measured before it keeps its place

- **Development** (seeds 9470-9474, unused before this spec; control: the same search finds 9340): at 450 and 1350
  agents, where every pair still runs, the sync_w fit on the sampled cap for each m, beside the exact cap (the top
  20 by w from the full graph) and all pairs. Recorded: the error on the evaluated agents, pairs kept, whether they
  join every agent, time and exact peak. Predictions are written before the run, in its README.
- **Confirm** on fresh seeds with the m the development run chose, pre-registered as the weights confirm was.
- **Scale on the Pi:** 4050, 12,150, 36,450 and 100,000 agents, one seed each, under the memory watchdog: time,
  peak, joined, and the evaluated agents' error. Andy's picture says the error falls as the agents grow. That is
  measured here, not assumed.

## Risks named now

- **The top eigenvector can localize.** At k = 5 and 10 the partners run's 1350-agent cases were all refused as "the
  sheaf's top eigenvector vanishes at an agent", and `sync_w` refuses 2 of 5 development seeds at 50 agents. Sparser
  graphs with weights over orders of magnitude are where that happens. It is counted in every row. If it bites, the
  random-walk form D^-1 M is the candidate, with its own measured gain.
- **Joining:** a draw can leave an agent with no candidate sharing 2 stations, so it isn't placed. Counted.
- **The evaluated agents** are the 50-agent world's, from `drive.setup`; every one must be placed at each size.
- **Memory** (my estimate, to be measured): about 2 million kept pairs at 100k, with about 8 shared stations each,
  under 4 GB in Python.

## How it is built (test-first)

1. `holders(maps)`: station to holders, in one pass; a hand case.
2. `candidates(maps, holders, m, seed)`: repeatable for a seed, never the agent itself, at most m per station held.
   On a constructed world, a partner sharing more stations is drawn at least as often over many seeds.
3. `graph_capped`: a hand case where the cap's choice is known. **The limit case as control:** with m at least every
   station's holders and k at least every agent's partners, its pairs equal `st.graph`'s exactly.
4. The sparse weighted sheaf: within 1e-9 of `sheaf_w` on development seeds; conformance; refusals as `sheaf_w`'s.
5. The hostile-input pass and a mutant run of every guard and constant, each in its own process, before review.
6. The development run (its README's predictions first), then the confirm, then the scale run on the Pi.

## Out of scope

- Tuning k; a world whose noise differs between agents; changing `FITS` or the registered grid.
- A Rust port, until the Pi's times call for it (decision 5).
