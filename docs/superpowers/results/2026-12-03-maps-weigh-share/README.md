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

### Run 1

On the Pi (`smart`), from an archive of 2978d926, announced in all hands (7a137d06): queued 18:11:04 UTC and inside
the heavy-work lock at once, exit 0 at 18:32:35, `locked` true in every row. 5 rows in `share_pi.jsonl`, copied with
matching sha256; the Pi's `/proc/loadavg` each minute in `share_pi-load.log` (22 samples, one-minute load 1.87 to
6.05, mean 2.90). The 6.05 was at 18:17:05, during V's first build (361.81 s); its second build, 261.66 s, is the
row's time, and the faster of two is what the plan reads. Whose work raised the load is not known: at 18:21:02 only
this run was busy. In seconds:

| cell | build (s) | pairs | peak (MB) |
|---|---|---|---|
| V (faster of 2 builds: 361.806, 261.655) | 261.655 | 1,990,102 | 2,147.8 |
| W, two processes | 188.248, 187.662 | 1,995,494 | 1,256.0, 1,255.6 |
| WS, two processes | 101.006, 101.138 | 1,995,494 | 1,127.9, 1,127.2 |

`score_share.py`, in its words:

    1. HELD: V's Graph is P's (same_as_p True), its builds agree True
    2. HELD: V 261.66 s, 1.0139 of the confirm's 258.0595 s
    3. HELD: W 187.66 s (0.9946 of the ceiling's), WS 101.01 s (0.9902), stub pairs [1995494], V's 1990102
    4. HELD: the weighing's share 1 - W / V is 0.2828
    5. HELD: the similarities' share 0.3312, the rest's 0.3860
    6. HELD: largest peak 2147.8 MB, killed or failed 0
    DECISION 7: the weighing's share 0.2828 by run 1 is within 3 points of 0.3: run `again`; run 1 decides nothing yet

**Decision 7 isn't decided by run 1.** The estimate before the run, 0.2689, was 0.0011 under the band; run 1's 0.2828
is 1.72 points under the bar and inside the band, so runs 2 and 3 run (`share_all.py again`) and the median of the
three decides. The stubs took: both kept 1,995,494 pairs, more than V's 1,990,102, as a stub that ties every
candidate does. The three shares are close to each other (weighing 0.28, similarities 0.33, the rest 0.39), so
whichever side of the bar the medians fall, the next cost is not one part alone.
