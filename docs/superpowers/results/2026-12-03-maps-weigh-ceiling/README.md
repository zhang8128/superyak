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

Run 2026-12-03 (UTC). The Mac's three rows 12:56:00 to 12:56:26; the Pi's six from 12:53:51 to 13:11:39 inside the
heavy-work lock (`locked` true in every Pi row; 1-minute loads 1.36 to 2.38), announced in all hands (9914ba1e). Every
row exited 0 and none was killed. Rows: `ceiling_mac.jsonl` (3) and `ceiling_pi.jsonl` (6).

| Machine | Agents | P | W | WS | Weighing | Similarities | Rest |
|---|---|---|---|---|---|---|---|
| Mac | 12,150 | 16.37 s | 5.28 s | 2.69 s | 0.6773 | 0.1583 | 0.1644 |
| Pi | 12,150 | 72.54 s | 21.26 s | 11.04 s | 0.7069 | 0.1409 | 0.1522 |
| Pi | 100,000 | 613.46 s | 188.67 s | 102.00 s | **0.6924** | 0.1413 | 0.1663 |

All 7 predictions held:

1. P at 100,000 on the Pi placed 100,000 agents and kept 1,990,564 pairs; at 12,150, 235,170.
2. The Mac's P at 12,150 kept 235,170.
3. The weighing's share at 100,000 on the Pi is 0.6924: at least 0.3, and inside my 0.6 to 0.75.
4. The Pi's share at 12,150, 0.7069, is 0.0297 from the Mac's, 0.6773.
5. The Mac's 0.6773 is 0.0003 from the scratch measurement's 0.677.
6. P's build at 100,000, 613.46 s, is 1.0090 times the solve confirm's 607.97 s.
7. The largest peak is 1,985.3 MB (P at 100,000); the stubs' at 100,000 were 1,258.2 and 1,130.1 MB.

**What decides:** the weighing is 0.69 of the build at 100,000, over the spec's 0.3, so the spec goes on to arm A and
then arm V.

**The stubs' extra pairs shrink with size.** W and WS kept 240,508 pairs at 12,150 (2.27% more than P) and 1,996,366
at 100,000 (0.29% more), against 22% more in the smoke run at 450. So the understatement this README warned of is
small at the sizes that decide.

**P's Graph differs between the machines.** Its sha256 at 12,150 is f03fff17... on the Mac and eeee99ef... on the Pi,
with the same pair count. I didn't predict it either way (see above), and didn't look for where they part. So each arm
is compared with P on the same machine. P's sha256 at 100,000 on the Pi is 90251a58... (full values in the rows).

(Added after the run, 2026-12-03, at Rio Grande's question in all hands, d0026500. A scratch dump, not a registered
row: P's graph at 12,150, seed 9701, saved by world index on both machines, the Pi's through the lock.) The two keep
the same 235,170 pairs in the same order, a symmetric difference of 0, with the same agents, anchor and tree edges.
Only the floats differ: u in 233,905 pairs, by at most 2.36e-14 relative, and v by at most 2.57e-14. The Mac against
itself gave 0 and identical floats. So the hashes part on the least-squares solves' last bits, not on a pair at the
cut.
