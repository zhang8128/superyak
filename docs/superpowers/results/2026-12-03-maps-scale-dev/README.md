# What the all-pairs graph costs past 1350 agents (development run)

Written 2026-12-03 (UTC) by Serenity, before any number below at 450, 1350 or 4050 agents exists (a smoke run at 50
agents checked that the script runs). Development seed 9460 only, unused in `swarm/`, `tests/` and
`docs/superpowers/` before this run (control: the same search finds 9340 in 5 files). No claim.

## Why

The weighted-fit confirm run sent the cap of k = 20 partners chosen by w to the pairs-per-agent spec for Andy's
"100k" (`../2026-12-02-maps-weights-confirm/`). That cap is chosen from the full graph: every pair, its shared
stations, its fit. This run asks what the full graph costs as the agents grow, before the spec decides where the
partners come from.

Counted with no run, from the stage profile's table (`../2026-12-02-maps-stage-profile/`): pairs went 185, 1,432,
12,152 and 107,258 at 50, 150, 450 and 1350 agents, so each tripling of the agents multiplied them by 7.7, 8.5 and
8.8, toward 9. The mechanism says why. The world has a fixed 400 stations, and an agent sees the ones within 0.13 of
its centre, so its map's size stays put while the agents holding each station grow with the agents.
`shared_counts` adds one count for every two agents holding a station, so its work is the sum over stations of
h(h - 1)/2, h a station's holders: the square of the agents. By that square, 100k agents would have about
107,258 x (100,000 / 1350)^2, about 5.9e8 pairs, each with its shared stations and its fit. My judgement, before
measuring: no machine here lists that, so the spec's partners have to be chosen without counting every pair, and
this run measures how soon the counting itself runs out.

## What it does

`scale_dev.py AGENTS`, one size per process under the memory watchdog (2 GB on the Mac), at 450, 1350 and 4050
agents, noise 1e-3: the time to build the world (`world.nested`), the time of `shared_counts` alone, and the time of
`st.graph` with the closed pair fit (which counts the shared stations again inside), with the pairs it keeps, the
pairs and shared stations counted, the stations per agent, and the run's exact peak memory (the watchdog's
`child_peak_bytes`). One thread for the maths libraries.

## Predictions (before running)

1. **Pairs grow as the square:** the pairs kept multiply by 8.0 to 9.2 from 450 to 1350 agents, and by 8.5 to 9.2
   from 1350 to 4050.
2. **The maps don't grow:** the stations per agent stay between 17 and 22 at every size (the control on the reading
   that pairs grow because overlaps do).
3. **Counting grows with the pairs:** `shared_counts` takes at least 7 times longer at 4050 agents than at 1350.
4. **So does the graph:** `st.graph` with the closed fit takes at least 7 times longer at 4050 agents than at 1350.
5. **Memory follows:** the peak at 4050 agents is under the 2 GB limit and at least 5 times the peak at 1350.

If 1, 4 and 5 hold, the arithmetic to 100k is (100,000 / 4050)^2, about 610 times the 4050 row's time and memory,
and the spec's partner step can't start from `shared_counts`.

## Results (written after the run)

`scale_dev.py` wrote `scale_dev.jsonl` (3 rows), one size per process under `python -m swarm.watchdog --limit-mb
2048`, on one thread on the Mac. The watchdog's reports are in `watchdog_<agents>.txt`; the peaks below are its
exact ones.

The graph is `st.graph` with the closed pair fit; the shared stations are those `shared_counts` counted.

| Agents | Pairs kept | Pairs counted | Shared stations | Stations each | World | shared_counts | Graph | Peak |
|---|---|---|---|---|---|---|---|---|
| 450 | 11,839 | 13,766 | 92,562 | 18.8 | 0.012 s | 0.007 s | 0.083 s | 66 MB |
| 1350 | 107,327 | 125,186 | 825,248 | 18.7 | 0.033 s | 0.061 s | 0.687 s | 124 MB |
| 4050 | 965,146 | 1,127,344 | 7,469,138 | 18.8 | 0.102 s | 0.624 s | 6.444 s | 638 MB |

**The predictions:**
1. **Held.** The pairs kept multiplied by 9.07 from 450 to 1350 agents and by 8.99 from 1350 to 4050.
2. **Held.** 18.7 to 18.8 stations per agent at every size.
3. **Held.** `shared_counts` took 10.2 times longer at 4050 agents than at 1350 (8.7 from 450 to 1350).
4. **Held.** The graph with the closed fit took 9.4 times longer at 4050 agents than at 1350 (8.3 from 450).
5. **Held, barely on the ratio:** 638 MB at 4050 agents, under the 2 GB limit, and 5.15 times the 124 MB at 1350.
   Each peak includes the interpreter and numpy, about what the whole 450-agent run took (66 MB), so the graph's own
   memory grew faster than 5.15 times (my judgement: the baseline isn't measured on its own here).

**What it means, as arithmetic and my judgement.** The world takes almost nothing (0.1 s at 4050 agents); counting
and fitting the pairs take it all, and both grow with the pairs, which grow as the square of the agents. At that
square, 100k agents is (100,000 / 4050)^2, about 610 times the 4050 row: about 65 minutes for the graph and, by the
peak, a few hundred GB. That rules out building the full graph at 100k on any machine here. By the same square (an
extrapolation from three points), the full graph would fill 8 GB at about 14,000 agents. So the pairs-per-agent
spec's partner step can't start from `shared_counts` or the full graph: an agent's partners have to come from a
bounded number of candidates found without counting every pair, and the cap by w is applied to those.
