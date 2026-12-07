# Arm D's mutants

Decision 3 of `docs/superpowers/specs/2026-12-07-maps-assemble.md`: every guard D adds is mutated. `mutants.py` makes
22 one-line changes to `swarm/maps/partners.py` and `swarm/maps/layout.py`, each in a fresh copy of the committed
tree (`git archive HEAD`), run in its own process and session under the memory watchdog (3,000 MB) by the assembly,
pair fit and layout tests. A control copy with no change runs first and must pass.

- **Run 1** (`mutants-run1.out`, at 2bfe0a6a, 17:10:21 to 17:11:31 UTC on 2026-12-07): control 159 passed; 17
  killed, 3 survived (m06, m15, m16), 2 not applied. m03 and m04's text also matched N's weighing at partners.py line
  141, so the script refused them; the committed script differs from the one that ran only in those two `old`
  strings, made unique to the fit's line.
- **m15 and m16** loosened the row checks from strictly increasing to never decreasing. No test repeated a code in a
  row; 792d5b4d adds that case on both sides.
- **Run 2** (`mutants.out`, at 792d5b4d, 17:12:14 to 17:13:17 UTC): control 161 passed; 21 killed, 1 survived (m06).

**m06 survives, written down.** In `_sums_at_once`, `sizes.min() < 2` made `< 1` lets a pair with one station reach
the sums. Its one far position minus its own mean (that position over 1) is exactly 0, or NaN for an infinite one, so
sxx fails `sxx >= SPREAD_LOW` (1e-300) and the chunk goes to the closed form, which refuses the pair. That is the
same refusal: under m06 the test of a pair sharing one station passed, refused by the closed form's message (the
algebra is my reading; the test is the check). The guard stays: it keeps a pair with no stations out of
`np.add.reduceat` (m07, removing it, is killed) and it states the rule. B's own check in `_chunk_at_once` is
unchanged and was mutated in the pair fit spec's run.

## scale.graph's call, after decision 6 (`mutants_scale.py`, `mutants_scale.out`)

When D kept its place, `scale.graph` was made to pass fitting "layout" (bc5be27f, tests first: red on the old call,
3 failed). Five mutants of the arguments it passes, run at cf462a1d after a control (18 passed): fitting "each",
"at_once" and not passed; weighing V; least squares. All five killed. "at_once" builds D's Graph bit for bit, so no
Graph comparison can kill it; only the test that `layout.fitted` runs and B's gather doesn't did (16 passed, then 1
failed).
