# Weighting pairs by their stations' spread: a confirmatory run

Written 2026-12-02 (UTC) by Serenity, before any number below exists. It confirms or refutes the development run
`../2026-12-02-maps-weights-dev/` (6bbce534) on fresh seeds. It is still a measurement of the maps glue on a
simulated world, not a claim about anything else.

## Seeds and cases

Seeds **9340 to 9349**, unused until now: a search of `swarm/`, `tests/` and `docs/superpowers/` found none of 9340
to 9359, and found the control 9320 by the same pattern. Each seed runs at 450 and 1350 agents and noise 1e-3 and 1e-2,
built by `drive.setup`: **40 cases**. No case is dropped. A case that a stage refuses counts against that arm, and it
is reported.

## Arms

The same code as the development run, `weights_dev.py`: its `weights`, `rotations`, `scales` and `capped`, and
`limited` from the partners run. The offsets come from `offsets_global_pairs` throughout. Each arm is scored by
`fits.error` on the evaluated agents.
- **A**: all pairs, unweighted. The script holds its stages to the registered ones within 1e-9 in every case, or stops.
- **C**: all pairs, each weighted by w = 1 / (1/S_near + 1/S_far).
- **E**: the cap at k = 20, partners chosen by w, unweighted.
- **G**: the cap at k = 20 chosen by w, and each kept pair weighted by w. New here: the development run suggested it,
  but didn't run it.

## Predictions (before running)

1. **C:** error at most 0.95 of A's in at least 36 of 40 cases. In the development run that held in 12 of 12, with
   the smallest gain 9.6%.
2. **E:** error at most 0.95 of A's in at least 34 of 40 cases. In development, 12 of 12, the smallest gain 6.1%.
3. **C against E:** neither is consistently better. Each has the smaller error in at least 12 of the 40 cases.
4. **G:** its error is below both C's and E's in at least 20 of 40 cases. This is a guess with no development data.

## What follows from each

- If 1 holds, w becomes a new fit beside sync, built test-first with its own port tests. It changes the answer, so it
  is not a second implementation of sync's stages. If 1 fails, w stays a development result, and the gap is written
  down.
- If 2 holds, the cap by w is the cheaper way to most of that accuracy, and it goes into the pairs-per-agent spec for
  Andy's "100k". If 2 fails, the cap stays for speed only.
- 3 and 4 decide only which of C, E and G the new fit uses. With no clear winner, it is the simplest: C.

## Results (written after the run)

`weights_confirm.py` wrote `weights_confirm.jsonl` (40 rows) on one thread on the Mac, in 240 s with a peak of 518
MB. **Control:** A equalled the registered stages exactly (gap 0) in 40 of 40. No arm was refused in any case.

| arm | error / A's, 40 cases | median | at most 0.95 of A's |
|---|---|---|---|
| C, all pairs weighted by w | 0.465 to 0.927 | 0.777 | 40 of 40 |
| E, the cap by w | 0.473 to 0.987 | 0.791 | 39 of 40 |
| G, the cap by w, weighted by w | 0.465 to 0.920 | 0.798 | 40 of 40 |

**The predictions:**
1. **Held:** C at most 0.95 of A's in 40 of 40, with 36 needed. Its weakest cases were at 1350 agents and noise 1e-2
   (0.896 to 0.927).
2. **Held:** E in 39 of 40, with 34 needed.
3. **Failed:** C had the smaller error in 30 of 40 cases and E in 10, where I'd predicted each would win at least 12.
   C is the better of the two here. The development run's 5 to 7 was too few cases to show it.
4. **Failed:** G was below both C and E in 10 of 40, with 20 needed. It was below C in 15 and below E in 24.
   Weighting the capped pairs helps the cap, but not enough to beat weighting every pair.

**What follows, as written before the run:**
- 1 held, so **w becomes a new fit beside sync,** built test-first with its own port tests. By 3 and 4 it uses C:
  all pairs, each weighted by w.
- 2 held, so **the cap by w goes into the pairs-per-agent spec** as the cheaper way to most of the accuracy. It kept
  43% to 47% of the pairs at 450 agents and 17% to 18% at 1350, and its median error was 1.4 points
  above C's.
- Still a measurement on a simulated world with noise of one size in every frame. The weight is derived from that
  noise, so a world whose noise differs between agents could need another weight.
