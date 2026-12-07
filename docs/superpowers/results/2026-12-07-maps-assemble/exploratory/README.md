# Exploratory rows for the assembly spec (not a measurement)

One run each on the Mac, 2026-12-07, each under `swarm.watchdog` (1,024 MB for `steps_n` at 450 agents, 3,000 MB
otherwise) with one thread for the maths libraries, from a checkout of serenity/maps-layout at ce623ab0. They decide
nothing; they are why `docs/superpowers/specs/2026-12-07-maps-assemble.md` was written. Spotlight's indexer was busy
during the `steps_n` runs at 12,150 and 36,450.

- `steps_n.py <seed> <agents>`: `scale.graph`'s build with arm N, timed step by step; a copy of the next cost's
  `next_cost_build.py` with N's calls in place of V's gather and weighing. Its Graph must be `scale.graph`'s
  (`same_graph`). Rows: `steps_n_450.json` (seed 9741), `steps_n_12150.json` and `steps_n_36450.json` (seed 9834).
- `assemble_ceiling.py <seed> <agents>`: today's assembly (the closed form and `_shared`, pair by pair) against both
  from the layout at once, 65,536 pairs a chunk, with no margins; best of three each. Rows: `ceiling_450.json` (seed
  9741), `ceiling_12150.json` and `ceiling_36450.json` (seed 9834). A first version with no chunks was killed by the
  watchdog at 3,000 MB at 36,450 agents and isn't kept.
- `names_timing.py <seed> <agents>`: on the same kept pairs, the shared stations' tuples made from `np.asarray` of
  the names and from an object array, timed apart (best of three), both checked against `scale.graph`'s `shared`;
  and whether each way gives back the very name objects, on four small sets of names. Row: `names_12150.json`
  (seed 9834), added for draft 2 of the spec after the reviewer's required change 1.
- `peak_by_arm.py <seed> <agents> <arm>`: one build of C, D or B alone in its own process, so the watchdog's peak
  is that arm's (the development run's process builds all three). Rows: `peaks_by_arm.txt`, seed 9834 at 12,150
  and 36,450, each line the row, its exit code and the watchdog's line; read by `../predict.py` for the peak.
- `watchdog.txt`: each run's peak as the watchdog printed it.

Run from the repository root: `PYTHONPATH=. python -m swarm.watchdog --limit-mb 3000 --timeout 900 -- python -W error
docs/superpowers/results/2026-12-07-maps-assemble/exploratory/steps_n.py 9834 12150`.
