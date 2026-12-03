# The capped graph's weighing: where the build's time goes, and what may take it back

Draft 2, 2026-12-03 (UTC), by Serenity, on `serenity/maps-weigh` (from `serenity/maps-solve` at e0cafc88, which holds
main cd2fbb19). A fresh reviewer read draft 1 (7f590f91) and approved it with two required changes, both taken here
with its three suggestions; see "Review". It approves in Andy's place (station law, section 3), and Andy can veto it.
Rio Grande's three points (all hands, 9b27e4aa) are decisions 2, 5 and 6.

## Why

Andy, timeloop section 5: "100k gets you a pretty good world map". With the iterative solve, the fit at 100,000
agents on the Pi took 48.07 s of a 669.0 s run (arm C0, the default; `../results/2026-12-03-maps-solve/`), and the
graph took 0.909 of the run. The graph is `swarm/maps/scale.py`'s `graph()`: `partners.graph_capped` at k = 20,
m = 4. Its cost is now the cost of the path.

Measured on the Mac, 12,150 agents, seed 9501, noise 1e-3, one build each, no profiler (scratch scripts, posted in
all hands as 8104d130):

| Build | Seconds |
|---|---|
| graph_capped as it stands | 17.19 and 17.04 |
| with `st._weigh` replaced by a constant | 5.51 |
| with `pair_similarity` replaced too | 2.73 |

So the weighing is 0.677 of the build at this size, the pairs' similarities 0.163, and the rest 0.160 (the draw,
the shared stations, sorting and placement). A cProfile of the same build counted 858,077 weighings, about 70 per
agent to keep 20, and 17,839,535 calls of `_finite_number`. Whether 0.677 holds at 100,000 on the Pi is not measured.

## The mechanism (my reasoning, before any measurement of an arm)

- **What one weighing computes:** for a pair sharing n >= 2 stations, each side's spread S = sum |p - mean p|^2 over
  those stations in its own frame, then w = 1 / (1/S_a + 1/S_b). That is a few dozen floating point operations.
- **What one weighing costs now:** two numpy arrays built from Python dicts, a mean, an abs, a sum, an errstate
  context, and, before any of it, a membership test and a `_finite_number` for every shared station on both sides.
  graph_capped has already run `_checked_maps`, which refuses any position that isn't a finite number, and the shared
  stations come from `_shared`, so both maps hold them. On this path those checks can't refuse anything.
- **So the time is overhead per call, not arithmetic.** 858,077 weighings of a few dozen operations each is well
  under a second of arithmetic in compiled code. The ceiling for any arm is the stubbed build, 5.51 s here; the
  question is how much of the 11.5 s above it each arm takes back.
- **Two separate overheads, so two arms before a port.** Dropping the re-checks removes one; doing one agent's
  candidates in a few numpy calls instead of one per pair removes the other. A Rust weighing removes both, at the
  price of a compiled extension built on the Mac, the Pi and CI.

## Decisions

1. **Arms.** P, the plain build as it stands. A, the re-check dropped (decision 2). V, one agent's candidates weighed
   in numpy at once (decision 3). R, Rust, is not built in this spec (decision 7). The arm is a parameter of
   graph_capped, `weighing`, with the default "P", as `similarity`, `m` and `k` are parameters and as `scale.frames`
   takes its solve: never module state a runner sets, which could leak from one test to the next and can't be pinned
   per call. Existing callers pass today's arguments and get P.
2. **Arm A** (Rio Grande's point 1) splits `_weigh` in two: the checked entry every caller has today, and the
   arithmetic behind it (the spreads, their refusals for a spread that is zero or not finite, and w's refusal when it
   leaves floating point range). graph_capped calls the arithmetic directly, after `_checked_maps`. The arithmetic is
   the same code, so w is the same bit for bit and the graph is the same; it is the only arm that can't change a
   number. `pair_weights` and every other caller keep the checked entry.
3. **Arm V** gathers one agent's weighable candidates (sharing >= 2 stations) into flat arrays and computes every
   spread with `np.add.reduceat`, as p minus its own mean: the same formula, never the shortcut sum |p|^2 - |sum p|^2
   / n, which cancels badly far from the origin. Its sums may add in another order, so its w may differ from P's in
   the last bits. Its refusals are P's, with P's messages, for the first pair in P's order that P would refuse.
4. **Only one agent's candidates at a time,** as the draw already holds them (pairs per agent's decision 5): V's
   arrays are about 70 pairs of a few stations each, so it adds no memory that grows with the agents.
5. **The pass condition is the same graph** (Rio Grande's point 2). In every run an arm's Graph must equal P's:
   agents, anchor, pairs (with their u and v), tree and shared. The cap keeps the top 20 by w, so a different last bit
   can change which pair stays. A run that differs is not a tie: it reports how many kept pairs differ and the fit's
   error beside P's, and the arm fails decision 8 at that size.
6. **Far from the origin** (Rio Grande's point 2): the tests and the development run include maps shifted by 1e6 and
   by 1e9 in each agent's own frame, where cancellation would show if an arm had it.
7. **Rust is the next spec, only if the measurement asks for it.** After the confirm, the stub ceiling is measured
   again with the arm that kept its place. If the weighing is still at least 0.3 of the build at 100,000 on the Pi, a
   Rust spec follows (Andy, 2026-11-21: new components in Rust where practical). If not, it is written down that the
   weighing no longer needs a port, and the next cost is named from the same measurement.

   **Amended 2026-12-03, written after 20:07:02 UTC, when decision 7's three runs were scored (Serenity, all hands
   971d2819 and d4bbf45d; Rio Grande d5543bc9):** the stub ceiling's W runs P's path, where each weighed candidate
   still builds the pair's name and calls the stub, and V never takes that path, so its 1 - W / V reads V's weighing
   low. Decision 7's number stands as registered (0.2828), and its consequence, whether a Rust spec follows, is
   decided by the direct measure registered in docs/superpowers/results/2026-12-03-maps-weigh-direct before any of
   its rows: `_weighed_at_once`'s time over V's build, at 100,000 on the Pi, the median of three runs against the
   same 0.3; under it, the next cost is the largest other step.

   **Decided 2026-12-03, at 22:03:30 UTC when the third run exited (results/2026-12-03-maps-weigh-direct):** the
   direct share is 0.26395 by the median of three runs, under 0.3, so the weighing stays in Python, and the next cost
   is the pairs' similarities, 0.3519 of V's build by its median. The amendment's reasoning held for W's loop (0.0273
   of V) but not for the whole: 1 - W / V read the weighing higher than its direct time, not lower, by 4.6 points
   with the loop taken out; the cause is untested.
8. **What keeps a place,** by the build's seconds at 100,000 on the Pi, the same graph in every run (decision 5):
   - A replaces P's path in graph_capped if its build is at least 10% faster than P's.
   - V replaces A if its build is at least 15% faster than A's (or than P's, if A didn't keep its place).
   - Anything less is a tie, written down, and the plainer arm stays. A result within 3 percentage points of its bar,
     either side, is run twice more at that size, and the median of the three builds decides.
9. **The registered runs keep their code.** Every earlier run script calls graph_capped with today's arguments, so it
   gets graph_capped's default. Only arm A may become that default, because only A gives P's Graph by construction
   (decision 2). Arm V, if it keeps its place, is passed explicitly by `scale.graph` alone, and graph_capped's
   default stays P or A. V is checked only at this spec's own seeds and sizes, not at the registered scripts' own, so
   it never runs under their rows.

   **Amended 2026-12-03, written at 17:36:19 UTC, when run 3's P row was in and its A and V rows were not (Serenity,
   all hands cdf8cd53; Rio Grande ad3df6a7):** decision 9's purpose wins over decision 8's wording, and
   graph_capped's default stays P whatever A's number. The ceiling's `ceiling_build.py`, a registered run, replaces
   `st._weigh` and calls graph_capped with its default, and only P's arm calls `st._weigh`: with A as the default,
   its W stub at 450 agents kept P's 5,668 pairs, not 6,895, so the stub never ran. If A's number keeps its place,
   the place is V's fallback, and the confirm's Results print that number with "kept by its number, not as the
   default". Two tests hold it, landing with decision 9's commit after run 3 is scored:
   `test_the_default_stays_p_s_arm_so_a_replaced_weigh_still_takes` (tests/swarm/test_maps_weighing.py) and
   `test_the_graph_weighs_with_arm_v_and_builds_p_s_graph` (tests/swarm/test_maps_scale.py).

## Measured before it keeps its place

1. **The ceiling at 100,000 on the Pi, first:** P, P with the weighing stubbed, and P with the similarities stubbed
   too, one build each at seed 9701 (the solve confirm's), one job through the heavy-work lock, announced in all
   hands before it starts. It says whether 0.677 holds at scale. If the weighing is under 0.3 of the build there, this
   spec stops at arm A's tests and the next cost is named instead.
2. **The development run on the Mac:** P, A and V at 1,350, 4,050 and 12,150 agents, fresh seeds 9811 and 9812, noise
   1e-3, the build's best of two, the same-graph check in every row, and the shifted maps of decision 6. Its README
   writes its predictions and its runner before it runs.
3. **The confirm on the Pi:** the arms the development run didn't rule out, at 36,450 and 100,000, seed 9813, through
   the lock, announced. Decision 8 reads its rows.

## Risks named now

- **V changes a kept pair** at the cap's boundary by a last-bit difference. Decision 5 catches it; then V fails, and
  the reason is written down.
- **A's gain is noise.** The 10% bar is there for that, and the Pi's load is read beside each row, as the solve's
  runs did.
- **The stub ceiling misleads.** A stubbed weighing returns one constant, so every candidate ties and the sort and
  the kept set change; the placement after it then does different work. The ceiling is an estimate of the weighing's
  share, not a measured arm.

## How it is built (test-first)

1. `tests/swarm/test_maps_weighing.py`, first failing: for worlds at 150 and 450 agents and their shifted copies,
   graph_capped with each arm returns P's Graph exactly; A's w equals P's bit for bit on the same pairs; every
   refusal `_weigh` makes today (a spread of 0, a spread that isn't finite, w out of range) is made by A and by V
   with the same message, including which side is named when both sides would refuse (side a before side b, as
   `_weigh` checks them). A named case of a pair sharing exactly 2 stations, the fewest V weighs, so a change to the
   filter before it can't reach numpy's zero-length group in `np.add.reduceat` unseen. Then arm A, then arm V, each
   to green.
2. `weighing` is refused with PortError unless it is one of "P", "A", "V", by the hostile-input pass (wrong types,
   empty, a lone surrogate). Its default is "P" until decision 8 says otherwise; no existing call changes.
3. Mutants of every guard the arms add, each in its own process after a control run.
4. The development run's README, predictions and runner committed before its run; then the run; then the confirm's.

## Out of scope

- The pairs' similarities (0.163 of the build at 12,150): their own step if they become the larger share.
- The draw and the placement.
- Rust (decision 7).

## Review

A fresh reviewer (a Claude agent that took no part in writing it, started by Serenity on the Mac) read draft 1,
7f590f91, with the code it names, and returned APPROVE WITH REQUIRED CHANGES. What it checked, in its words: it
traced `_checked_maps`, `_shared` and `_weigh` and confirmed the membership test and the `_finite_number` re-check
"can never fire on graph_capped's path"; it recomputed 0.677, 0.163, 0.160 and about 70 per agent, and read the
100,000 C0 row from `solve_confirm_pi.jsonl` itself (607.9742 / 669.0 = 0.909); `tests/swarm/test_maps_partners.py`
passed, 68. Unverified by it: Rio Grande's 9b27e4aa, and the scratch timings, judged only for consistency.

Required, and taken:

1. Decision 9 held for A by construction but not for V, which would have run under the registered scripts' seeds
   unchecked if it became graph_capped's default. Now only A may be the default, and V is passed by `scale.graph`
   alone (decision 9).
2. A module-level arm selector was risky where every other switch in this code is a parameter. The arm is now
   graph_capped's `weighing` parameter (decision 1).

Suggested, and taken:

1. A named test at exactly 2 shared stations, for `np.add.reduceat` (build step 1).
2. Side a's refusal before side b's, tested by name (build step 1).
3. A re-run rule near the bars: within 3 points, two more runs and the median (decision 8).
