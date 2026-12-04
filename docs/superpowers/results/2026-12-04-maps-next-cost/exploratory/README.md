# Exploratory rows behind the next-cost spec's "Why" (not a measurement)

Serenity, 2026-12-04. These three files are kept byte for byte as they ran or printed, so a reader can recheck the
numbers the spec (`docs/superpowers/specs/2026-12-04-maps-next-cost.md`) quotes in "What the rows I have say". They
decide nothing.

- `direct_build_c.py`: a copy of `../../2026-12-03-maps-weigh-direct/direct_build.py` with its first line added and
  the closed form (`st.pair_similarity_closed`) in place of least squares at its three calls (the step copy's
  `place` and `assemble_similarity`, and the whole builds' graph_capped). Run once on the Mac, 2026-12-04 from 01:37:43
  to 01:38:55 UTC, at seed 9813 and 36,450 agents, under the memory watchdog at 3,072 MB and 900 s, one thread for the
  maths libraries, from an inline runner that called `swarm.watchdog.run_watched` and added the peak, the kill flag,
  the return code, the seconds and the one-minute load at the end to the row.
- `run_c_9813_36450.json`: that row. Both whole builds agree, the copy built the same Graph, its steps account for
  0.9967 of the copy's time, and the peak was 1,003.1 MB. The load at its end was 6.37 on the Mac's 16 cores (top
  showed XProtect, Codex, WindowServer and iTerm busy).
- `shares.txt`: each step's seconds and share of the build, for this row and for the registered Mac row with least
  squares (`../../2026-12-03-maps-weigh-direct/direct_mac.jsonl`, the same seed and size), printed by an inline
  script, and the estimate 0.26395 / 0.8231 = 0.3207 for the Pi.

Each of the nine steps neither arm changes that took any time (weigh_fallback took none) ran longer in this row than
in the least squares row, from 1.004 times as long (holders) to 1.210 (assemble_sort), and 1.069 for their total, so
the two rows ran on the same Mac under different loads, and their ratio is a hint, not a measurement. Three lines of
the script and of `shares.txt` are over 120 characters; they are left as they ran.
