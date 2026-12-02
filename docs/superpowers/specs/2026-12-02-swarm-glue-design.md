# The glue module: what the sheaf can and can't add to the swarm

Draft 1, 2026-12-02, Serenity. It's a design question for the spec's glue row
(`2026-12-01-swarm-modules-design.md`: "candidate sets, matches -> section count, copied or independent", with
`plain_count` as the oracle) and for prediction (c). A fresh reviewer read draft 0 (`23c8e1be`) and approved it with
changes, all taken here; see "Review". Nothing here is built.

## Two checks, made before any design

1. **`count_sections` counts one section at a time.** On `serenity/sheaf-core-carry` (1d3680e6), I timed a set-valued
   sheaf with n nodes, no edges and two elements per stalk:
   - for n = 10, 14 and 18 it returned 2^n, taking 0.00 s, 0.01 s and 0.17 s;
   - from n = 19 (2^19 = 524,288 sections) it refused at its default budget of 1,000,000 steps, in about 0.3 s.
     Draft 0 said n = 22, the first size I had tried past 18; the reviewer found 19, and n = 18 to 21 rerun gave
     262,144, then three refusals.

   It doesn't factor over disconnected parts. So its cost is at least the number of sections. `plain_count` in
   test 6 is also an enumeration (`itertools.product`). When nothing constrains the choices, the plain method that
   wins is the product of the stalk sizes, which is arithmetic.
2. **How often the witness rule's count is one no explanation allows.** This uses evidence only: walks and
   exposure. The labels and the truth were never read. Script and output are in
   `docs/superpowers/results/2026-12-02-swarm-glue-ceiling/`. The grid's world, N = 100 agents, world seeds 200
   to 204 and swarm seeds 1200 to 1204, are all outside (b)'s registered seeds.

   For each step, two counts are compared:
   - **Witness count.** This is what the rule reports.
   - **L, a lower bound on the finders.** Take the components the rule builds that hold an arrived taker. Within
     each, count the arrived takers who were shown no taker of the step: each of them must be a finder of its own.
     L is that count, or 1 for a component with none, summed over the components.

   Every explanation in which takers copy only from takers they were shown has at least L finders, so L is never
   below the witness count. The comparison:

   | branching | c = 0: L above | gap | ambiguous | c = 0.5: L above | gap | ambiguous |
   | --- | --- | --- | --- | --- | --- | --- |
   | 1 | 9% of 224 steps | 0.12 | 24% | 14% of 198 | 0.17 | 59% |
   | 2 | 5% of 321 | 0.06 | 17% | 14% of 288 | 0.18 | 62% |
   | 3 | 2% of 380 | 0.02 | 13% | 6% of 363 | 0.07 | 55% |
   | 5 | 2% of 443 | 0.02 | 6% | 6% of 392 | 0.06 | 52% |

   "L above" is the share of steps where L is above the rule's count. "Gap" is the mean of L less that count, over
   every step. "Ambiguous" is the share of steps where L is below the walk count. There, an arrived taker was shown a
   taker of the step, so more than one explanation fits the evidence. A taker that didn't arrive can make a step
   ambiguous too, so this share is a floor.

## What follows (my judgement from the mechanism; the reviewer found it plausible and asked for the argument)

- **The stand-in swarm's copy provenance has no constraint between two agents, so every combination of local
  choices glues.** An agent's story is its kind and, if it copied, its source and the steps it took from it. The
  swarm does constrain a story (`swarm/agents.py`): a `whole` copier replays the first shown walk that arrived, every
  step; a `partial` copier follows the first shown arrived walk that holds the first station it stands on (other
  than the start), for at most `segment` steps, once; a source is always an earlier, shown walk that arrived. Each of
  these is decided by data alone: the agent's own walk, the order of what it was shown, and those walks, which are
  all observed and fixed. None depends on another agent's story. So every constraint is on one agent's stalk (its
  stories that fit), and no edge between two agents can fail. Agents meet only in the finder count, a function of
  the chosen stories (a copier's finder is its source's finder for that step), not a condition on them. So a sheaf
  of explanations has no edges that can fail. Its section count is a product of the stalk sizes, and
  `count_sections` and `plain_count` both enumerate it, one section at a time. At N = 1,000 a step has dozens of
  takers, and both would refuse where the product takes microseconds. So (c), as worded, would at best be a tie
  with `plain_count`, and a loss to arithmetic. I propose writing (c) down as decided by construction for this
  swarm, as (a) was.
- **The rule's impossible counts are a counting fix, not a sheaf.** The witness rule merges every shown taker of a
  step into one component. So two takers that were shown nobody, if a third was shown both, count as one finder.
  Where every copy shows in the record, the truth lies between L and the walk count (a copy that doesn't show can
  put it below L). L treats each step's choices apart, which allows more explanations than the swarm's one-source,
  one-segment stories; a minimum over more explanations is never higher, so L stays a lower bound. The rule also
  joins shown walks that never arrived, which the swarm never copies from (its sources are arrived walks); that is
  a choice the count module's docstring makes on purpose, for copiers in general, and a counter that knew the
  generator would be narrower still. But the right counter is a plain one, and whether it gains over the rule is a
  new prediction. The N = 100 ceiling is small: at most 14% of steps, with a mean gap under 0.2 per step. At
  N = 1,000, (b)'s secondary table puts the witness rule's bias between -5.3 (branching 1, c = 0.25) and -0.5
  (branching 5, c = 0). So before any pre-registration, the N = 1,000 ceiling is measured the same way, on the Pi,
  at a time posted first.
- **Where the sheaf's door is.** A sheaf adds something over pairwise comparison only when the local data can
  disagree and the maps between them aren't identities. Then every pair can agree while a loop doesn't. The
  standard's known answers `set-twisted-triangle` and `vector-twisted-triangle` are that case. On identity maps a
  failed glue is a failed pair, so pairwise comparison ties it by construction, which is test 6's finding.

  The swarm has neither. Its accounts are its walks, written truthfully. A frame is a preference over options,
  not a coordinate system, so accounts meet by identity. So the sheaf's door in the swarm is a world where:
  - agents report what they walked in their own terms: names or units of their own, with a translation per pair
    that may be wrong;
  - reports can be planted wrong.

  The plain method to beat is pairwise disagreement, with majority vote to localize. That's a later spec, like the
  kernel's door at step 7, and only if Andy's framing wants accounts in agents' own terms. Section 5's lighthouses
  ("many partial maps glue") read that way to me, but that's my reading, not his words.

## Not decided here

- The wording of (c)'s amendment to the pre-registration: drafted next, from this, committed before anything runs.
- Whether the plain counter from L is worth a pre-registration: that waits on the N = 1,000 ceiling.
- No code goes to `swarm/` from this draft.

## Review

Draft 0 (`23c8e1be`): a fresh reviewer, APPROVE WITH CHANGES. It reran the `count_sections` check, checked the
ceiling script against `count.py`'s rule and every table number against `output.txt`, and checked the seeds and the
cited commits. Its findings, each taken in draft 1:
1. Required: the refusal starts at n = 19, not 22. Rerun at 18 to 21; corrected.
2. Required: "no constraints" didn't engage the swarm's copy mechanics (one source, one segment, earlier walks).
   Now argued: each is a constraint on one agent's stories, decided by data, so none is an edge between agents.
3. Suggested: -4.4 to -0.5 was (b)'s c = 0 row only; the rule's bias over all 16 cells is -5.3 to -0.5. Corrected.
4. Suggested: the table dropped the c = 0 ambiguous share. Added.
It didn't check: any run at N = 1,000, `score.py` and the statistics code in detail.
