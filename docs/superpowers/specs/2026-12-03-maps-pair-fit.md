# The capped graph's pair fits: the kept pairs fitted at once

Draft 4, approved, 2026-12-03 (UTC), by Serenity, on `serenity/maps-pair-fit` (from `serenity/maps-weigh-direct` at
1cf31316, one docs commit on main 78239284). A fresh reviewer read draft 1 (8d34bf80) and approved it with two
required changes and three suggestions, all taken in draft 2 (6b837ea8), which it then approved with one wording
suggestion, taken in draft 3 (e031501a). Draft 4 amends decisions 6 and 7 after a finding in build step 1, and the
same reviewer approved the amendment; see "Review". It approves in Andy's place (station law, section 3), and Andy
can veto it.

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
2. **B is a parameter.** graph_capped takes `fitting`, appended after `weighing` as its last parameter (no existing
   call passes more than six positional arguments, so none can reach it by position): "each", the default, with
   `similarity` called once per kept pair as today, or "at_once". Anything else is refused with PortError (the
   hostile-input pass: wrong types, empty, a lone surrogate). "at_once" requires `similarity` to be
   `st.pair_similarity_closed` and refuses any other with PortError naming both: the at-once formula is the closed
   form's, so with another similarity it would quietly fit something other than what the caller passed. Never module
   state a runner sets, as `weighing` isn't.
3. **B's fit.** graph_capped lists the kept pairs in today's order (`sorted(kept)`, placed ones only) with their
   stations from `_shared`, then fits them in chunks of CHUNK = 65,536 pairs, in that order. For each chunk it
   gathers the near positions (`maps[a]`) and the far ones (`maps[b]`) with `itemgetter` into `np.fromiter`, then
   computes each side's mean, the far spread sxx, the near spread snn, the sum num = sum conj(f - mean f)(n - mean
   n), u = num / sxx and v with `np.add.reduceat`, each position minus its own pair's mean, as C does, never the
   shortcut sum |p|^2 - |sum p|^2 / n. `pairs` and `shared` come out as today's, in today's order.
4. **B decides alone only where it can't disagree with C; everywhere else C decides** (the fresh reviewer's required
   change 1, and arm V's design). C refuses a pair when its own sums give sxx of exactly 0, raise an overflow, or
   give u of exactly 0, or a u or v that isn't finite. Those are exact tests, and B's sums add in another order: the
   reviewer constructed pairs whose far positions all coincide, where C's sxx is exactly 0 and B's is a rounding's
   worth over it, so B's u came out finite and non-zero. Reproduced: in 2,000 seeded trials C refused 380 such pairs,
   and B's u was finite and non-zero for 54 of them. So B tests margins, not exact values. Under
   `np.errstate(all="ignore")`, a chunk is fitted again by C one pair at a time, in order, if any pair in it has sxx
   or snn outside V's [SPREAD_LOW, SPREAD_HIGH] = [1e-300, 1e300], or not over FIT_SHARE = 1e-12 of its side's sum of
   |p|^2; or |num| not over NUM_SHARE = 1e-10 of sqrt(sxx snn) (near and far deviations nearly orthogonal, where C's
   num could be exactly 0); or |u| or |v| outside [SPREAD_LOW, SPREAD_HIGH] (so u can't underflow to 0 or overflow
   where C's doesn't). Why those margins, by my reasoning: with n stations and e the unit roundoff (1.1e-16), each
   method's sums carry a rounding of about n e of their size, 3.3e-14 at 300 stations; the mean's rounding enters a
   spread and num only at second order, about (n e)^2 = 1.1e-27 of the sums of |p|^2 at 300 stations (V's note on its
   band); over a spread share of 1e-12 that is about 1.1e-15 of sqrt(sxx snn). So a margin of 1e-10 is about 9 x 10^4
   times wider than any place where C and B could disagree about a zero. FIT_SHARE is B's own, tighter than V's
   1e-24: over V's, the second-order term could reach 1e-3 of sqrt(sxx snn) at 300 stations. Where a pair passes
   every one of these tests, C's sums differ from B's by a relative rounding far under 1, so C's are neither 0 nor
   out of range either, and C would refuse nothing B keeps. A fallback chunk is C's work exactly: C refuses the first
   pair that fixes no frame, with C's PortError and message, and otherwise its values are C's. So B's values are its
   own arithmetic's or C's, and a refusal is C's, for the first pair in C's order, since every chunk before the one
   that refuses either passed every test or was fitted by C. A real pair is nowhere near a margin: at 12,150 the
   smallest far spread was 1.4e-5 of its sum of |p|^2, and u is a rotation and scale near 1. The argument is mine;
   the band probe (build step 2) measures it.
5. **Memory.** One chunk's arrays at a time: about 1M station entries. Counting the arrays alive at once (the near
   and far positions, their repeated means, their deviations, the conjugate product, and the float magnitudes and
   squares), I estimate about 150 MB a chunk; unmeasured, and the development run reports the peak. At 100,000 the
   kept pairs hold about 29.6M entries if the mean stays 14.87, so the whole set at once would be several GB beside
   the build's 2 GB: chunks are not optional. u and v for every pair go into `pairs` as Python complex numbers, as
   today's do.
6. **The pass condition.** An arm's Graph has L's agents, anchor and `shared` exactly, and L's pairs and tree with
   the same (a, b) in the same order; each u and v agrees with L's by the closed form's own tests' rule, |x - x_L| <=
   1e-12 max(1, |x_L|) (`close` in tests/swarm/test_maps_fast_pairs.py). Bit-equality can't be the check: B equals C
   bit for bit on 1.7% of the pairs. Every row reports the worst u and v difference. At the development sizes it also
   runs the fit, `scale.frames`, on each arm's Graph and reports, for its z and its w, the largest |x - x_L| / max(1,
   |x_L|) against L's: what a changed last bit does downstream. An arm outside the tolerance fails at that size, and
   the reason is written down. **Amended in draft 4: on the shifted maps of decision 7 the reference is C, not L,**
   because there L is the arm that's off. Measured in build step 1 against the exact least squares fit in rationals,
   over every kept pair of the test worlds (seed 9830 at 150 agents, 9831 at 450): at the origin L's worst is
   5.03e-14 and C's 1.33e-15; shifted by 1e6, L is off by more than 1e-12 on every kept pair (1,259 of 1,259 and
   5,658 of 5,658; worst 1.00 by `close`'s scale) and C's worst is 5.1e-14; shifted by 1e9, L's worst is 2.00 and C's
   6.7e-10, about what positions rounded at 1e9 allow. L solves the uncentered system [far, 1], whose two columns are
   nearly parallel far from the origin, and v = mean n - u mean f multiplies u's error by |mean f| (my reading of the
   code, not measured on its own). So on shifted maps an arm passes if it meets this condition against C, and the
   rows report L's worst difference from C too. The registered runs aren't touched: their worlds sit at the origin,
   where L's worst against the exact fit is 5.03e-14.
7. **Far from the origin:** the tests and the development run include maps shifted by 1e6 and by 1e9 in each agent's
   own frame, where cancellation in a mean or a spread would show (the weighing spec's decision 6). Measured in build
   step 1, B's margins send a shifted world's chunks to C as the shift grows, as decision 4 means them to: shifted by
   1e2 neither test world falls back; by 1e3 the 150-agent world's closest pair (2 stations, spread share 3.9e-14)
   does; from 1e5 every chunk of the 450-agent world does. So the tests add shifts of 1e2 and 1e3, where B's own
   arithmetic runs, and the shifted rows at 1e6 and 1e9 time C's arithmetic under B's name, which the development run
   says.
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

1. **The development run on the Mac:** L, C and B at 1,350, 4,050 and 12,150 agents, fresh seeds 9821 and 9822, noise
   1e-3, each build the best of two, the pass condition in every row, the shifted maps of decision 7 at 1,350 (judged
   against C, decision 6), and `scale.frames`' difference at 12,150. Under the watchdog at 3,000 MB. Its README
   writes its predictions and commits its runner before it runs.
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
- **A fallback chunk** costs C's time for 65,536 pairs. At 12,150 no pair came near a margin (the smallest far
  spread was 1.4e-5 of its sum of |p|^2); the runs count fallback chunks.
- **The fit downstream changes in its last bits.** Decision 6 reports how much; the registered runs never see it
  (decision 9).

## How it is built (test-first)

1. `tests/swarm/test_maps_pair_fit.py`, first failing: for worlds at 150 and 450 agents and their shifted copies,
   graph_capped with `similarity=st.pair_similarity_closed, fitting="at_once"` returns a Graph meeting decision 6
   against L's and C's at the origin, and against C's when shifted (decision 6, amended); with `fitting="each"` it
   returns L's and C's Graphs exactly, as today. Named cases, each on B's fitting function directly with a chunk size
   as an argument (never a module constant a test overwrites): a pair sharing exactly 2 stations (`np.add.reduceat`'s
   smallest group); a constructed pair whose u is exactly 0 (far [0, 1, 2], near [0, 1, 0]); the reviewer's case, a
   pair whose far positions coincide where C's sxx is exactly 0 and B's arithmetic alone gives a finite non-zero u,
   found by a seeded search with a control that the search finds one, refused by B with C's PortError and message;
   one pair at each margin of decision 4, just inside it (B decides) and just outside (C decides); and across chunks
   (reviewer's required change 2), with a chunk of 3, a pair that only a margin catches in the first chunk and a
   refused pair in the third: the first chunk's pair is the one refused.
2. **The band probe, measured and committed before B is called done** (as Rio Grande's 261e9f83 measured V's band):
   seeded pairs of 2 to 300 stations built at and around every margin of decision 4 (coinciding far positions,
   coinciding near ones, nearly orthogonal deviations, maps shifted by 1e6 and 1e9, magnitudes near 1e150), each
   fitted by C one at a time and by B. It counts pairs where one refuses and the other doesn't, which must be 0, and
   reports the worst difference where both fit, which must meet decision 6's rule.
3. `fitting` refused unless "each" or "at_once", and "at_once" refused with any similarity but the closed form, by
   the hostile-input pass. Then B, to green. `scale.graph` changes only after the confirm.
4. Mutants of every guard B adds (each margin of decision 4, the chunk loop's bounds, the similarity check, the
   `fitting` check), each in its own process after a control run.
5. The development run's README, predictions and runner committed before its run; then the run; then the confirm's.

## Out of scope

- **The weighing's gather.** Arm V builds its `mine` and `theirs` arrays with list comprehensions; the same
  `itemgetter` gather may speed it. Its own step, if it is the largest cost after this one.
- The tree's fits at once (0.0182 of the build at 12,150), the draw, and Rust.

## Review

A fresh reviewer (a Claude agent that took no part in writing it, started by Serenity on the Mac, read-only) read
draft 1, 8d34bf80, with the code and results it names, and returned APPROVE WITH REQUIRED CHANGES. What it checked,
in its words: every number against its source, recomputing C at 215.5 s and 0.828 of L, B at 172.8 s, 0.802 of C and
0.664 of L, and the memory figures; that every `graph_capped` call in the results scripts and tests uses keywords or
stops at `similarity`, so `ceiling_build.py` is safe under decision 9; `tests/swarm/test_maps_fast_pairs.py` and
`test_maps_partners.py` passed, 88. Unverified by it: the chunked code, not yet written (it simulated decision 3's
arithmetic instead), and decision 8's "needed them".

Required, and taken:

1. Decision 4's claim was false in a reachable case: pairs whose far positions coincide, where C's sequential sum
   gives sxx of exactly 0 and refuses, and B's `reduceat` gives a rounding's worth over 0 and a finite, non-zero u
   that its exact tests let through. It also found the weighing can keep such a pair (its spread adds in a third
   order). Serenity reproduced it (54 of 2,000 seeded trials). Decision 4 now tests margins, after arm V, with B's
   own reasoning and a band probe (build step 2) that measures it; the named test is build step 1's.

2. The first refusal in order held only if no earlier chunk let one through; a test now puts a margin-caught pair in
   the first chunk and a refused one in the third (build step 1).

Suggested, and taken:

1. Say where `fitting` goes: after `weighing`, last (decision 2).
2. The memory per chunk was optimistic; now about 150 MB by a count of the arrays alive at once, unmeasured, with the
   development run reporting the peak (decision 5).
3. Say how `scale.frames`' difference is measured: |x - x_L| / max(1, |x_L|), for z and w (decision 6).

Serenity's own correction, while taking change 1: draft 2's first wording reused V's spread share, 1e-24, with a
numerator margin of 1e-6. Worked again, the mean's rounding enters num at about (n e)^2, 1.1e-27 of the sums at 300
stations, which over a share of 1e-24 could reach 1e-3 of sqrt(sxx snn). B now has its own share, 1e-12, and a
numerator margin of 1e-10. The reviewer was asked to read the change before the spec was called approved.

**Draft 2, approved.** The same reviewer read draft 2, 6b837ea8, and returned APPROVE. What it checked, in its words:
it re-implemented decision 4's margins and ran them against C's arithmetic on about 80,000 constructed adversarial
pairs (coinciding far positions, coinciding near positions, exactly and nearly orthogonal deviations, magnitudes from
1e-160 to 1e160 including ones where C's `**` overflows, and the far [0, 1, 2] near [0, 1, 0] case shifted by 1e6 and
1e9), with zero cases where C refused and B's margins said keep; u of exactly 0 needs num of 0, which NUM_SHARE
already catches. On the real 1,350-agent world (seed 9813, weighing V) none of the 21,268 kept pairs would fall back:
the smallest spread share was 3.3e-4 and the smallest |num| / sqrt(sxx snn) 0.9936. It judged build steps 1 and 2
enough, noting that pairs just inside and just outside each margin take deliberate construction. Unverified by it:
the chunked code, still unwritten. Its one suggestion, that 1e-10 is about 9 x 10^4 times the bound and not
"thousands", is taken in decision 4.

**Draft 4, amended after build step 1.** Writing the failing tests showed that on the shifted maps L, not B, is the
arm that's off: decision 6's reference there is now C, with the measurement written in decision 6, and decision 7 now
says where B's margins send shifted chunks to C. Nothing in decisions 1 to 5 or 8 to 9 changed. The same reviewer
read the amendment (4b9b4e79) and returned APPROVE. What it checked, in its words: it derived that the closed form's
u and v are the exact solution of the complex least squares problem; with its own reference in rationals, on its own
synthetic pairs, it reproduced the pattern (L's worst 7.6e-10 at 1e6 and 1.0 at 1e9; C's 3.5e-15 and 4.2e-14), not my
figures or seeds; it ran the 52 new tests and the 235 with the neighbouring suites; on the test worlds it found B
equal to C at 1e6 and 1e9, where every chunk falls back, and within about 3e-14 of C at 1e2 and 1e3, where B's
arithmetic runs. Asked whether to keep decision 4's lower end on |v|, which guards nothing C refuses, its judgement
was to keep it: it can only cost a fallback, and it found no case where dropping it would matter. Kept.
