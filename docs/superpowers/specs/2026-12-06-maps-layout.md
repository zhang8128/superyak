# The weighing over a layout: gathering and weighing from arrays, in numpy and in Rust

Serenity, 2026-12-06. Approved: draft 2, after a fresh reviewer's required changes (station law, section 3).
Branch serenity/maps-layout, off main 24165cab.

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
  0.2943 at 12,150, the layout's build included. The answer was V's, bit for bit, on every agent of those two runs;
  none was handed back, and no band edge or non-integer station name came up, so those cases wait for decision 4.

So the port takes the gather and the weighing together, over a layout built once, and Rust is held to the rule: it
keeps its place only by a measured gain over the same layout in numpy.

## Decisions

1. **The layout.** Built once per `graph_capped` call from the checked maps: the stations numbered in sorted order
   (graph_capped already checks they can be sorted), and each agent's stations in compressed rows, `ptr` (int64, one
   more than the agents, starting at 0, never decreasing, ending at the length of `code`), `code` (int64, each
   agent's station numbers increasing) and `pos` (complex128, their positions). Its build is part of each arm's time.
2. **Three arms for the gather and the weighing**, each giving, for agent a and its drawn candidates, the (w, b) of
   every candidate sharing 2 or more stations with a, in drawn order, or None where the agent is handed back to A:
   - **V**, today's, the plain method: `_shared` for each candidate, then `_weighed_at_once`.
   - **N**, numpy over the layout, one agent at a time, as the ceiling's `weigh_arrays` does it: a's stations marked
     in a scratch row the size of the stations, the candidates' rows gathered by index, kept where a holds the station
     and the candidate shares 2 or more, then V's arithmetic on the gathered positions. It calls the same
     `np.add.reduceat` as V on the same positions in the same order, so its w is V's bit for bit by construction.
   - **R**, Rust over the layout, called as N is: once per agent, with that agent's draw, so N and R differ in the
     language and nothing else. The crate is a `cdylib` with a C ABI and no crates.io dependencies, built with `cargo
     build --offline --release`. That is new ground here: the repository's one Rust crate, `engram/native/corpus_index`,
     is a program run as a subprocess, and its ctypes libraries (`engram/sheaf_native.py` over `sheaf_kernel.c`) are C.
     R follows sheaf_native's convention: Python allocates every output (the w, the b, their count and a hand-back flag)
     and passes pointers; Rust allocates nothing that crosses the boundary and frees nothing it was given. Its sums are
     its own, left to right, and |p|^2 is re^2 + im^2. `np.add.reduceat` does not add left to right (the reviewer's
     test, and mine on numpy 2.4.3: a left fold can differ from it from 3 terms up, in float64 and complex128;
     `exploratory/reduceat_order.py`), and copying numpy's internal order would tie R to a numpy version and its SIMD
     paths. So R's w may differ from V's in the last bits, as V's does from P's, and decision 3 is what it must meet.
   R applies V's band (SPREAD_LOW, SPREAD_HIGH, SPREAD_SHARE) to its own spreads and hands the agent back outside it.
   The draw, the top k, the placement and the assembly stay as `scale.graph` runs them; A stays the fallback in all
   three (an agent handed back is weighed again one by one). One call for all the agents, for N and R alike, is not
   decided here.
3. **The same Graph, or nothing.** Every arm must build exactly the Graph V builds: at 100,000 agents and seed 9823 on
   the Pi, `graph_sha256` 3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622, the closed form's Graph in
   the pair fit confirm and the next cost. This is the pass condition V met with sums in another order than P's (the
   weighing spec's decision 5), and R meets the same one. An arm that builds any other Graph decides nothing.
4. **Tests first, and conformance.** Before any arm's code, on generated maps that include an agent with no
   candidates, candidates sharing 0, 1 and 2 stations, equal positions (a spread of 0), spreads at both ends of the
   band, maps moved 1e6 and 1e9 from the origin, and station names that aren't integers:
   - N gives V's (w, b) lists and hand-backs, bit for bit.
   - Where V and R both weigh an agent, they give the same b in the same order and R's w is within 1e-6 relative of
     V's (30 times V's own worst against P, 3.11e-08, Rio Grande 261e9f83); the worst is reported. Where one of them
     hands back and the other weighs, the one that weighs is within 1e-6 of A's. Away from the band's edges (each
     spread more than 10 times inside each bound), they hand back the same agents.
   - Hostile inputs at the ctypes boundary are refused in Python, by name, before the call: wrong dtype, an array
     that isn't C-contiguous, `ptr` not starting at 0, decreasing anywhere or not ending at the length of `code`, a
     station number or a drawn agent out of range, an output array too short. Rust checks the same bounds again with
     signed lengths and returns an error code; it never reads or writes out of range. `cargo test` holds R's own
     cases.
   - Every guard is mutated, each mutant in its own session, with backups.
5. **Where it lives.** `swarm/maps/layout.py` holds the layout and N; `swarm/native/weigh/` the crate and its tests;
   `partners.WEIGHINGS` gains "N" and "R". The default stays P, so every registered run reproduces; `scale.graph`
   passes whichever arm decision 7 keeps.
6. **What is measured:** `scale.graph`'s build with each arm, at 100,000 agents on the Pi, the next cost's world and
   anchor, seed 9823. Three runs, each one process, building each arm's Graph twice and keeping the faster; the arms'
   order turns with the run (V N R, N R V, R V N). Controls in every run: inside the heavy-work lock, not killed, exit
   0, every build's Graph the known hash. R's library is built at the start of each run from that run's archive of
   the commit, into a target directory of its own inside the archive (`CARGO_TARGET_DIR`, checked empty before the
   build), and loaded by its absolute path. The runner hashes the built file before loading it and again after the
   last build, refuses the run if the two differ or the loaded path isn't that file, and puts the hash and the
   commit's tree hash of `swarm/native/weigh/` in the row.
7. **What decides, by the medians of the three runs:**
   - N keeps its place if N's build takes at most 0.90 of V's: the weighing spec's bar for A over P, a change that is
     bit for bit by construction in the same language, which N is too.
   - R keeps its place if R's build takes at most 0.85 of N's (of V's, if N doesn't keep its place): a second
     language and a toolchain in CI cost something, so the bar is the weighing spec's bar for V over A.
   - `scale.graph` passes the faster kept arm; if neither keeps its place, V stays, written down.
   A median within 3 points of a bar is said to be close; it decides all the same.
8. **Bounded memory, announced.** Each process under the memory watchdog with one thread for the maths libraries: 6,144
   MB and 3,600 s on the Pi (the next cost's build peaked at 2,013.0 MB at 100,000), through the heavy-work lock, the
   Pi's load logged once a minute, announced in all hands before it starts. What the layout adds, estimated from the
   exploratory rows at 12,150 (229,809 entries, about 18.9 per agent): 100,000 x 19 entries of 24 bytes, about 46 MB,
   plus 0.8 MB of `ptr`; per agent, arrays the size of its drawn candidates' stations (at least 71.8 weighed candidates
   of about 19 stations each, from 872,004 weighed pairs), freed before the next. Nothing else grows with the agents.
   Before the Pi, a development run on the Mac under the watchdog at 3,000 MB (seed 9834 at 4,050, 12,150 and 36,450
   agents, one run each, its rows for the predictions only) and a smoke at 450 agents (seed 9741), committed with the
   runner, the scorer and the README's predictions before any Pi row.
9. **The toolchain and CI.** rustc 1.100.0 is on the Mac and the Pi (checked 2026-12-06). The CI job that runs `make
   check-swarm` (`engram`, ubuntu-latest, x86_64) gains a step that builds the crate before it and prints `cargo
   --version`; R's tests fail, never skip, when the library is missing. arm64 Linux is in no CI job: the Pi's suite,
   which section 2 requires before any merge, is where R is tested on it, and the Mac covers macOS on arm64. If R
   keeps its place, `scale.graph` finds its library by a path the repository names; if the library isn't built, it
   refuses by name and says how to build it, with no quiet fallback to N or V.

## Risks named now

- **R's sums are in another order than V's** (decision 2). A last-bit difference can change a kept pair at the cap's
  boundary; decision 3 catches it, and then R fails, as the weighing spec named for V.
- **The call is the same shape for N and R, so a per-call cost counts against R.** Each ctypes call converts its
  arguments in Python; its cost per agent is unmeasured. If R loses by it, one call for all the agents is the next
  question, for both arms, with its memory estimated first (it holds every agent's draw at once).
- **A new boundary between Python and native code.** An out-of-range read in Rust is unsafe memory in the Python
  process. Decision 4's checks on both sides, signed lengths in Rust, and the mutation of every guard are the answer.
- **A stale library** would time the wrong code with the right answer. Decision 6 builds it fresh in each run and
  checks the file it loads.
- **Platforms.** R is never compared bit for bit, so a platform's last bits can't fail a test by themselves; the
  Graph on the Pi is the check that counts.

## Review

Draft 1 (e500790a) went to a fresh reviewer agent that took no part in writing it. Verdict: approved with required
changes. Each, and what changed:

1. `np.add.reduceat` doesn't add left to right (from 3 or 4 terms up; I reproduced it), so R can't be bit for bit
   with V by summing left to right. R's sums are its own, held to a measured tolerance and the same Graph, as V was
   against P (decisions 2, 3, 4). Main's comment at `swarm/maps/partners.py:168` says the same wrong thing; it is
   fixed on this branch.
2. corpus_index is no cdylib-over-ctypes precedent. Said plainly, and the memory convention is named (decision 2).
3. One call for all agents against N's call per agent wasn't fair. R is now called per agent, as N is (decision 2).
4. N's bar had no reason. It is now 0.90, with the reason (decision 7).
5. No risks section. Added.
6. All agents' draws at once had no memory estimate. Gone with point 3; the layout's estimate is in decision 8.
7. The Pi's toolchain and CI. Checked and said (decision 9).
8. The shift of 1e9 was missing. Added (decision 4).
9. `ptr` monotonicity wasn't checked. Added, with its start and end (decisions 1, 4).
10. The library's hash was recorded, not verified. Now built in an isolated directory each run and checked
    (decision 6).

Its suggestion, that "bit for bit on every agent" covered only the agents of two runs with no band edge, is taken in
Why.

Draft 2 (4d960b3d) went back to the same reviewer, who checked each change against the files and approved it on
2026-12-06, with no new required changes. It found 0.90 for N better grounded than 0.85: N, like A, can't change
a number. It didn't recheck the Pi's rustc, which I checked over ssh.

## Not decided here

One call for all the agents, for N and R alike (it holds every agent's draw at once); a whole-graph numpy arm
(gathering every agent's candidates in one pass needs an agents-by-stations table, whose size grows with the
stations, or a sort-merge over all pairs); porting the draw (0.1956 of the build) or the similarities (0.2285); other
worlds' station counts (world.nested has 400 at both sizes measured on the Mac, 4,050 and 12,150 agents).
