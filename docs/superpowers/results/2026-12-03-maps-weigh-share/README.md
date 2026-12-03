# The weighing's share of V's build at 100,000 agents

Decision 7 of `docs/superpowers/specs/2026-12-03-maps-graph-weighing.md`: after the confirm, the stub ceiling is
measured again with the arm that kept its place. If the weighing is still at least 0.3 of the build at 100,000 on the
Pi, a Rust spec follows; if not, it is written down that the weighing no longer needs a port, and the next cost is
named from the same measurement. Written with its runner and scorer before any row of it ran (2026-12-03, UTC, by
Serenity).

## Which arm

The confirm's run 1 put V at 0.4825 of A's build at 100,000, 37 points under its bar of 0.85, and V against P would be
lower still. Decision 8's runs 2 and 3 decide whether A replaces P as graph_capped's default, but V keeps its place
against either unless the medians move it by 37 points, so this run measures V. If they do move it, this run is
measured again with the arm that kept its place, and these rows are not used.

## What it measures

At seed 9813 and 100,000 agents on the Pi, inside the heavy-work lock, each in its own process:

- **V**, the confirm's arm: `../2026-12-03-maps-weigh-dev/weigh_dev_build.py` unchanged, unshifted, building twice and
  keeping the faster, handed P's graph_sha256 from the confirm's run 1 at the same cell;
- **W** and **WS**, the ceiling's stubs: `../2026-12-03-maps-weigh-ceiling/ceiling_build.py` unchanged, two processes
  each, the faster kept. W replaces `stages._weigh` by a constant, so it has no weighing in any arm; WS replaces
  `pair_similarity` too.

V's weighing is everything V does that W doesn't: gathering an agent's candidates, the arithmetic and the fallbacks
to A. So:

- the weighing's share is 1 - W / V;
- the similarities' share is (W - WS) / V;
- the rest is WS / V.

As the ceiling's README says, a stub ties every candidate and keeps more pairs than P (at 100,000 and seed 9701, 0.29%
more), so the stubbed builds do a little more of the rest's work, and the weighing's share is understated by about as
much. My judgement, from the ceiling's rows, not measured here.

**What decides:** decision 7's bar, 0.3. A share within 3 points of it (0.27 to 0.33) in run 1 runs twice more
(`again`), and the median of the three runs decides, as decision 8 does for its bars. The spec has no band for
decision 7; this one is the run's, written here before any row. The band was chosen after the 0.2689 below was known:
that estimate is 0.0011 under the band's lower edge (0.27), so a repeat of it would decide without two more runs (Rio
Grande, 7f7210e4). If the share is under 0.3, the next cost is the larger of the similarities' share and the rest's.

## Before the run: what the rows I have say

Across two seeds, so not a measurement: the confirm's V at seed 9813 was 258.06 s, and the ceiling's W and WS at seed
9701 were 188.67 s and 102.00 s, while P differed by 0.87% between the two seeds (613.46 s and 608.13 s). On those
numbers the weighing is 0.2689 of V's build, the similarities 0.3358 and the rest 0.3953: 3.1 points under the bar,
just outside the band.

## Predictions

Written by 16:38:57 UTC, before any row of this run:

1. V's Graph is the confirm's P's at seed 9813 (`same_as_p` true), and its two builds agree.
2. V's faster build is within 5% of the confirm's 258.06 s.
3. W's two and WS's two keep the same pairs, more than V's; the faster W is within 5% of the ceiling's 188.67 s and
   the faster WS within 5% of its 102.00 s.
4. The weighing's share 1 - W / V is 0.22 to 0.32. My point estimate: 0.27.
5. The similarities' share is 0.28 to 0.40, and the rest's 0.34 to 0.46.
6. Nothing is killed, and every peak is under 3,500 MB.

`score_share.py` says in words whether each held, and what decision 7 decides.

## Running it

On the Pi, after decision 8's runs, announced in all hands first, from an archive of the branch's head:

    R=docs/superpowers/results/2026-12-03-maps-weigh-share
    scripts/heavy.sh -- env PYTHONPATH=. python $R/share_all.py pi
    python $R/score_share.py $R/share_pi.jsonl

Five processes, about 20 minutes by the confirm's and the ceiling's process times. `share_all.py smoke` ran at 450
agents on the Mac before this was committed; its rows only check that the scripts run, and were not kept.

## Results
