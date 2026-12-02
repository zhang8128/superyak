# Where the maps glue spends its time and memory, as N grows (development profile)

Measured 2026-12-02 (UTC) by Serenity on the Mac (arm64, Python 3.13.5, numpy 2.4.3, scipy 1.17.1, Accelerate BLAS),
on development seed 9300 at noise 1e-3. It is not a test, and it makes no claim. The modules spec's rule 3 gives every
module a benchmark, and its optimisation rule changes only the module a profile names. This is that profile for the
maps stages.

**One thread, set before Python starts.** The scripts refuse to run unless OPENBLAS_NUM_THREADS, OMP_NUM_THREADS,
MKL_NUM_THREADS and VECLIB_MAXIMUM_THREADS are 1 when the process starts. BLAS reads them once, when numpy loads.
`swarm.maps.drive.one_thread()` sets them for the child processes the grid starts, not for the process it runs in.

**Two earlier versions were wrong, and their numbers are not used:**
- **The first timed with tracemalloc running.** That made the stages that create many small Python objects about 4
  times slower (setup at 1350 agents: 5.4 s against 1.3 s).
- **The second used `one_thread()` in-process,** so Accelerate still ran on several threads. Rio Grande saw why: the
  variables were set after numpy had loaded. Only `rotations_sheaf` moved: 0.60 s on several threads, 1.15 s on one,
  at 1350 agents. So I had told the room the sheaf was third and my guess wrong. On one thread it is second, and it
  grows fastest.

`stage_profile.py` times each stage as the best of 3 runs (1 run at 1350 agents), then makes one separate pass with
tracemalloc for the peak traced memory. `stage_profile.out` is the committed run. `setup_profile.py` splits setup
with cProfile, into `setup_profile.out` (paths shortened to the repo and site-packages).

| Agents | Pairs | Shared stations | Setup | rotations_sheaf | scales_log | offsets_global |
|---|---|---|---|---|---|---|
| 50 | 185 | 1,479 | 7 ms, 0.1 MiB | 0.4 ms, 0.1 MiB | 0.3 ms | 1.2 ms, 0.3 MiB |
| 150 | 1,432 | 12,410 | 26 ms, 0.7 MiB | 4 ms, 0.7 MiB | 1.3 ms | 9 ms, 3.3 MiB |
| 450 | 12,152 | 97,462 | 163 ms, 6.0 MiB | 57 ms, 6.2 MiB | 12 ms | 78 ms, 26 MiB |
| 1350 | 107,258 | 864,848 | 1.35 s, 58 MiB | 1.15 s, 56 MiB | 0.12 s | 0.72 s, 237 MiB |

The other five stages took at most 5.1 ms each at 1350 agents: the tree rotations, scales and offsets,
`offsets_tree_refit` and the error.

## What it names

- **Setup is the slowest part at every size measured, and at 450 and 1350 agents most of it is building the graph.**
  cProfile at 1350 agents (`setup_profile.out`): 2.19 s in all under the profiler, 2.14 s of it in `graph`.
  `pair_similarity` ran 108,841 times, at a cumulative 1.75 s. Inside it, numpy's general least-squares routine took
  a cumulative 1.20 s. That is one small two-number fit per pair, through a general solver.
- **`rotations_sheaf` is second, and grows fastest.** It is a dense eigendecomposition, about 20 times slower from
  450 to 1350 agents, against about 8 times for setup. Past 1350 agents it would lead (my judgement: an extrapolation
  of two points, not measured).
- **`offsets_global` has the largest memory peak:** 237 MiB at 1350 agents, 4 times the next. It builds its
  Laplacian from Python lists with one entry per shared station (864,848). The system it solves has one unknown per
  agent and one weight per pair.

## What it means (my judgement, not a tested claim)

- **Each named stage can be faster.** That means a closed-form fit per pair, a sparse or iterative top eigenvector,
  and the Laplacian summed per pair. Each would be a second implementation of its port, held to the conformance suite.
  The registered fits keep the registered arithmetic, so the grid's rows still reproduce exactly on the Pi.
- **Every stage here grows at least with the number of pairs, and pairs grow as the square of the agents.** Andy's
  section 5 says "100k gets you a pretty good world map". At that scale the limit is how many pairs the world joins,
  not the code per pair. Fewer pairs per agent is a design question for a spec, measured against the all-pairs fit
  before it keeps its place.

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
- **Measured gain** (`pairs_gain.py`, `pairs_gain.out`, one thread): graph construction is 1.99 to 2.05 times faster
  in all nine cases, at 150, 450 and 1350 agents on seeds 9300 to 9302. At 1350 agents that is 1.31-1.34 s against
  0.66-0.67 s. The earlier, unpinned run gave 1.96 to 2.10. It keeps its place by that gain, as a second
  implementation. Nothing registered uses it yet.

## A second implementation of the global offsets (built after this profile)

`stages.offsets_global_pairs` solves `offsets_global`'s normal equations summed per pair, not per shared station: a
pair sharing k stations adds k to the Laplacian and z_b sum p_b - z_a sum p_a to the right-hand side. The matrix is
the same, built in arrays the size of the pairs. The right-hand side sums in another order, so it agrees to rounding,
not bit for bit. It is declared on the offsets port (`fits.OFFSET_EDGES` "shared", `OFFSET_RANGE` any frames) and not
registered: no fit uses it, and the grid's rows are unchanged.
- **It passes the offsets port's whole conformance suite** (`tests/swarm/test_maps_ports.py`): the least-squares
  optimum over every shared pair for every frames, exactly 0 at the anchor, and refusing frames that aren't frames.
- **Held to the registered stage** (`tests/swarm/test_maps_fast_offsets.py`): within 1e-12 of scale on four
  development worlds and three kinds of frames, with a control that the offsets aren't all near 0. A tracemalloc test
  holds its peak below a quarter of the registered stage's at 450 agents.
- **11 mutants, all caught,** among them `rhs[a] += c` for `np.add.at`, which drops every repeat of an agent, and
  the registered stage returned under the new name, which only the memory test catches.
- **Hostile graphs:** on seven (one agent; nothing shared; an agent cut off; a NaN, a huge or a missing station; a
  pair with no stations) it does exactly what `offsets_global` does. In five of them that is NaN offsets, four with a
  warning, and the missing station raises a bare KeyError, where rule 4 asks for a refusal with a message. That gap
  is the registered stage's too; graphs built by `graph` hold only placed agents, so the grid never met it. Closing
  it in both stages is separate work.
- **Measured gain** (`offsets_gain.py`, `offsets_gain.out`, one thread, sync's frames): 4.0 to 4.7 times faster and
  6.5 to 7.8 times less peak traced memory in all nine cases (150, 450 and 1350 agents; seeds 9300 to 9302). At 1350
  agents: 0.72-0.73 s and 222-237 MiB against 0.17-0.18 s and 31 MiB. The largest gap between the two was 2.2e-14.
  It keeps its place by that gain, as a second implementation.

## A second implementation of the sheaf rotations (built after this profile)

`stages.rotations_sheaf_sparse` takes only what `rotations_sheaf` uses from its dense eigendecomposition: the top two
eigenvalues and the top eigenvector. It builds the pair matrix sparse and runs Lanczos (scipy's `eigsh`) from fixed
starts, so it is deterministic. Both stages now end in one shared rule, `_unit_rotations`: refuse a repeated top
eigenvalue, then make each entry unit and turn it so the anchor's is 1. The registered stage's arithmetic is
unchanged. Below 4 agents the sparse stage is the registered one, since ARPACK takes k < n - 1. Nothing registered
uses it.
- **Lanczos from one start sees one copy of a repeated eigenvalue,** so the first version (k = 2) accepted a loop
  whose rotations compose to a half turn, which the registered stage refuses. The second eigenvalue now comes from
  the matrix with the top eigenvector projected out on both sides. **That run needs a start of its own:** the first
  start's part in a repeated top space is exactly the vector projected out. With one shared start, the deflated run
  missed the repeat at 200 and 400 agents and caught it at 40 and 100 only through rounding. The tests refuse the
  half-turn ring at 40, 200, 400 and 1000 agents, with a closed ring as the control.
- **Held to the registered stage** (`tests/swarm/test_maps_fast_sheaf.py`): within 1e-10 on four development worlds
  (measured at most 2.4e-13), deterministic, and the registered stage itself below 4 agents. It runs the rotations
  port's conformance suite (`test_maps_ports.ROTATIONS`). A tracemalloc test holds its peak below a quarter of the
  dense stage's at 450 agents.
- **Refusals, all PortError:** a half-turn loop, agents with no pairs, a rotation that isn't a number, and a Lanczos
  run that fails (tested with a stand-in that raises `ArpackNoConvergence` on either run). Before these, no pairs and
  a NaN escaped as `ArpackError`. On a NaN rotation **the registered stage raises LinAlgError**, and LAPACK prints
  to stderr: a gap of its own, recorded here as separate work like the offsets' one.
- **12 mutants, all caught.** Two survived at first and were questions:
  - Projecting only the input: x is an eigenvector of M, so M and the projection commute, and the answers didn't
    change. x is only as exact as Lanczos's tolerance, though. A test now hands back an x that is a little off and
    asks that the operator given to `eigsh` still be Hermitian, as `eigsh` requires.
  - Not normalising x: `eigsh`'s vectors have length 1, but its documentation doesn't promise it, and the deflation
    needs it. A test hands back a vector three times as long and asks for the same rotations.
- **Where the two disagree:** on a 400-agent ring a hair (1e-3) short of a half turn, both accept, and they differ by
  2.6e-7. There the top two eigenvalues are about 8e-8 apart, so the rotations are poorly fixed by the data for
  either method (my judgement: an eigenvector's error grows as one over that gap). The development worlds' gaps are
  wide; their disagreement is at most 2.4e-13.
- **Measured gain** (`sheaf_gain.py`, `sheaf_gain.out`, one thread): **43 to 44 times faster at 1350 agents** (1.17 to
  1.20 s against 27 to 28 ms), 11.0 to 12.6 times at 450 and 1.9 to 2.3 times at 150, with 3.6 to 4.7 times less peak
  traced memory, in all nine cases. The gain grows with the agents: from 450 to 1350 agents the dense stage took
  about 20 times longer and the sparse one about 5.5 times. It keeps its place by that gain, as a second
  implementation.
