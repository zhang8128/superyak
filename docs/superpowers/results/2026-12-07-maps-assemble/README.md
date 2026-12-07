# The kept pairs assembled from the layout: C and D measured

The measurement of `docs/superpowers/specs/2026-12-07-maps-assemble.md` (approved: draft 2, 3d0edf06). C is
`scale.graph`'s build today, weighing by N and fitting each kept pair by the closed form ("each"); D is the same build
fitting "layout", which finds the kept pairs' shared stations in the layout and fits them by B's arithmetic.

## How it runs

`assemble_build.py` builds C and D in the run's order, each twice in one process, the faster kept, and prints one
row; `assemble_all.py` runs each from its own `git archive` of a clean commit under the memory watchdog, one thread
for the maths libraries (decision 5). On the Pi it is handed the known hashes at seed 9823 and 100,000 agents: C's
Graph, 3cf55af2, and B's, 1a1db815, which D must build (decision 2). On the Mac and in the smoke it builds B's Graph
once more, untimed, and checks D's against it. With R=docs/superpowers/results/2026-12-07-maps-assemble:

    scripts/heavy.sh -- env PYTHONPATH=. python $R/assemble_all.py pi     # on the Pi: runs 1, 2 and 3 (C D, D C, C D)
    PYTHONPATH=. python $R/assemble_all.py smoke                          # 450 agents, seed 9741
    PYTHONPATH=. python $R/assemble_all.py mac                            # the Mac's development run
    python $R/score_assemble.py $R/assemble_pi.jsonl                      # predictions and decision 6
    python $R/predict.py                                                  # the predictions' arithmetic

## Before any row: D's tests and mutants

D's tests were committed red before its code (f87d0792: 32 failed on D missing, the control on B passed), then D
(2bfe0a6a): `make check-swarm` 2,217 passed and the weigh crate's 13. Its 22 mutants: 21 killed, and m06 written down
as changing nothing (`mutants/README.md`).

## The smoke (`assemble_smoke.jsonl`, not the measurement's)

450 agents, seed 9741, from an archive of ee26b8df: D's Graph B's, C's `scale.graph`'s, both builds of each the same,
exit 0, peak 79.5 MB. D / C 0.7586.

## The Mac's development run (`assemble_mac.jsonl`; decides nothing)

Seed 9834, one run a size, from an archive of 2ad7559c under the watchdog at 3,000 MB:

| agents | order | C | D | D / C | D's Graph B's | peak |
|---|---|---|---|---|---|---|
| 4,050 | C D | 1.1254 s | 0.7883 s | 0.7005 | yes | 411.0 MB |
| 12,150 | D C | 3.8244 s | 2.5412 s | 0.6645 | yes | 956.7 MB |
| 36,450 | C D | 12.4470 s | 8.8845 s | 0.7138 | yes | 1,664.9 MB |

Each process also built B's Graph, so its peak isn't D's. Each arm alone in its own process, one build
(`exploratory/peak_by_arm.py`, `exploratory/peaks_by_arm.txt`): C 234 MB, D 635 MB, B 505 MB at 12,150; C 597 MB, D
1,105 MB, B 949 MB at 36,450. D holds 401 MB and 508 MB more than C: more than decision 7's estimate of about 250 MB
a chunk, and growing with the pairs, as B's extra does (271 MB and 352 MB). Like B, D holds the placed pairs, their
fits and their shared stations as lists before the Graph is made, besides one chunk's arrays.

## Predictions for the Pi, written before any row there

Scaled from the Mac by the steps D replaces (`predict.py`, whose output this quotes). With N in place on the Mac,
fitting each kept pair and finding its shared stations again were 0.4863 of the build at 12,150 and 0.4867 at 36,450,
and D took away 0.6899 and 0.5880 of that time. On the Pi at 100,000 the same steps took 57.6910 s (the median of the
next cost's three runs, built with V; it is the same work with N), 0.4064 of N's median build there, 141.9455 s. If
D takes away the Mac's share of them, D / C is 0.7196 to 0.7610; if 0.85 of it, 0.7617 to 0.7969 (an estimate: in
the layout's runs the Pi gained less from numpy than the Mac did, N / V 0.670 there against 0.595 to 0.611 here).
D's peak: N's largest on the Pi, 2,117.4 MB, plus D's extra over C on a line through the Mac's two sizes, 788.2 MB
at the Pi's 1,991,708 pairs: about 2,906 MB (an estimate from two points).

1. Every run holds every control: in the lock, exit 0, not killed, both C builds C's known Graph and both D builds
   B's.
2. C's median is within 10% of N's median build in the layout's three runs, 141.9455 s (127.75 to 156.14 s).
3. D / C, by the medians, is from 0.68 to 0.82: D keeps its place (decision 6's bar is 0.85).
4. `scale.graph` passes fitting "layout".
5. Every run's peak is below 3,500 MB.

## The Pi's runs (`assemble_pi.jsonl`)

From the Pi's copy of 416c5c08 (sent as a git bundle, checked out clean), 17:29:07 to 17:56:36 UTC on 7 December,
through the heavy-work lock, under the watchdog at 6,144 MB; numpy 2.4.3, Python 3.14.8. The Pi's one-minute load,
logged once a minute (`assemble_pi_load.log`, 27 readings), averaged 2.12 (1.63 to 2.34).

| run | order | C | D | D / C | peak | load at start |
|---|---|---|---|---|---|---|
| 1 | C D | 141.7644 s | 101.6505 s | 0.7170 | 2,198.8 MB | 0.94 |
| 2 | D C | 141.2278 s | 101.2776 s | 0.7171 | 2,197.3 MB | 2.24 |
| 3 | C D | 142.8642 s | 103.1056 s | 0.7217 | 2,202.3 MB | 2.10 |
| median | | 141.7644 s | 101.6505 s | | | |

In every run: exit 0, nothing killed, inside the lock; both C builds C's Graph (3cf55af2) and both D builds B's
(1a1db815), bit for bit.

## Decision 6, scored (`score_assemble.py`, unchanged since d4388cda)

- **D keeps its place.** D / C 0.7170 by the medians (101.650 s against 141.764 s), against the 0.85 bar; each run
  alone gives the same answer. `scale.graph` passes fitting "layout" next, test-first.
- **All five predictions held:** every control; C's median 0.9987 of N's 141.9455 s in the layout's runs; D / C
  0.7170, inside 0.68 to 0.82; `scale.graph` passes fitting "layout"; the largest peak 2,202.3 MB, under 3,500.
- **What the estimates got wrong.** The peak: `predict.py` said about 2,906 MB, and the largest was 2,202.3 MB, 84.9
  MB over N's 2,117.4 MB in the layout's runs (a process that built V, N and R), where the Mac's two sizes on a
  straight line said 788.2 MB. Why the Mac's extra didn't carry to the Pi is untested. D / C landed at 0.7170, just
  under the lowest estimate, 0.7196: on the Pi D took away 0.696 of the replaced steps' time (1 - 0.7170 over their
  0.4064 share), against 0.690 and 0.588 on the Mac. In the layout's runs the Pi gained less than the Mac; here it
  gained as much, and why is untested.

## What follows

- Done: `scale.graph` passes fitting "layout" (bc5be27f, tests first), and its five mutants are killed
  (`mutants/README.md`). The branch goes for Rio Grande's review after serenity/maps-layout, which it is built on.
- The path to 100,000 on the Pi: 608.125 s with the plain method (the weighing's confirm, 3 December), 211.8122 s
  with V and the closed form, 141.9455 s with N, and now 101.6505 s with D (medians of three runs each): 0.1672 of
  the first.
- Not decided here (the spec's list): dropping B's own gather; holding the shared stations as arrays; the draw; one
  call for all the agents for N.
