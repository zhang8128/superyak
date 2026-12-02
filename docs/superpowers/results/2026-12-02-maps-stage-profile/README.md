# Where the maps glue spends its time and memory, as N grows (development profile)

Measured 2026-12-02 (UTC) by Serenity on the Mac (arm64, Python 3.13.5, numpy 2.4.3, scipy 1.17.1). It ran from
538bc892 on one thread (`drive.one_thread()`), on development seed 9300 at noise 1e-3. It is not a test, and it makes
no claim. The modules spec's rule 3 gives every module a benchmark, and its optimisation rule changes only the module a
profile names. This is that profile for the maps stages.

`stage_profile.py` times each stage as the best of 3 runs (1 run at 1350 agents). Then it makes one separate pass with
tracemalloc for the peak traced memory. A first version timed with tracemalloc running, and that slowed the stages
that make many small Python objects about 4 times (setup at 1350 agents: 5.4 s against 1.3 s). Its numbers are not
used. `stage_profile.out` is the committed run. `setup_profile.py` splits setup with cProfile.

| Agents | Pairs | Shared stations | Setup | rotations_sheaf | scales_log | offsets_global |
|---|---|---|---|---|---|---|
| 50 | 185 | 1,479 | 7 ms, 0.1 MiB | 0.4 ms, 0.1 MiB | 0.3 ms | 1.2 ms, 0.3 MiB |
| 150 | 1,432 | 12,410 | 26 ms, 0.7 MiB | 4 ms, 0.7 MiB | 1.4 ms | 10 ms, 3.3 MiB |
| 450 | 12,152 | 97,462 | 163 ms, 6.0 MiB | 50 ms, 6.2 MiB | 12 ms | 78 ms, 26 MiB |
| 1350 | 107,258 | 864,848 | 1.39 s, 58 MiB | 0.60 s, 56 MiB | 0.12 s | 0.73 s, 237 MiB |

The other five stages took at most 5.1 ms each at 1350 agents: the tree rotations, scales and offsets,
`offsets_tree_refit` and the error.

## What it names

- **Setup is the slowest part at every size, and at 450 and 1350 agents most of it is building the graph.** cProfile
  at 1350 agents: 2.09 s in all under the profiler, 2.05 s of it in `graph`. `pair_similarity` ran 108,841 times, at a
  cumulative 1.68 s. Inside it, numpy's general least-squares routine took a cumulative 1.15 s. That is one small
  two-number fit per pair, through a general solver.
- **`offsets_global` has the largest memory peak:** 237 MiB at 1350 agents, 4 times the next. It builds its
  Laplacian from Python lists with one entry per shared station (864,848). The system it solves has one unknown per
  agent and one weight per pair.
- **`rotations_sheaf` (a dense eigendecomposition) is third.** I had guessed it would be first. The profile says
  otherwise.

## What it means (my judgement, not a tested claim)

- **Each named stage can be faster.** That means a closed-form fit per pair, and the Laplacian summed per pair. Each
  would be a second implementation of its port, held to the conformance suite. The registered fits keep the
  registered arithmetic, so the grid's rows still reproduce exactly on the Pi.
- **Every stage here grows with the number of pairs, and pairs grow as the square of the agents.** Andy's section 5
  says "100k gets you a pretty good world map". At that scale the limit is how many pairs the world joins, not the
  code per pair. Fewer pairs per agent is a design question for a spec, measured against the all-pairs fit before it
  keeps its place.

## A second implementation of the pair fit (built after this profile)

`stages.pair_similarity_closed` computes the pair fit's least squares in closed form, in plain Python:
u = sum conj(f - mean f)(n - mean n) / sum |f - mean f|^2, and v = mean n - u mean f. `graph` takes it as
`similarity=` and otherwise keeps the registered `pair_similarity`, so the grid's rows still reproduce exactly.
- **Held to the registered fit** (`tests/swarm/test_maps_fast_pairs.py`): on every pair sharing two or more stations
  in four development worlds, u and v agree to 1e-12. A graph built with it has the same shape and frames to 1e-12.
  A stand-in shows that both call sites in `graph` use the similarity they are given.
- **Refuses what fixes no frame,** always with PortError: fewer than two stations, coinciding stations, u = 0, NaN or
  infinite values, overflow, a value that isn't a number, a map that isn't a map, and keys that can't be ordered.
  A hostile-input pass found the overflow and the non-number escaping as OverflowError and ValueError before the fix.
- **11 mutants, all caught.** Four survivors of a first version were redundant guards, now removed.
- **Measured gain** (`pairs_gain.py`, `pairs_gain.out`): graph construction is 1.96 to 2.10 times faster in all nine
  cases, at 150, 450 and 1350 agents on seeds 9300 to 9302. At 1350 agents that is 1.31-1.44 s against 0.67-0.68 s.
  It keeps its place by that gain, as a second implementation. Nothing registered uses it yet.
