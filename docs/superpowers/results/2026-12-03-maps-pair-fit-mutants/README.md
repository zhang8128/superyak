# Mutants of the pair fit's guards

Build step 4 of `docs/superpowers/specs/2026-12-03-maps-pair-fit.md`. Serenity, 2026-12-03 (UTC), on the Mac.

`mutants.py` makes 22 mutants, one textual change each to `swarm/maps/partners.py`. They cover every guard B adds:
- the `fitting` check's two halves;
- the similarity check;
- the chunk loop's bounds and slices;
- the fallback, and its count;
- the one-station guard;
- each of decision 4's eleven margin tests, each replaced by True;
- FIT_SHARE and NUM_SHARE moved toward the rounding bound.

Each mutant runs in its own process and session, on a fresh copy of the committed tree (`git archive HEAD`). It is
tested by `tests/swarm/test_maps_pair_fit.py`, and a mutant the tests don't kill then goes through the band probe. A
control copy with no change runs both first and passed both, each time.

## Run 1, at 45c1895c (`mutants-run1.out`): 14 of 22 killed

Eight survived. Four were test gaps, each closed by one test in afdefaf1:
- **m01:** without the type check, an object that says it equals everything passed as `fitting`.
- **m04:** a fallback that fitted one pair too many shifted every later pair. No test had a fallen-back chunk followed
  by others.
- **m08:** without the guard, a one-station pair reached `itemgetter` and raised TypeError, not C's refusal.
- **m21:** the margin tests build their pairs from `pa.NUM_SHARE`, so a lowered NUM_SHARE moved them too. The new test
  uses decision 4's own numbers.

The runner then differed from run 2's only in how m22's strings were written (the same change, on shorter lines).

## Run 2, at afdefaf1 (`mutants.out`): 18 of 22 killed

The four survivors are all value bands from decision 4. My reading of each, by algebra, not by a run:
- **m17, |u| <= 1e300, is equivalent.** By Cauchy-Schwarz, |num| <= sqrt(sxx snn). So |u| = |num| / sxx <=
  sqrt(snn / sxx), which is at most sqrt(1e300 / 1e-300) = 1e300 once the spread bands pass.
- **m19, |v| <= 1e300, is equivalent.** With the share margins passing, sum |n|^2 < snn / FIT_SHARE, so
  |mean n| < sqrt(1e300 * 1e12) = 1e156. Likewise |mean f| < sqrt(sxx * 1e12), so |u mean f| < sqrt(snn) * 1e6
  <= 1e156. So |v| < 2e156.
- **m16, |u| >= 1e-300, can't change a refusal.** With the num margin passing, |u| > NUM_SHARE sqrt(snn / sxx) >=
  1e-10 * 1e-300. So it matters only for a |u| in [1e-310, 1e-300), and C refuses only a u of exactly 0. There, both
  methods' u is a nonzero subnormal, and `close`'s rule is absolute below 1.
- **m18, |v| >= 1e-300, guards nothing C refuses.** C refuses no v of 0. The reviewer was asked about it in draft 4
  and judged it worth keeping, so it stays, as approved. It costs only a fallback.

The band probe passed with each survivor too, including its magnitudes family at the bands' edges. These four margins
cost one numpy comparison each per chunk. Removing them would need a spec change, and none is proposed.

## What it doesn't show

- **Mutants outside B.** The `fitting="each"` path is today's code, unchanged, and is covered by the existing suites.
- **Any time.** Times come from the development run and the confirm.
