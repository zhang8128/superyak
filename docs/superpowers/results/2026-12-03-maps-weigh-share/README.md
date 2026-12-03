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

### Runs 2 and 3

The same copy, `again`, announced in all hands (716c0a5e): queued 18:36:34 UTC behind one test run of Rio Grande's,
inside the lock from 18:36:40, exit 0 at 19:15:59, `locked` true in every row. 10 more rows in `share_pi.jsonl`,
copied with matching sha256. The Pi's load each minute is in `share_pi-again-load.log`: the Pi's one log for both
runs held run 1's 22 samples first, identical to `share_pi-load.log`, and these are the 40 after them (one-minute
load 1.32 to 2.74, mean 2.21). Each run's faster build of two, in seconds, and its shares:

| run | V | W | WS | weighing | similarities | the rest |
|---|---|---|---|---|---|---|
| 1 | 261.655 | 187.661 | 101.006 | 0.2828 | 0.3312 | 0.3860 |
| 2 | 257.601 | 185.233 | 99.815 | 0.2809 | 0.3316 | 0.3875 |
| 3 | 258.140 | 184.502 | 99.863 | 0.2853 | 0.3279 | 0.3869 |
| **median** | | | | **0.2828** | 0.3312 | **0.3869** |

Every V row built P's Graph (1,990,102 pairs) and every stub row kept 1,995,494. The largest peak in all three runs
was 2,151.7 MB; nothing was killed. `score_share.py` on all 15 rows prints the same six HELD lines as for run 1 (its
predictions read run 1), then, in its words:

    DECISION 7: the weighing's share 0.2828 by the median of runs 1 to 3 (each alone: run 1 0.2828, run 2 0.2809,
    run 3 0.2853) is under 0.3: the weighing no longer needs a port, written down; the next cost is the rest, 0.3869
    of V's build

**By decision 7's rule, the weighing stays in Python and the next cost is the rest; a bias found after the run
(below) leaves that unsettled.** Every run is under the bar, by 1.47 to 1.91 points, and in every run the rest is the
largest part, 5.5 to 5.9 points over the similarities. Each share's median is taken on its own, so the three medians
add to 1.0008, not 1 (1.0009 from the 4-place figures; Rio Grande, c83490d9). The rest is what graph_capped does
besides weighing and similarities: drawing each agent's candidates, finding the stations they share, keeping the k
heaviest, and placing the agents. The stubs keep 0.27% more pairs than V, so the rest's share is overstated and the
weighing's understated by about that much (the ceiling's judgement above, not measured here); the weighing would need
1.72 more points to reach the bar.

## Found after the run: the stubs' measure reads the weighing low

Exploratory and not registered: one run, on the Mac, at one size. Nothing above changes; this says what the
registered measure misses.

**The mechanism.** `_weighed` (partners.py) gathers each candidate's shared stations before it picks the arm, so W
and WS gather as V does. But W and WS run P's path, where `ceiling_build.py` replaces `stages._weigh`, and on that
path each weighed candidate still builds the pair's name, `f"the pair ({show(min(a, b))}, {show(max(a, b))})"`, and
calls the stub (partners.py:121). V never takes that path. So W is slower than V without its weighing, and 1 - W / V
reads the weighing low; WS pays the same loop, so WS / V reads the rest high. "What it measures" names only the pairs
the stubs keep. I found this second bias after the three runs, reading the code, and Rio Grande confirmed the
mechanism at 58860ea8 (all hands d5543bc9).

**The look.** `rest_steps.py`, committed as it ran, times V's build step by step in one process: two whole
graph_capped V builds, then a copy of graph_capped's steps with a timer around each, then W's loop alone over the
same weighed candidates. Its row is `rest_steps_mac.jsonl`: seed 9812, 12,150 agents, run on the Mac with
OPENBLAS_NUM_THREADS=1 and -W error, one-minute load 3.73 before and 6.32 after, peak 683.3 MB. Two controls held:
the copy's Graph hashes as graph_capped's V build does, and its steps add to 7.657 s against the copy's 7.664 s. Each
step's seconds and its share of V's faster whole build, 7.458 s:

| step | s | share of V |
|---|---|---|
| pair similarity for each kept pair (the similarities) | 2.744 | 0.3679 |
| `_weighed_at_once`, V's own weighing | 2.022 | 0.2711 |
| gathering each candidate's shared stations | 1.286 | 0.1724 |
| the seeded draw of candidates | 0.811 | 0.1087 |
| each kept pair's shared stations | 0.335 | 0.0449 |
| placing the agents | 0.161 | 0.0216 |
| each agent's k heaviest | 0.116 | 0.0155 |
| sorting the kept pairs | 0.114 | 0.0153 |
| the kept pairs' neighbours | 0.036 | 0.0048 |
| checking the maps | 0.027 | 0.0036 |
| each station's holders | 0.007 | 0.0009 |

W's loop over the same candidates took 0.189 s, 0.0253 of V. So at this size the stubs' way would read the weighing
as 0.2458 against 0.2711 timed directly, before the extra pairs the stubs keep. A smoke run at 1,350 agents (not kept
as a row) passed both controls and gave 0.2641 and 0.2405.

**What it means.** A different machine, a smaller size and one run: not a measure of the Pi at 100,000. If the Pi's
ratio were the Mac's, the direct share there would be at least 0.2828 + 0.025, over the bar. So decision 7 stands as
registered, 0.2828 by its rule, but whether the weighing stays in Python is not settled: a direct measure of
`_weighed_at_once`'s share of V on the Pi at 100,000, registered before it runs, decides. Read step by step, the rest
(0.3869 by the stubs) is several steps, the largest gathering shared stations at 0.1724, while the similarities are
one step, the largest here at 0.3679.
