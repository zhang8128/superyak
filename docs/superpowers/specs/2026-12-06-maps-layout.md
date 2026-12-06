# The weighing over a layout: gathering and weighing from arrays, in numpy and in Rust

Serenity, 2026-12-06. Draft 1, for a fresh reviewer (station law, section 3). Branch serenity/maps-layout, off main
24165cab.

## Why

The next cost decided it (`docs/superpowers/results/2026-12-04-maps-next-cost`, on serenity/maps-next-cost at
fc830e65, in review): with the closed form in place, V's weighing is 0.31822 of `scale.graph`'s build by the median of
three runs at 100,000 agents on the Pi, at least the 0.3 bar, so "a spec for the weighing in Rust follows". This is
that spec. It doesn't change that decision; it says what the port has to cover for it to matter.

**What the rows I have say (exploratory, one run each on the Mac, not a measurement; the scripts and rows are in
`docs/superpowers/results/2026-12-06-maps-layout/exploratory/`):**

- Inside `_weighed_at_once`, 0.786 of the time is pulling positions out of the map dicts into arrays, and 0.159 is
  numpy's arithmetic (12,150 agents; 0.780 and 0.163 at 4,050). A port of the arithmetic alone could touch about
  0.16 of the weighing, about 0.05 of the build. The cost is reading maps held as dicts, a lookup and a `complex()` in
  Python for each of 9,217,540 station entries at 12,150 agents.
- The next cost's `gather` step, the shared stations of each candidate pair by set intersection, is the same kind of
  cost: 0.1471 of the build on the Pi, beside the weighing's 0.3182.
- Laid out once as compressed rows (each agent's stations sorted and numbered as integers, with their positions), the
  gather and the weighing run in numpy with no Python loop over stations in 0.2554 of today's time at 4,050 agents and
  0.2943 at 12,150, the layout's build included, with the same answer as today's path on every agent, bit for bit.

So the port takes the gather and the weighing together, over a layout built once, and Rust is held to the rule: it
keeps its place only by a measured gain over the same layout in numpy.

## Decisions

1. **The layout.** Built once per `graph_capped` call from the checked maps: the stations numbered in sorted order
   (graph_capped already checks they can be sorted), and each agent's stations in compressed rows, `ptr` (int64, one
   more than the agents), `code` (int64, each agent's station numbers increasing) and `pos` (complex128, their
   positions). Its build is part of each arm's time. It holds the same positions as the maps, so the sums add in the
   same order as `_shared`'s sorted stations give them today.
2. **Three arms for the gather and the weighing**, each giving, for agent a and its drawn candidates, the (w, b) of
   every candidate sharing 2 or more stations with a, in drawn order, or None where V hands the agent back to A:
   - **V**, today's, the plain method: `_shared` for each candidate, then `_weighed_at_once`.
   - **N**, numpy over the layout, one agent at a time, as the ceiling's `weigh_arrays` does it: a's stations marked
     in a scratch row the size of the stations, the candidates' rows gathered by index, kept where a holds the station
     and the candidate shares 2 or more, then V's arithmetic on the gathered positions.
   - **R**, Rust over the layout: one call for all the agents. The crate is a `cdylib` with a C ABI and no crates.io
     dependencies, built with `cargo build --offline --release` as engram/native/corpus_index is, and called through
     ctypes on numpy arrays, so the layout and the draws aren't copied through a pipe. Python passes the layout and
     every agent's draw (compressed rows again); Rust returns the w and b of the weighed candidates per agent and a
     flag for each agent V would hand back. Its sums run left to right, as `np.add.reduceat` adds, and |p|^2 as
     numpy computes `np.abs(p) ** 2`.
   The draw, the top k, the placement and the assembly stay as `scale.graph` runs them; A stays V's fallback in all
   three (an agent handed back is weighed again one by one).
3. **The same Graph, or nothing.** Every arm must build exactly the Graph V builds: at 100,000 agents and seed 9823 on
   the Pi, `graph_sha256` 3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622, the closed form's Graph in
   the pair fit confirm and the next cost. An arm that builds any other Graph decides nothing, whatever its time.
4. **Tests first, and conformance.** Before any arm's code: tests that V, N and R give the same (w, b) lists, bit for
   bit, and the same hand-backs, on generated maps that include an agent with no candidates, candidates sharing 0, 1
   and 2 stations, equal positions (a spread of 0), spreads at both ends of the band, maps moved a million from the
   origin, and station names that aren't integers. Hostile inputs at the ctypes boundary (wrong dtype, a
   non-contiguous array, a length that disagrees with `ptr`, a station number out of range) are refused in Python,
   by name, before the call; Rust checks the same bounds again and returns an error code, never reads out of range.
   `cargo test` holds R's own cases. Every guard is mutated, each mutant in its own session.
5. **Where it lives.** `swarm/maps/layout.py` holds the layout and N; `swarm/native/weigh/` the crate and its tests;
   `partners.WEIGHINGS` gains "N" and "R". The default stays P, so every registered run reproduces; `scale.graph`
   passes whichever arm decision 7 keeps.
6. **What is measured:** `scale.graph`'s build with each arm, at 100,000 agents on the Pi, the next cost's world and
   anchor, seed 9823. Three runs, each one process, building each arm's Graph twice and keeping the faster; the arms'
   order turns with the run (V N R, N R V, R V N). Controls in every run: inside the heavy-work lock, not killed, exit
   0, every build's Graph the known hash, R's library built in that run's archive from its committed source, with the
   library's sha256 in the row.
7. **What decides, by the medians of the three runs:**
   - N keeps its place if N's build takes at most 0.85 of V's.
   - R keeps its place if R's build takes at most 0.85 of N's (of V's, if N doesn't keep its place): a second
     language and a toolchain in CI cost something, so the bar is the weighing spec's bar for V over A.
   - `scale.graph` passes the faster kept arm; if neither keeps its place, V stays, written down.
   A median within 3 points of a bar is said to be close; it decides all the same.
8. **Bounded memory, announced.** Each process under the memory watchdog with one thread for the maths libraries:
   6,144 MB and 3,600 s on the Pi (the next cost's build peaked at 2,013.0 MB at 100,000), through the heavy-work
   lock, the Pi's load logged once a minute, announced in all hands before it starts. Before the Pi, a development run
   on the Mac under the watchdog at 3,000 MB (seed 9834 at 4,050, 12,150 and 36,450 agents, one run each, its rows
   for the predictions only) and a smoke at 450 agents (seed 9741), committed with the runner, the scorer and the
   README's predictions before any Pi row.
9. **If R keeps its place,** `scale.graph` finds its library by a path the repository names; if the library isn't
   built, it refuses by name and says how to build it, with no quiet fallback to N or V. CI builds the crate in the
   jobs that run the swarm suite.

## Not decided here

A whole-graph numpy arm (gathering every agent's candidates in one pass needs an agents-by-stations table, whose size
grows with the stations, or a sort-merge over all pairs); porting the draw (0.1956 of the build) or the similarities
(0.2285); other worlds' station counts (world.nested has 400 at both sizes measured on the Mac, 4,050 and 12,150
agents).
