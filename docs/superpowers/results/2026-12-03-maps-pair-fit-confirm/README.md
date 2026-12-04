# The pair fit's confirm on the Pi

The spec (`docs/superpowers/specs/2026-12-03-maps-pair-fit.md`), "Measured before it keeps its place", item 2: the
arms the development run didn't rule out, at 100,000 agents, seed 9823, three runs with the arms' order turned each
run, on the Pi, through the heavy-work lock, announced in all hands before it starts. Decision 8 reads its rows. This
README, its predictions, its runner and its scorer are committed before the run (Serenity).

**The arms:** L (`st.pair_similarity`, least squares per pair: the build as it stands), C (`st.pair_similarity_closed`
per pair) and B (C's tree, the kept pairs fitted at once in chunks of 65,536). Each is `graph_capped` at k = 20, m =
4, weighing V, as `scale.graph` builds it. The development run ruled none out (`../2026-12-03-maps-pair-fit-dev/`):
every C and B row passed, and at 12,150 agents C / L was 0.8244 and 0.8270 and B / C 0.8283 and 0.8212.

## The rows

`pair_fit_confirm_all.py pi` makes three runs: run 1 in the order L C B, run 2 C B L, run 3 B L C, so a drift in the
Pi's speed falls on each arm alike. Each arm is one process, `pair_fit_confirm_build.py`, under the memory watchdog
(6,144 MB, 3,600 s), with one thread for the maths libraries. It uses the development run's own `build`, so the arms
are the same code. Each process:
- builds the Graph twice, keeps the faster as `graph_s`, and checks the two builds' hashes agree;
- reports the pairs kept and the mean number of stations they share (the spec's risk "more stations per pair");
- for B, counts the chunks that fell back to C, untimed, as the development run did;
- writes a dump to a temporary directory: a hash of the Graph's structure (agents, anchor and shared), and the (a, b)
  and (u, v) of its pairs and its tree as arrays.

After a run's three arms, `pair_fit_confirm_compare.py`, its own process, applies the pass condition (decision 6) to
the dumps. C and B must have L's structure exactly and the same (a, b) in the same order, and each u and v must be
within 1e-12 max(1, |x_L|) of L's. B is also compared with C. The run's dumps are removed once the compare exits 0.

**Why dumps and a separate compare:** the development run built the reference Graphs inside each arm's process, which
at 100,000 would mean up to four builds and several Graphs at once in one process. Dumped, each process holds one
arm's two builds, as the weighing's confirm did, and the pass condition is still checked in every run.

**What the smoke run showed** (`pair_fit_confirm_all.py smoke`: seed 9703, 450 agents, all three runs; its rows are
not kept): every process exited 0, and every run's compare passed C and B.
- **Control by a known case:** the compare gave C vs L 3.095916426041598e-14 and B vs L 3.095916426041598e-14, the
  development run's in-process values for the same seed and size to the last digit. It gave B vs C
  1.1322097734007353e-15 against the development run's 1.1322097734007351e-15, one unit in the last place. My
  reading, untested: numpy's complex magnitude rounds differently from Python's `abs`. That can't move a 1e-12 test.
- **Negative control:** fed made-up dumps, the compare failed a u off by 2e-12, a swapped pair, a changed structure
  hash, and a tree value off by 3e-12, and passed a u off by 0.5e-12.
- **The scorer:** on altered copies of the smoke rows it decided each branch as decision 8 says: C failing the pass
  condition in one run, B too slow (a tie, C stays), and C too slow (a tie, L stays, and B judged against L).
- A second smoke after wrapping two long lines matched the first in every field that doesn't depend on time,
  including all 9 Graph hashes.

## What decides

Decision 8, by each arm's median `graph_s` over the three runs, with the pass condition in every run:
- **C** replaces L in `scale.graph` if C / L is at most 0.90 (at least 10% faster).
- **B** replaces C if B / C is at most 0.85 (at least 15% faster), or B / L if C doesn't keep its place.
- Anything less is a tie, written down, and the plainer arm stays.
- An arm that fails the pass condition in any run fails, whatever its time.

Three runs always, with no re-run band (the spec: "the last two measures both needed them").

## Predictions

Written after 23:56:42 UTC on 2026-12-03 (a printed clock), before any row of this confirm. The reference time is
the weighing confirm's V at 100,000 on the Pi, 258.060 s by the median of three runs (seed 9813). That build is L's
code path exactly: the same weighing, the default similarity and today's per-pair loop.

1. Every row's two builds agree. Every arm places all 100,000 agents and keeps the same number of pairs in every run,
   and C and B pass against L in every run.
2. None of B's chunks fall back, in any run.
3. L's `graph_s` is within 10% of 258.060 s in every run.
4. C / L by the medians is between 0.78 and 0.88, so C keeps its place. My point estimate is 0.83: the spec's 0.828,
   from the Pi's measured share of the similarities, and the Mac's 0.824 and 0.827.
5. B / C by the medians is between 0.70 and 0.85, so B keeps its place. My point estimate is 0.78: the Mac's 0.82 to
   0.83 times 0.91, the change in the weighing's numpy arm from the Mac to the Pi (V / A 0.53 on the Mac, 0.48 on the
   Pi). That rests on one analog, my judgement. The band includes the Mac's own values.
6. Each arm's slowest build of the three runs is within 3% of its fastest. (The weighing's confirm moved 1.1% to 1.4%
   over its three runs.)
7. No process is killed or fails. Every build process peaks under 3,500 MB, and every compare under 1,500 MB. The
   weighing confirm's V process peaked at 2,156.8 MB at 100,000 (its run 1). At 12,150, B's development row peaked
   1.23 times L's (777.1 MB against 633.9 MB), and 1.23 times 2,156.8 MB is about 2,650 MB.

Reported, not predicted: the mean stations per kept pair (14.87 at 12,150, from the spec), the pairs, and the Pi's
load.

My estimate of its length: L about 258 s a build (the weighing confirm's), and C about 214 s and B about 167 s if the
predictions' point estimates hold. A run is two builds of each arm plus the worlds, about 25 minutes, so the whole
confirm is about 75 minutes inside the lock.

## Results

Run on the Pi from 23:59:41 UTC on 2026-12-03 to 01:11:45 UTC on 2026-12-04, exit 0, inside the heavy-work lock
(every row `locked: true`), announced in all hands first (bbf52b11), in a check copy of 76f8a2ee. Its 12 rows are
`pair_fit_confirm_pi.jsonl`, and the Pi's `/proc/loadavg` once a minute is `pair_fit_confirm_pi_load.log` (73
samples); both were copied back and have the same sha256 on the Pi and the Mac. The whole confirm took 72 minutes,
against my estimate of 75.

| Run (order) | L `graph_s` | C `graph_s` | B `graph_s` | C / L | B / C |
|---|---|---|---|---|---|
| 1 (L C B) | 253.2817 | 209.3905 | 177.3088 | 0.8267 | 0.8468 |
| 2 (C B L) | 257.4620 | 205.6207 | 178.0902 | 0.7986 | 0.8661 |
| 3 (B L C) | 251.5003 | 208.4745 | 175.4994 | 0.8289 | 0.8418 |
| **Median** | **253.2817** | **208.4745** | **177.3088** | **0.8231** | **0.8505** |

The scorer, `score_confirm.py` as committed before the run, printed (its first line wrapped here at "C and B"):

    1. HELD: every build agrees with itself and places 100000, pairs [1991708],
       C and B pass against L in every run (worst 1.31e-13)
    2. HELD: B's chunks fallen back by run: [0, 0, 0] of 31
    3. HELD: L's builds [253.2817, 257.462, 251.5003] s against 258.06 s: [0.9815, 0.9977, 0.9746]
    4. HELD: C / L by the medians is 0.8231
    5. FAILED: B / C by the medians is 0.8505
    6. HELD: each arm's slowest of three over its fastest: L 1.0237, C 1.0183, B 1.0148
    7. HELD: largest build peak 2439.6 MB, largest compare peak 412.5 MB, killed or failed 0
    REPORTED: mean stations per kept pair [14.878]
    DECISION 8: medians: L 253.282 s, C 208.475 s, B 177.309 s
    DECISION 8: C / L 0.8231: C keeps its place
    DECISION 8: B / C 0.8505: a tie, written down; C stays

**Decision 8.** C keeps its place: by the medians it builds the same Graph in 0.8231 of L's time, under the 0.90
bar, and it passed the pass condition in all three runs (worst 1.31e-13 against L, and B against C 1.78e-15, the same
in each run, as each run built the same seed). B is a tie, written down, and C stays. B / C by the medians is 0.8505,
0.0005 over the 0.85 bar: to keep its place B needed C's median at 208.599 s or more, and it was 208.4745 s. Run by
run B / C was 0.8468, 0.8661 and 0.8418, two under the bar and one over. The rule is each arm's median over three runs
with no re-run band, so the medians decide it, and the tie stands. (B / L by the medians is 0.7000, but with C keeping
its place the spec compares B with C.)

**Predictions: 6 of 7 held.** Prediction 5 failed. I put B / C between 0.70 and 0.85 with a point estimate of 0.78,
from one analog: the weighing's numpy arm gained from the Mac to the Pi. Here B / C came out higher than on the Mac
(0.8283 and 0.8212 at 12,150 agents), not lower, so the analog didn't carry. The machine and the size changed
together, so which of them moved it is untested. L stayed within 2.6% of the weighing confirm's 258.060 s (0.9746 to
0.9977). B peaked at 1.136 times L's memory (2,439.6 MB against 2,146.7 MB), under the 1.23 the development run
suggested.

**The Pi's load.** The one-minute load was between 1.47 and 2.75 (median 2.18), where one single-threaded build
accounts for about 1. It was 1.47 at the first sample, before any build. A minute after the run, `top` showed the
CPU 98.5% idle at a load of 1.35, and a kernel worker (`kworker/0:1`, events) was in uninterruptible sleep in two of
three samples; such a task counts in the load without using a core. My reading, untested during the run itself: no
other job held a core. The orders turned each run, and each arm's three builds were within 2.4% of each other.

**What changes:** `scale.graph` passes `similarity=st.pair_similarity_closed` (decision 9), and the graph at 100,000
goes from 253.3 s to 208.5 s by these medians. B's fit at once stays out.

## After it

If C keeps its place, `scale.graph` passes `similarity=st.pair_similarity_closed`; if B keeps its place too, it also
passes `fitting="at_once"` (decision 9: `graph_capped`'s defaults stay L, so every registered run keeps its code).
Then the next cost is measured again at 100,000 on the Pi with the arm that kept its place.

## Running it

On the Pi, in a fresh check copy of this branch's head (an archive, then `git init`, as the grid test's HEAD control
needs), announced in all hands first, with the Pi's `/proc/loadavg` logged each minute beside it:

    R=docs/superpowers/results/2026-12-03-maps-pair-fit-confirm
    scripts/heavy.sh -- env PYTHONPATH=. python $R/pair_fit_confirm_all.py pi
    python $R/score_confirm.py $R/pair_fit_confirm_pi.jsonl

Rows go to `pair_fit_confirm_pi.jsonl`, appended.
