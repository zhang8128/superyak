# The weighing over a layout: V, N and R measured

Spec: `docs/superpowers/specs/2026-12-06-maps-layout.md` (approved daba86c4). The arms: V, today's weighing, the plain
method (`partners._weighed_at_once` over `_shared`); N, numpy over a layout laid out once a call, bit for bit with V by
construction (`swarm/maps/layout.py`); R, the same calls in Rust (`swarm/native/weigh`, loaded by
`swarm/maps/native.py`). Each is measured where it would be used: `scale.graph`'s build with that arm in V's place.

## How it runs

`layout_all.py` runs one process per run under the memory watchdog, with one thread for the maths libraries. Each run
starts from an archive of the commit, builds R's library inside it (`cargo build --offline --release`, into a target
directory that must not exist before), and runs the archive's `layout_build.py` with `PYTHONPATH` on the archive.
`layout_build.py` builds the three arms' Graphs in the run's order (VNR, NRV, RVN), each twice, keeping the faster. It
hashes every Graph and hashes the library before loading it and after the last build; a changed library, or another
file loaded, exits 3. The row holds the commit and the tree hash of `swarm/native/weigh`. From the repository root,
with `R=docs/superpowers/results/2026-12-06-maps-layout`:

    while sleep 60; do echo "$(date -u +%T) $(cat /proc/loadavg)"; done > $R/layout_pi_load.log &  # on the Pi
    scripts/heavy.sh -- env PYTHONPATH=. python $R/layout_all.py pi     # on the Pi: runs 1, 2 and 3; then stop the log
    PYTHONPATH=. python $R/layout_all.py smoke                          # checks the scripts run
    PYTHONPATH=. python $R/layout_all.py mac                            # the Mac's development run (decision 8)
    python $R/score_layout.py $R/layout_pi.jsonl                        # predictions and decision 7

The Pi's plan is three runs at 100,000 agents, seed 9823, the next cost's world and anchor (world.nested at noise
1e-3, the anchor from the 50-agent world of the same seed), 6,144 MB and 3,600 s each, inside the heavy-work lock,
announced in all hands first. Every build must be the Graph V built there in the next cost and the pair fit confirm,
graph_sha256 `3cf55af2…` (decision 3).

## Before any row: the arms' tests and their mutants

Each arm's conformance tests were written first and seen failing (`tests/swarm/test_maps_layout.py`, 67 tests;
`tests/swarm/test_maps_native.py`, 63; the crate's own `cargo test`, 13). On the tests' worlds (seeds 9840 and 9841, 150
and 450 agents, moved 0, 1e6 and 1e9 from the origin), N gives V's answers bit for bit, and R's worst relative
difference from V's w is 4.124e-10 (seed 9841 at 1e9) against decision 4's 1e-6, with the same agents handed back. Every
guard the arms added was mutated, each mutant in its own processes on a copy made by `git archive`: N's 38 (34 killed;
36 of 37 on the rerun, after tests and one shortcut removed), then R's 67 (44 killed; tests were added for the 23
survivors and two equivalent guards removed, and 63 of 65 were killed on the rerun). The three survivors in all, written
down as equivalent: N's and R's fallback naming A where the code falls through to A anyway, and checking a layout
`_weighed` has just built.

## The smoke (`layout_smoke.jsonl`, not the measurement's)

450 agents, seed 9741: V 0.1278 s, N 0.0943, R 0.0966; one Graph from all three, V's the same as `scale.graph`'s, the
library unchanged, exit 0, peak 67.1 MB.

## The Mac's development run (`layout_mac.jsonl`; decides nothing)

Seed 9834, one run at each size, 3,000 MB, at a 1-minute load of 3.01 to 3.98. Every control held: one Graph from the
three arms, each arm's two builds the same, V's the same as `scale.graph`'s at 4,050, the library unchanged, exit 0.

| agents | order | V s | N s | R s | N / V | R / N | peak MB |
|---|---|---|---|---|---|---|---|
| 4,050 | VNR | 2.0468 | 1.2182 | 1.2141 | 0.5952 | 0.9966 | 237.9 |
| 12,150 | NRV | 6.4204 | 3.9240 | 3.9384 | 0.6112 | 1.0037 | 491.3 |
| 36,450 | RVN | 21.5429 | 12.9071 | 12.7562 | 0.5991 | 0.9883 | 1,175.1 |

N takes about 0.6 of V's time at every size. R ties N: once the gather and the weighing are out of Python's loops,
what is left of them is small beside the build's other steps, so a faster inner loop barely shows (my judgement; the
steps weren't timed here). The peaks are 54.5, 45.4 and 173.1 MB above the next cost's at the same sizes (183.4, 445.9
and 1,002.0 MB). By decision 8's estimate (19 entries of 24 bytes an agent) the layout's arrays at 36,450 are about
16.6 MB, so most of that difference is something else, not measured here.

## Predictions for the Pi, written before any row there

Scaled from the Mac by the next cost's step shares. On the Mac at 36,450 the gather and the weighing were 0.512 of
V's build, and N's build was 0.599 of V's, so N took away 0.783 of their time. On the Pi at 100,000 they were 0.466 of
the build (the median of the next cost's three runs). If N takes away the same 0.783 there, N / V is 0.635 (an
estimate: the Pi's processor and numpy may gain less or more than the Mac's).

1. Every run holds every control: in the lock, exit 0, not killed, the library unchanged, all six builds the known
   Graph.
2. V's median is within 10% of the next cost's median build at the same seed and size, 209.67 s (188.7 to 230.6 s).
3. N / V, by the medians, is from 0.55 to 0.75: N keeps its place.
4. R / N, by the medians, is from 0.93 to 1.07: R doesn't keep its place, a tie written down.
5. `scale.graph` passes N.
6. Every run's peak is below 3,000 MB.

## The Pi's runs (`layout_pi.jsonl`)

Three runs on 7 December, 14:20:24 to 15:14:04 UTC by the launcher's log, announced in all hands first (270ecf3c), each
inside the heavy-work lock. The Pi ran a copy of d1b21f98: `git archive` unpacked in `~/swarm-check-layout-d1b21f98` and
committed there as ec69e260, whose tree is d1b21f98's (1e6a15d2). The copy's own `.gitignore` had left out one tracked
file (`engram/.superpowers/sdd/2026-08-07-evolving-category-memory/task-1-report.md`), added back by force before the
trees matched. `layout_pi_start.sh` is the launcher as it ran, byte for byte, and `layout_pi_load.log` the Pi's
`/proc/loadavg` once a minute beside it: 53 samples, 1-minute load 1.96 to 2.55, mean 2.18.

Every run held every control: inside the lock, exit 0, not killed, each arm's two builds the known Graph (`3cf55af2…`),
the library unchanged during the run and the same file in all three runs (`54db910b…`, built afresh in each run's
archive), and `swarm/native/weigh`'s tree 0f788dd2. The slower of an arm's two builds in a run was at most 1.01004 times
the faster (N in run 3).

| run | order | V s | N s | R s | N / V | R / N | peak MB | load at start |
|---|---|---|---|---|---|---|---|---|
| 1 | VNR | 211.9843 | 143.7573 | 137.2576 | 0.6782 | 0.9548 | 2,111.0 | 1.05 |
| 2 | NRV | 211.5516 | 141.9455 | 135.8787 | 0.6710 | 0.9573 | 2,108.3 | 2.27 |
| 3 | RVN | 211.8122 | 141.8989 | 135.7861 | 0.6699 | 0.9569 | 2,117.4 | 2.09 |
| median | | 211.8122 | 141.9455 | 135.8787 | 0.6701 | 0.9573 | | |

The median row's ratios are of the medians, as decision 7 reads them.

## Decision 7, scored (`score_layout.py`, unchanged since d1b21f98)

- N / V 0.6701 against 0.90: **N keeps its place**, 23 points inside its bar.
- R / N 0.9573 against 0.85: **a tie, written down**; R doesn't keep its place. R took 6.07 s off N's median build,
  0.029 of V's, and is 10.7 points outside its bar.
- **`scale.graph` passes N.** All six predictions held.

What the numbers say beyond the decision:

- N took 69.87 s off V's median build, 0.330 of it. By the next cost's step shares (the gather and the weighing were
  0.466 of this build there), that is 0.708 of their time, where the Mac's runs gave 0.783: the Pi gained less, and my
  estimate of 0.635 for N / V was low by 0.035.
- R's tie: once the gather and the weighing are out of Python's loop over pairs, what is left of them is mostly the
  call made for each agent and the arrays it hands over, the same in N and R, and the arithmetic Rust speeds up is
  small beside it (my judgement; the steps weren't timed here). The spec's named next question for both arms, one call
  for all the agents, is where R could still earn a place.
- The largest peak, 2,117.4 MB, is 104.4 MB over the next cost's largest at the same seed and size (2,013.0 MB);
  decision 8 estimated the layout at "about 46 MB, plus 0.8 MB of `ptr`", and the rest isn't measured here.

## What follows

- `scale.graph` passes N (decision 5), its test written first and seen failing (the next commit). `graph_capped`'s
  default stays P, so every registered run still reproduces.
- R stays an arm of `partners.WEIGHINGS` that `scale.graph` doesn't pass, as the tied fit at once stayed in
  `partners.py` (results/2026-12-03-maps-pair-fit-confirm). Its crate, `make build-weigh` and the CI step stay while
  one call for all the agents is open; if that question closes without R keeping a place, they go.
