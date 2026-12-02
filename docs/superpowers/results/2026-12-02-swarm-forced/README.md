# Forced finders: results of the registered grid

Registered at `763c9457` (`docs/superpowers/specs/2026-12-02-swarm-forced-preregistration.md`). The grid ran on the
Pi on 2026-12-02 from 10:35 to 10:41 UTC, at the time posted first in all hands (`9768d7b5`). It ran from a fresh
checkout of `041783ea`, which `run.json` records with no uncommitted changes. Serenity.

Files:
- `rows.jsonl`, `report.json`, `report.txt`, `run.json`, `run.log`: the run and its registered analysis, as the Pi
  wrote them. Each file's sha256 matches the Pi's copy.
- `step-signs.jsonl`, from `step_signs.py`: per run, how many scored steps each counter is above, at or below the
  truth, counted on the Pi from the per-step errors (which stay there). It holds the count below.
- `secondary.txt`: the secondary measures. They come from `python -m swarm.independence secondary`, committed at
  `eabf65b9` at 10:26 UTC, before the grid started.
- `report-claim1.txt`, `report-claim1.json`: the same rows reanalyzed after a defect found in the analysis code; see
  "A defect in the analysis, found after the run".

## Checks of the instrument, before the grid

- **The suite passed on the Pi from the clean checkout:** `make check-swarm`, 845 passed.
- **(b)'s whole registered grid was rerun twice:** at the registering commit `763c9457`, and at `041783ea`. Both
  times, all 320 rows equalled (b)'s committed rows exactly. Both reruns' `rows.jsonl` are byte-identical to (b)'s,
  sha256 `524872ef...f097`. Before the run I checked that the world, swarm, count and score files are unchanged
  between `763c9457` and `041783ea`. As a control, the same command over the commit that changed `count.py` names
  it.

## The registered claims

- **Claim 1 holds: `forced` beats the witness rule wherever copying is planted.**
  - All 12 copying cells' D_witnesses intervals lie above 0 at 95%. The lowest lower end is +0.2984, at branching 5,
    c 0.25.
  - The four c = 0 cells hold too, but the registration says they are guaranteed by construction, not predicted.
- **Claim 2: a counter beats `forced`, after correction, in one cell.** That is distinct routes at branching 5, c 0:
  D_routes -0.3446, corrected interval -0.4146 to -0.2663.
  - At branching 5, c 0.25, routes beats `forced` at 95% only: -0.0466, interval -0.0798 to -0.0158, corrected
    -0.1042 to +0.0009.
- **Headline: `forced` holds against both counters in 11 of the 12 complete copying cells.** The exception is
  branching 5, c 0.25. No run was excluded. For comparison, (b)'s witness rule held in 7 of 12.

## The predictions, against what was found

- **Claim 1 holds in all 12 copying cells.** Found: yes, 12 of 12.
- **Against routes, `forced` holds in the 7 cells where the rule held in (b)** (branching 1 and 2 at every copy
  rate, branching 5 at 0.75). Found: yes, 7 of 7.
- **No prediction for branching 3 at every copy rate, and branching 5 at 0.25 and 0.5.** Found: 4 hold (branching 3
  at 0.25, 0.5 and 0.75; branching 5 at 0.5); branching 5 at 0.25 fails at 95% only.
- **At c = 0 and branching 5, routes beats `forced`.** Found: yes, after correction.
- **No prediction at branching 3, c = 0.** Found: `forced` holds against routes, +0.4674, interval +0.2688 to
  +0.6824.

## Secondary, reported and not decided on (`secondary.txt`)

- **`forced` was above the truth on 0 of the grid's 39,526 scored steps.** Counted exactly over all 320 runs'
  per-step errors on the Pi; `step-signs.jsonl` holds the per-run counts. As a control, the same parse found 12,199
  steps below the truth and 27,327 exact, and `walks` below the truth on none (it can't be). So in this grid
  no copy hid from the record. The registration named a way for one to hide, a copied step erased from the source's
  loop-erased route, with round trips at 0.2. Why that never happened here is untested.
- **`forced` still undercounts in all 16 cells.** Its bias runs from -3.633 (branching 1, c 0) to -0.358
  (branching 5, c 0.75). It closes 18% to 53% of the witness rule's undercount (0.183 at branching 5, c 0; 0.533 at
  branching 5, c 0.5).
- **Exact shares:** `forced` 0.401 to 0.855, the witness rule 0.372 to 0.779.

## A defect in the analysis, found after the run

`report.txt`'s line "Holds wherever copying is planted: no." is not the registered Claim 1.

- At `041783ea`, the analysis computed that line as (b)'s claim: every copying cell's verdict, against both
  comparison counters.
- The forced registration's Claim 1 is against the witness rule only: "All 12 copying cells' D_witnesses intervals
  lie above 0 at 95%".
- My generalization carried the rule and the counters over from settings, but not the claim's counters. The tests
  held the settings' values to the registered text, but not that sentence.
- I found it when I read the report against the registration after the run.

The registered Claim 1 needs no choice to compute. It reads from the same report's 12 witnesses intervals, which are
unchanged. The fix is in the commit that adds this file:
- each settings file names the counters its claim is against (`claim_against`): (b) both, as before; forced
  `witnesses`, held by a test to the registered sentence;
- tests, and 11 mutants of the fix. Three survived the first tests: one guard could not be reached and was removed,
  and two new tests (an interval touching 0; a claim given as a dict) kill the other two.

Reanalyzing the same rows with the fixed code changes one line of `report.txt` and nothing else: the cells, the
headline and the failures are equal in `report.json`.

```
< Holds wherever copying is planted: no.
> Holds wherever copying is planted, against witnesses: yes.
```

(b)'s committed report is unchanged by the fix (tests hold its `report.json` exact and its `report.txt` byte for
byte).

## What I read in it (my judgement, not a registered claim)

- **In this swarm, `forced` is the better plain counter of independent finders.** It is closer to the truth than the
  witness rule everywhere, and closer than distinct routes in 11 of 12 copying cells and 3 of 4 no-copying cells.
- **Distinct routes wins where branching is widest and copying is absent or light.** There, chance matches are rare
  and routes undercounts least (bias -0.095 at branching 5, c 0).
- **`forced` is a floor, and the gap to the truth is what's left.** A walk shown a taker of the step that found it
  on its own isn't forced, so it isn't counted. Closing more of that gap needs a counter that discounts chance
  matches, which is another design with its own registration.
