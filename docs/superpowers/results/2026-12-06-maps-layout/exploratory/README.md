# Exploratory: where V's weighing spends its time, and the ceiling of weighing over arrays

Serenity, 2026-12-06. Not registered and not a measurement: one run each on the Mac, kept byte for byte, as the
grounds for `docs/superpowers/specs/2026-12-06-maps-layout.md`. Both scripts ran from the next cost's worktree
(serenity/maps-next-cost), whose swarm/ code differs from main 24165cab only by a comment in the pair fit's
`_chunk_at_once`; `partners.py`'s weighing, `stages.py`, `world.py` and `scale.py` are main's. Seed 9834, the next
cost's Mac seed; world.nested at noise 1e-3; the draw is `scale.graph`'s (m = 4). Each ran in its own process under
`swarm.watchdog.run_watched` at 1,500 MB, one thread for the maths libraries.

## Where V's weighing spends its time (`split_weigh.py`, ended before 16:22:52 UTC)

For each agent, a copy of `_weighed_at_once` with a timer around each of its four parts; its answer is checked against
the real function's on every agent.

| Agents | Positions out of the dicts | numpy arithmetic | Index arrays | Output list | Mismatches | Peak (MB) |
|---|---|---|---|---|---|---|
| 4,050 (`split_4050.txt`) | 0.7800 | 0.1631 | 0.0282 | 0.0217 | 0 | 70.2 |
| 12,150 (`split_12150.txt`) | 0.7856 | 0.1594 | 0.0270 | 0.0212 | 0 | 92.5 |

Shares of the weighing's own time. At 12,150 agents that is 9,217,540 station entries over 872,004 weighed pairs, each
entry a dict lookup and a `complex()` in Python. No agent was handed back to A.

## The ceiling of weighing over arrays (`arrays_ceiling.py`, ended before 16:38:06 UTC)

The maps are laid out once as compressed rows: each agent's stations, sorted and numbered as integers, with their
positions (`ptr`, `code`, `pos`). Then each agent's candidates are gathered and weighed in numpy, with no Python loop
over stations. Its answer is checked against today's path on every agent (the next cost's copy's gather, then
`_weighed_at_once`): the same candidates, in the same order, with the same w bit for bit.

| Agents | Layout (s) | Arrays: gather + weigh (s) | V: gather + weigh (s) | Arrays / V | Mismatches | Peak (MB) |
|---|---|---|---|---|---|---|
| 4,050 (`arrays_4050.txt`) | 0.0102 | 0.2292 | 0.9378 | 0.2554 | 0 | 76.3 |
| 12,150 (`arrays_12150.txt`) | 0.0328 | 0.9636 | 3.3853 | 0.2943 | 0 | 108.1 |

"Arrays / V" counts the layout's build. world.nested has 400 stations at both sizes. The Mac's 1-minute load was 1.55
when the runs began and 1.54 when they ended.

Untested: the Pi, 100,000 agents, and where the arrays' remaining time goes (my judgement: numpy's cost per call, with
some 25 numpy operations per agent counted by eye in the code).

## numpy's reduceat order (`reduceat_order.py`, after the review of draft 1)

For group sizes 2 to 140, 20 random groups each, in float64 and complex128 on numpy 2.4.3: `np.add.reduceat` over one
group against a plain left fold, and against the first term plus a left fold of the rest. Its output,
`reduceat_order.txt`: a left fold first differs at 3 terms and differs at 138 of the 139 sizes in both types, so
reduceat does not add left to right; the second shape holds longer but fails too. This is why the spec's R is held to
a tolerance and the same Graph, not to V's bits.
