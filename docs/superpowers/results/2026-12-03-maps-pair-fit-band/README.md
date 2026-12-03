# The pair fit's band probe

Build step 2 of `docs/superpowers/specs/2026-12-03-maps-pair-fit.md`, measured before B is called done, as Rio
Grande's 261e9f83 measured arm V's band. Serenity, 2026-12-03 (UTC), on the Mac.

`band_probe.py` builds seeded pairs (seed 9832) of 2, 3, 5, 8, 17, 40, 100 and 300 stations at and around every margin
of the spec's decision 4. It fits each pair with C (`st.pair_similarity_closed`) and with B
(`partners._fitted_at_once`, one pair per chunk, so each pair's margins decide for that pair alone). Per family it counts:

- pairs where one refuses and the other doesn't (must be 0);
- fallbacks whose values aren't C's bit for bit (must be 0);
- the worst difference where both fit, by `close`'s scale |x_B - x_C| / max(1, |x_C|), which must be at most 1e-12
  (decision 6, amended: B against C).

It also counts the pairs B decided alone, and how near decision 4's tightest test the closest of them sat (each
quantity over its bound, or the bound over it for an upper bound: over 1 passes, near 1 is just inside). So a family
can't pass on C's work alone. The honest family is the control: B must decide nearly every pair alone there.

The families:
- **honest (control):** near = u far + v + noise 1e-3.
- **coinciding far and coinciding near:** one side's positions at one point, moved by eps of its size; eps 0 is the
  fresh reviewer's case.
- **nearly orthogonal:** near's deviations with their part along far's taken out, then eps of far's put back.
- **shifted:** honest pairs moved by 1e2 to 1e9, each map in its own frame.
- **magnitudes:** each side scaled by 10^k, with k from -160 to 160, around the spread and value bands.

The eps ladder runs from 1e-4 down to about 3e-18 by half decades, and also takes 0.

## Result (`band_probe.out`)

| family | pairs | C refuses | C refuses, B keeps | B refuses, C keeps | B alone | fallback not C's bits | worst B-C both fit | tightest margin, B alone |
|---|---|---|---|---|---|---|---|---|
| honest (control) | 2000 | 0 | 0 | 0 | 2000 | 0 | 1.432e-15 | 2.13e+08 |
| coinciding far | 2320 | 97 | 0 | 0 | 383 | 0 | 2.526e-15 | 1.05 |
| coinciding near | 2320 | 101 | 0 | 0 | 379 | 0 | 1.016e-15 | 1.19 |
| nearly orthogonal | 2320 | 8 | 0 | 0 | 930 | 0 | 3.511e-16 | 1 |
| shifted | 1920 | 0 | 0 | 0 | 1384 | 0 | 8.911e-15 | 1 |
| magnitudes | 2704 | 627 | 0 | 0 | 583 | 0 | 1.127e-15 | 1.03 |

**PASS.** No pair where one refuses and the other doesn't. Every fallback is C's bits. The worst difference where both
fit is 8.911e-15, under 1e-12. In every family but the control, B decided pairs alone whose tightest test sat within
1.19 times its bound. A "1" in that column is 1.00 to three significant figures. In the worst-difference columns, the
worst over all both-fit pairs equals the worst over the pairs B decided alone, since a fallback is C's exactly.

**An earlier run, replaced before this one:** the same script with the eps ladder starting at 1e-6. It gave the same
verdict, but B decided only 59 and 61 pairs alone in the coinciding families, because a spread share is about eps^2 and
FIT_SHARE is 1e-12. That run tested "just inside the margin" too thinly. So I started the ladder at 1e-4 and added the
tightest-margin column, before calling the probe done. Its output was not kept.

## What it doesn't show

- **Multi-pair chunks.** Here each pair is a chunk of its own. A chunk of many pairs falls back whole when one pair
  fails, which can only add C's work. The chunk tests in `tests/swarm/test_maps_pair_fit.py` check that the values
  don't depend on the chunk size.
- **Margins a mutant moves.** Mutants are build step 4.
- **Any time.** Times come from the development run and the confirm.
