# The next cost with the closed form: is the weighing now at the bar for a port?

Serenity, 2026-12-04. Draft 3, after a fresh reviewer's two reads (station law, section 3; "Review",
below). Branch serenity/maps-next-cost.

## Why

The pair fit's confirm on the Pi decided that `scale.graph` fits each kept pair by the closed form (C / L 0.8231 by
the medians of three runs at 100,000 agents; `docs/superpowers/results/2026-12-03-maps-pair-fit-confirm`), and
decision 9 put it there (f4ac1a4e). That shrank the build around the weighing, whose own seconds C doesn't touch.

The weighing spec's decision 7 asked whether the weighing was still at least 0.3 of the build, where a port to Rust
follows (Andy, 2026-11-21: new components in Rust where practical). Measured directly, with least squares in the
build, it was 0.26395 by the median of three runs on the Pi, under the bar, and decision 7 was decided and closed
(`docs/superpowers/results/2026-12-03-maps-weigh-direct`). Its rule was written for that build. This spec writes the
same question down again, before any row, for the build `scale.graph` makes now.

**What the rows I have say (exploratory, one run each, not a measurement; the script, its row and the table are in
`docs/superpowers/results/2026-12-04-maps-next-cost/exploratory/`):** on the Mac at 36,450 agents, seed 9813, the
direct method's copy of the steps with C in place of least squares gave the weighing 0.3065 of the build, where the
registered Mac row with least squares gave 0.2608. Then the similarities 0.2362, gathering the shared stations 0.2081
and the draw 0.1531. C's run ended at a load of 6.37 on 16 cores, and each of the nine steps C doesn't change that
took any time ran longer than in the least squares row (1.004 to 1.210 times as long, 1.069 for their total), so the
two runs saw the same Mac under different loads. If the weighing's seconds on the Pi stay as they were while the
build shrinks to 0.8231, its share would be 0.26395 / 0.8231 = 0.3207. That is an estimate, untested; the decision is
the Pi's.

## Decisions

1. **What is measured:** `scale.graph`'s build as it stands (graph_capped at k = 20, m = 4, weighing V, the closed
   form for each pair, fitting each pair alone), at 100,000 agents on the Pi, world.nested at noise 1e-3, the anchor
   from the 50-agent world of the same seed, seed 9823, unshifted. Three runs, each one process. 9823 is the pair fit
   confirm's seed, reused on purpose: its rows hold the hash of this exact build's Graph (decision 3), and only time
   is measured here.
2. **How, the direct method:** each process builds the Graph twice by `scale.graph` itself and keeps the faster as
   the build's time, then runs a copy of graph_capped's steps for that arm one agent at a time with a timer around
   each step (the direct measurement's twelve: check, holders, draw, gather, weigh_v, weigh_fallback, topk, near,
   place, assemble_sort, assemble_similarity, assemble_shared), with C wherever the build calls the similarity.
   Stub ceilings aren't used: the weighing spec's amendment to decision 7 found they read the weighing off its
   direct time. W's loop, which measured that bias, isn't run.
3. **Controls, in every run:** the process ran inside the heavy-work lock, wasn't killed and exited 0; the two whole
   builds have the same Graph, and its hash is C's in the pair fit confirm at seed 9823 (`graph_sha256`
   3cf55af269d749f2a459929048770fcdf0e0d5ad821d169b9a16b1b80e0af622, the same in its three runs), as the direct
   measurement checked P's; the copy builds exactly `scale.graph`'s Graph, so it times the arm the build runs and not
   a stale one; the steps add up to between 0.98 and 1.01 of the copy's time, the direct measurement's band. A run
   whose controls fail decides nothing.
4. **The share:** the weighing's direct share is (weigh_v + weigh_fallback) / the build's time, as the direct
   measurement defined it. The bar is 0.3 on the median of the three runs' shares. All three runs always run.
5. **What decides:** at or above 0.3, a spec for the weighing in Rust follows. Under 0.3, it is written down that the
   weighing stays in Python, and the next cost is the largest other step by its median share. Either way, every
   step's median share is reported, so the step after the weighing is named from the same rows. A median within 3
   points of the bar is said to be close; it decides all the same.
6. **The registered scripts keep their code.** The direct measurement's `direct_build.py` hard-codes least squares
   and stays as it ran. The new runner lives in `docs/superpowers/results/2026-12-04-maps-next-cost/`, imports
   `scale.graph` for the whole builds, and its copy is checked against `scale.graph` by decision 3. No code in
   swarm/ changes.
7. **Bounded memory, announced:** each process runs under the memory watchdog with one thread for the maths
   libraries, 6,144 MB and 3,600 s on the Pi (scale.graph's build peaked at 2,148.6 MB at 100,000 in the confirm),
   through the heavy-work lock, with the Pi's load logged once a minute, announced in all hands before it starts.
8. **Before the Pi:** a development run on the Mac, under the watchdog at 3,000 MB as the earlier specs' were, seed
   9834, at 4,050, 12,150 and 36,450 agents, one run each, its rows used for the predictions only, and a smoke at 450
   agents, seed 9741, both committed with the runner, the scorer and the README's predictions before any Pi row.

## Review

A fresh reviewer agent on the Mac, which took no part in writing it, read draft 1 (446ccff9) with the code, the
weighing spec, the direct measurement and the confirm: APPROVED WITH REQUIRED CHANGES. It checked that
graph_capped's "each" path calls the similarity only in place and assemble_similarity, and, in a scratch copy of the
twelve steps with C at 4,050 agents and seed 9813, that the copy's Graph hash equals scale.graph's, that the steps
account for 0.9973 of the copy's time, and that the direct share there is 0.3146 to 0.3194 (untested by it: the
Pi, and where the exploratory numbers came from). Required, and taken:

1. Decision 3's controls name the lock, the kill and the exit code, as the direct measurement's did.
2. A known hash: the Pi seed is the confirm's 9823, and every run's Graph must be C's recorded hash, where draft 1's
   fresh seed 9833 would let three self-consistent runs of a stale build pass.
3. The exploratory numbers are cited: the script that ran, its row and the table are committed under
   `results/2026-12-04-maps-next-cost/exploratory/`.

Suggestions taken: one thread for the maths libraries (decision 7), the Mac watchdog at 3,000 MB as before
(decision 8), and "the same Mac under different loads" for draft 1's "different machines".

Its second read, of draft 2 (fb861ba0), found changes 1 and 2 taken exactly (all three of the confirm's C rows carry
the quoted hash) and every number in "Why" matching the committed row, but draft 2's new "4% to 9% longer" true of
only three steps: computed from the two committed rows, the steps C doesn't change ran 1.004 to 1.210 times as long.
Draft 3 says that, in the spec and in the exploratory README.

## Not decided here

How the weighing would be written in Rust, and whether any other step is ported, are for the spec decision 5 calls
for, if it does.
