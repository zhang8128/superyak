# The weighing's ceiling at 100,000 agents

The first measurement of `docs/superpowers/specs/2026-12-03-maps-graph-weighing.md` ("Measured before it keeps its
place", item 1), written with its runner before any row of it ran (2026-12-03, UTC, by Serenity).

## What it measures

The capped graph's build (`partners.graph_capped` at k = 20, m = 4), timed three ways in three processes:

- **P**, the build as it stands;
- **W**, with `stages._weigh` replaced by a constant 1.0;
- **WS**, with `pair_similarity` replaced too, by (1, 0).

On the solve runs' world: `world.nested` at noise 1e-3, the anchor from the 50-agent world of the same seed
(`../2026-12-03-maps-solve-dev/solve_dev.py`). Seed 9701, the solve confirm's. Sizes: 12,150 on the Mac; 12,150 and
100,000 on the Pi, inside the heavy-work lock, announced in all hands before it starts.

Read from each row's `graph_s` (the build alone, not the world), at one machine and size:

- the weighing's share is 1 - W / P;
- the similarities' share is (W - WS) / P;
- the rest is WS / P.

**What decides:** the spec's: if the weighing's share at 100,000 on the Pi is under 0.3, the spec stops at arm A's
tests and the next cost is named from these rows instead. Otherwise arm A, then arm V.

## A stubbed build is not P with a stage removed

A constant weight ties every candidate, so the cap keeps different pairs, and more of them. In the smoke run at 450
agents (seed 9701, the Mac, not a registered row), P kept 5,668 pairs, the solve confirm's count at that size and seed,
while W and WS kept 6,895 each. W's similarities and placement therefore do more work than P's. My judgement, not
measured: on that account the ceiling understates the weighing's share. Each row records its pairs, so the size of
the difference at 12,150 and 100,000 is read, not assumed.

## Predictions

1. P at 100,000 on the Pi places 100,000 agents and keeps 1,990,564 pairs; at 12,150, 235,170 (the solve confirm's
   C0 rows, at the same seed, through the same code).
2. P's Mac row at 12,150 keeps 235,170 pairs too.
3. The weighing's share at 100,000 on the Pi is at least 0.3, the spec's bar. My point estimate: 0.6 to 0.75.
4. The Pi's share at 12,150 is within 0.05 of the Mac's at 12,150 in this run.
5. The Mac's share at 12,150 is within 0.05 of the scratch measurement's 0.677 (all hands, 8104d130).
6. P's build at 100,000 on the Pi is within 15% of the solve confirm's 607.97 s (its load is recorded beside it).
7. Every row's peak is under 2,500 MB (the confirm's whole C0 run at 100,000 peaked at 1,694.3 MB).

Not predicted, reported: whether P's sha256 at 12,150 is the same on the Mac and the Pi (the pairs' u and v come
from a least-squares solve whose last bits can differ between the machines' linear algebra libraries).

## Running it

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-ceiling/ceiling_all.py mac
    scripts/heavy.sh -- env PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-ceiling/ceiling_all.py pi

Rows go to `ceiling_mac.jsonl` and `ceiling_pi.jsonl`, appended, one per build. P's rows carry `graph_sha256`, the
Graph the arms that follow must reproduce (spec, decision 5).

## Results

Not yet run.
