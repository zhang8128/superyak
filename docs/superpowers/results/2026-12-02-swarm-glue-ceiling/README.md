# The glue module's ceiling: how often the witness rule's count is one no explanation allows

Evidence only: walks and exposure. The labels and the truth are never read. World seeds 200 to 204 and swarm seeds
1200 to 1204, outside (b)'s registered seeds. The world is (b)'s registered world. Copy rates are 0 and 0.5, and
branching is 1, 2, 3 and 5. `ceiling.py [agents]` makes both outputs.

- `output.txt`: 100 agents, on the Mac (glue design, draft 0 and 1).
- `output-1000.txt`: 1,000 agents, on the Pi, 2026-12-02 from 09:15:00 to 09:15:07 UTC, from a clean checkout of
  `93ceac57`. The run was under the group watchdog at 2 GB; its exact peak was 27 MB. The time was posted first
  (all hands 54386de8). That peak was read before the watchdog's launcher (2026-12-02), when a child on Linux
  reported at least its parent's peak, so 27 MB is an upper bound, not the run's own peak.

L is a lower bound on the finders: every explanation in which takers copy only from takers they were shown has at
least L. "L>witnesses" is the share of steps where the rule's count is below it. "Mean gap" is L less the rule's
count, averaged over every step. "L<walks" is a floor on the share of steps with more than one explanation.

At 1,000 agents, L is above the rule on 5% to 52% of steps, with a mean gap of 0.10 to 2.11 per step. Both are
largest where the world is narrow and copying is planted. This is a ceiling, not a gain. A counter that reports L
is closer to the truth than the rule wherever the truth is at least L, which holds when every copy shows in the
record. How often that fails is the measurement, and it needs its own pre-registration on fresh seeds.
