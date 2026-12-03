# The weighing's development run: P, A and V on the Mac

The second measurement of `docs/superpowers/specs/2026-12-03-maps-graph-weighing.md` ("Measured before it keeps its
place", item 2), written with its runner before any of its rows ran (2026-12-03, UTC, by Serenity). It decides
nothing by itself: decision 8 reads the confirm on the Pi. It says which arms go to that confirm.

## What it measures

The capped graph's build (`partners.graph_capped` at k = 20, m = 4) with each arm of its `weighing`:

- **P**, the build as it stands: `stages._weigh`, its station checks, then the spreads and w;
- **A**, the same arithmetic without the station checks (`stages._weigh_checked`), after `_checked_maps`;
- **V**, one agent's candidates weighed at once in numpy, by A again for an agent V would refuse.

On the ceiling's world (`../2026-12-03-maps-weigh-ceiling/`): `world.nested` at noise 1e-3, the anchor from the
50-agent world of the same seed. Fresh seeds 9811 and 9812; 1,350, 4,050 and 12,150 agents; every position shifted by
0, 1e6 (1 + i) or 1e9 (1 - i) in each agent's own frame (decision 6). That is 18 cells, and 3 arms in each, each arm
in its own process under the memory watchdog, one thread for the maths libraries.

Each process builds twice and keeps the faster (`graph_s`), and both times (`builds_s`). Each row hashes its Graph
(`graph_sha256`: agents, anchor, pairs, tree and shared, every float to its last bit). P runs first in each cell, and
A and V get its hash: `same_as_p` must be true (decision 5). A row whose Graph differs builds P again, untimed, and
reports how many kept pairs differ, the largest difference in u and v, and, for an unshifted world, the fit's error
beside P's (the solve runs' fit, rotations then the anchored solve D). A shifted world's fit error is not computed:
this runner doesn't shift the world's truth.

## What it decides

An arm goes to the confirm on the Pi (36,450 and 100,000 agents, seed 9813, the spec's item 3) unless:

- any of its rows builds a Graph other than P's in the same cell (decision 5), or
- at 12,150 agents, unshifted, its build is no faster than the arm it would replace (A against P; V against A) in
  both seeds.

## A smoke run first, and what it showed

Before writing the predictions, I ran the smoke plan (`weigh_dev_all.py smoke`: seed 9701, 450 agents, all three
shifts; its rows are not kept) to see the scripts run, and one cell with a wrong hash to see the difference report.
Every A and V row had P's hash, and P kept 5,668 pairs, as the ceiling's smoke run did. The faster builds, unshifted:
P 0.2968 s, A 0.2637 s, V 0.1511 s (A / P 0.89, V / A 0.57). Shifts moved no arm's build by more than 2%. These
informed the predictions below.

## Predictions

1. Every A row has `same_as_p` true (by construction: the same arithmetic in the same order).
2. Every V row has `same_as_p` true too, at every shift. The risk, named in the spec: a last-bit difference at the
   cap's boundary. At the 1e9 shift V's w can differ from P's by a few parts in 1e10 (measured in GREEN, c451d9ae).
3. Every row's two builds give the same hash (`builds_agree`).
4. At 12,150, unshifted, A / P is between 0.80 and 0.95 in both seeds. Whether it clears the spec's 10% bar is close
   to even, in my judgement: the smoke's 0.89 sits right at it.
5. At 12,150, unshifted, V / A is between 0.45 and 0.70 in both seeds, clearing the 15% bar.
6. No shift moves any arm's build by more than 10% from the same arm's unshifted build at the same seed and size.
7. Every row's peak is under 1,000 MB (the ceiling's P at 12,150 peaked at 344.9 MB).

Not predicted, reported: the pairs kept at each size for these seeds, and how A / P and V / A move with the size.

## Running it

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-weigh-dev/weigh_dev_all.py mac

Rows go to `weigh_dev_mac.jsonl`, appended, one per process, in the order of the plan.

## Results

Not run yet.
