# The capped graph's pair fits: the kept pairs fitted at once

Draft 1, 2026-12-03 (UTC), by Serenity, on `serenity/maps-pair-fit` (from `serenity/maps-weigh-direct` at 1cf31316,
one docs commit on main 78239284). For a fresh reviewer, which approves in Andy's place (station law, section 3);
Andy can veto it.

## Why

Andy, timeloop section 5: "100k gets you a pretty good world map". The weighing's direct measure decided that the
weighing stays in Python, and named the next cost: the kept pairs' similarities, 0.3519 of V's build at 100,000 on
the Pi by the median of three runs (`../results/2026-12-03-maps-weigh-direct/`). That is about 91.6 s of a 260.4 s
build. `partners.graph_capped` fits each kept pair with `st.pair_similarity`, one `np.linalg.lstsq` call per pair:
1,990,102 calls there.

An exploratory look on the Mac (`../results/2026-12-03-maps-pair-fit-ceiling/`, not registered, one run per size,
seed 9813, scale.graph's graph) measured what this spec rests on. At 12,150 agents:

| The kept pairs' fits (235,125 pairs) | Seconds | Against lstsq |
|---|---|---|
| lstsq per pair, as registered (0.3628 of the 7.485 s build) | 2.716 | 1 |
| the closed form per pair, `st.pair_similarity_closed` | 1.451 | 1.87 times faster |
| the closed form's formula at once, positions gathered by a list comprehension | 0.635 | 4.28 times faster |
| at once, gathered by `itemgetter` into `np.fromiter` | 0.187 | 14.59 times faster |

The tree's 12,149 lstsq calls, which `_place` makes, were 0.0182 of the build. Both other fits agree with lstsq to
2.7e-14 relative, and the at-once fit equals the closed form bit for bit on only 3,888 of the pairs.

## The mechanism (my reasoning, before any measurement of an arm)

- **What one fit computes:** for a pair sharing n >= 2 stations (n is 14.87 on average at 12,150), the means of the
  near and far positions, sxx = sum |f - mean f|^2, u = sum conj(f - mean f)(n - mean n) / sxx and
  v = mean n - u mean f: a few dozen floating point operations per station.
- **What one fit costs now:** a two-column array and a right-hand side built from Python lists, LAPACK's least
  squares with its workspace queries, and the result's checks. That is overhead per call, not arithmetic.
- **The closed form per pair** drops LAPACK and the arrays but keeps a Python loop over each pair's stations: 1.87.
- **At once,** the positions of every pair are gathered into two flat arrays and the arithmetic is a dozen numpy
  calls over all of them, by `np.add.reduceat`. Its arithmetic is 0.028 s at 12,150; its cost is the gather, one
  dictionary lookup per station per side. `itemgetter(*stations)(map)` makes those lookups in C, and `np.fromiter`
  with a count fills the array with no list in between: the same arrays, 3.8 times faster to build.
- **The shared stations are already found.** graph_capped computes each kept pair's stations for `shared` with
  `_shared`; at once, it computes them before the fit and the fit reads them, so finding them costs nothing new.

## Decisions

1. **Arms.** L, the build as it stands: `st.pair_similarity` per pair at both call sites (the tree in `_place` and
   the kept pairs). C, `st.pair_similarity_closed` per pair at both call sites, by passing it as `similarity`: no new
   code. B, C's tree, and the kept pairs fitted at once by C's formula (decision 3). Each arm adds one change to the
   one before it, so each bar measures one change.
2. **B is a parameter.** graph_capped takes `fitting`, "each" (the default: `similarity` called once per kept pair,
   as today) or "at_once". Anything else is refused with PortError (the hostile-input pass: wrong types, empty, a
   lone surrogate). "at_once" requires `similarity` to be `st.pair_similarity_closed` and refuses any other with
   PortError naming both: the at-once formula is the closed form's, so with another similarity it would quietly fit
   something other than what the caller passed. Never module state a runner sets, as `weighing` isn't.
3. **B's fit.** graph_capped lists the kept pairs in today's order (`sorted(kept)`, placed ones only) with their
   stations from `_shared`, then fits them in chunks of CHUNK = 65,536 pairs, in that order. For each chunk it
   gathers the near positions (`maps[a]`) and the far ones (`maps[b]`) with `itemgetter` into `np.fromiter`, then
   computes each side's mean, sxx, u and v with `np.add.reduceat`, each position minus its own pair's mean, as C
   does, never the shortcut sum |p|^2 - |sum p|^2 / n. `pairs` and `shared` come out as today's, in today's order.
4. **B's refusals are C's.** The arithmetic runs under `np.errstate(all="ignore")`. A chunk where any u or v isn't
   finite, or any u is 0, is fitted again by C one pair at a time, in order: C refuses the first pair that fixes no
   frame, with C's PortError and message, and a pair B only computed badly gets C's value. So B's values are its own
   arithmetic's or C's, and a refusal is C's, for the first pair in C's order. My reasoning, for the review: every
   way C refuses (sxx of 0, an overflow C's `**` raises, u of 0, a value that isn't finite) leaves B's u at 0, inf
   or NaN, since numpy's overflow gives inf where Python raises, and sxx of 0 or inf makes u NaN, inf or 0. Non-numbers
   never get here: `_checked_maps` has refused them.
5. **Memory.** One chunk's arrays at a time: about 1M station entries, under 100 MB at 96 bytes an entry (the near
   and far positions, their deviations and two temporaries, complex128). At 100,000 the kept pairs hold about 29.6M
   entries if the mean stays 14.87, so the whole set at once would be about 2.8 GB beside the build's 2 GB: chunks
   are not optional. u and v for every pair go into `pairs` as Python complex numbers, as today's do.
6. **The pass condition.** An arm's Graph has L's agents, anchor and `shared` exactly, and L's pairs and tree with
   the same (a, b) in the same order; each u and v agrees with L's by the closed form's own tests' rule, |x - x_L| <=
   1e-12 max(1, |x_L|) (`close` in tests/swarm/test_maps_fast_pairs.py). Bit-equality can't be the check: B equals C
   bit for bit on 1.7% of the pairs. Every row reports the worst u and v difference. At the development sizes it also
   runs the fit, `scale.frames`, on each arm's Graph and reports the largest difference of its two arrays from L's:
   that is what a changed last bit does downstream. An arm outside the tolerance fails at that size, and the reason
   is written down.
7. **Far from the origin:** the tests and the development run include maps shifted by 1e6 and by 1e9 in each agent's
   own frame, where cancellation in a mean or a spread would show (the weighing spec's decision 6).
8. **What keeps a place,** by scale.graph's build seconds (graph_capped at k = 20, m = 4, weighing V) at 100,000 on
   the Pi, the pass condition in every run, the median of three runs. Three runs always: the last two measures both
   needed them.
   - C replaces L in scale.graph if its build is at least 10% faster than L's.
   - B replaces C if its build is at least 15% faster than C's (or than L's, if C didn't keep its place).
   - Anything less is a tie, written down, and the plainer arm stays.
9. **The registered runs keep their code.** graph_capped's defaults stay `similarity=st.pair_similarity` and
   `fitting="each"`, so every registered script gets L exactly, including `ceiling_build.py`, whose stubs are passed
   as `similarity`. Only `scale.graph` passes an arm that keeps its place; today only tests call it
   (`tests/swarm/test_maps_scale.py`). `st.graph` and `pair_similarity_closed` are unchanged.

## Measured before it keeps its place

1. **The development run on the Mac:** L, C and B at 1,350, 4,050 and 12,150 agents, fresh seeds 9821 and 9822,
   noise 1e-3, each build the best of two, the pass condition in every row, the shifted maps of decision 7 at 1,350,
   and `scale.frames`' difference at 12,150. Under the watchdog at 3,000 MB. Its README writes its predictions and
   commits its runner before it runs.
2. **The confirm on the Pi:** the arms the development run didn't rule out, at 100,000, seed 9823, three runs, each
   arm's build the best of two, the arms' order turned each run (L C B, then C B L, then B L C) so a drift in the
   Pi's speed falls on each arm alike. Through the heavy-work lock, announced in all hands before it starts. Decision
   8 reads its rows.

**What I expect, my judgement and not a prediction:** if the Mac's ratios held on the Pi (with the tree at 0.0182 of
the build there too), C's build would be about 215.6 s, 0.828 of L's, and B's about 172.8 s, 0.802 of C's and 0.664
of L's. The Pi's per-call costs are unmeasured; the development README registers predictions with bands, and a
direction I can't measure first isn't one of them (the direct measure's lesson).

## Risks named now

- **The Pi's ratios differ from the Mac's.** Dictionary lookups and LAPACK calls may cost differently on the Pi's
  cores. The bars are relative within a run, so a smaller gain is a tie, written down, not a wrong decision.
- **More stations per pair at 100,000.** The mean rose from 13.6 at 1,350 to 14.87 at 12,150; the gather grows with
  it, and so does each chunk's memory. The confirm reports the mean and the peak.
- **A fallback chunk** costs C's time for 65,536 pairs. None would have fallen back at 12,150 (no non-finite value,
  no u of 0); the runs count fallback chunks.
- **The fit downstream changes in its last bits.** Decision 6 reports how much; the registered runs never see it
  (decision 9).

## How it is built (test-first)

1. `tests/swarm/test_maps_pair_fit.py`, first failing: for worlds at 150 and 450 agents and their shifted copies,
   graph_capped with `similarity=st.pair_similarity_closed, fitting="at_once"` returns a Graph meeting decision 6
   against L's and against C's; with `fitting="each"` it returns L's and C's Graphs exactly, as today. Named cases:
   a pair sharing exactly 2 stations (`np.add.reduceat`'s smallest group); a constructed pair whose u is exactly 0
   (far [0, 1, 2] and near [0, 1, 0] at three shared stations), refused by B with C's PortError and message; the
   first refusal in order wins when a later chunk holds one too; a chunk boundary, by calling B's fitting function
   with a chunk of 3 (an argument, not a module constant a test overwrites).
2. `fitting` refused unless "each" or "at_once", and "at_once" refused with any similarity but the closed form, by
   the hostile-input pass. Then B, to green. `scale.graph` changes only after the confirm.
3. Mutants of every guard B adds (the non-finite test, the u of 0 test, the chunk loop's bounds, the similarity
   check, the `fitting` check), each in its own process after a control run.
4. The development run's README, predictions and runner committed before its run; then the run; then the confirm's.

## Out of scope

- **The weighing's gather.** Arm V builds its `mine` and `theirs` arrays with list comprehensions; the same
  `itemgetter` gather may speed it. Its own step, if it is the largest cost after this one.
- The tree's fits at once (0.0182 of the build at 12,150), the draw, and Rust.

## Review

Pending: a fresh reviewer reads this draft with the code and results it names.
