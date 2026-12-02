# The glue module: what the sheaf can and can't add to the swarm

Draft 0, 2026-12-02, Serenity. It hasn't been reviewed. It's a design question for the spec's glue row
(`2026-12-01-swarm-modules-design.md`: "candidate sets, matches -> section count, copied or independent", with
`plain_count` as the oracle) and for prediction (c). A fresh reviewer reads it before anything here is built.

## Two checks, made before any design

1. **`count_sections` counts one section at a time.** On `serenity/sheaf-core-carry` (1d3680e6), I timed a set-valued
   sheaf with n nodes, no edges and two elements per stalk:
   - for n = 10, 14 and 18 it returned 2^n, taking 0.00 s, 0.01 s and 0.17 s;
   - for n = 22 it refused at its default budget of 1,000,000 steps, after 0.32 s.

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

   | branching | c = 0: L above | c = 0: gap | c = 0.5: L above | c = 0.5: gap | c = 0.5: ambiguous |
   | --- | --- | --- | --- | --- | --- |
   | 1 | 9% of 224 steps | 0.12 | 14% of 198 | 0.17 | 59% |
   | 2 | 5% of 321 | 0.06 | 14% of 288 | 0.18 | 62% |
   | 3 | 2% of 380 | 0.02 | 6% of 363 | 0.07 | 55% |
   | 5 | 2% of 443 | 0.02 | 6% of 392 | 0.06 | 52% |

   "L above" is the share of steps where L is above the rule's count. "Gap" is the mean of L less that count, over
   every step. "Ambiguous" is the share of steps where L is below the walk count. There, an arrived taker was shown a
   taker of the step, so more than one explanation fits the evidence. A taker that didn't arrive can make a step
   ambiguous too, so this share is a floor.

## What follows (my judgement from the mechanism, until a reviewer checks it)

- **The stand-in swarm's copy provenance has no constraints, so every local choice glues.** A taker of a step either
  found it or had it from one of the takers it was shown. Nothing in walks or exposure rules out any combination of
  these choices. So a sheaf of explanations has no edges that can fail. Its section count is a product, and
  `count_sections` and `plain_count` both enumerate it, one section at a time. At N = 1,000 a step has dozens of
  takers, and both would refuse where the product takes microseconds. So (c), as worded, would at best be a tie
  with `plain_count`, and a loss to arithmetic. I propose writing (c) down as decided by construction for this
  swarm, as (a) was.
- **The rule's impossible counts are a counting fix, not a sheaf.** The witness rule merges every shown taker of a
  step into one component. So two takers that were shown nobody, if a third was shown both, count as one finder.
  Where every copy shows in the record, the truth lies between L and the walk count (a copy that doesn't show can
  put it below L). But the right counter is a plain one, and
  whether it gains over the rule is a new prediction. The N = 100 ceiling is small: at most 14% of steps, with a
  mean gap under 0.2 per step. (b)'s registered bias at N = 1,000 runs from -4.4 to -0.5. So before any
  pre-registration, the N = 1,000 ceiling is measured the same way, on the Pi, at a time posted first.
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

- Whether to rewrite (c) or drop the glue row: that's the reviewer's read, then the spec's amendment.
- Whether the plain counter from L is worth a pre-registration: that waits on the N = 1,000 ceiling.
- No code goes to `swarm/` from this draft.
