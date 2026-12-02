# Review of draft 1 (`695a98b3`) of the maps glue design

A fresh reviewer agent, started on the Mac on 2026-12-02 for this draft alone, took no part in writing it. It worked
read-only and reran `sync.py` on development seeds only. Its verdict, whole, as it returned it (one HTML escape of
">" restored):

---

# Verdict: APPROVE WITH CHANGES

## Required changes

1. **No decided claim isolates the offsets stage.** The draft names three candidate sources of `sync`'s gain (sheaf rotations, log scales, global offsets) and says "any of them could carry the gain." Claim 2 (`A1`/`sync`) isolates rotations alone (A1 = tree, log, global — differs from `sync` only in rotations). Claim 3 (`A2`/`sync`) isolates scales alone (A2 = sheaf, tree, global — differs only in scales). Both are clean, well-controlled single-factor ablations: I traced `stages.py`'s implied edge set and confirmed tree/sheaf and tree/log operate over the identical ">=2-station" pair graph, so no connectivity/placement confound exists between the arms of either comparison. But no fit holds rotations=sheaf and scales=log while reverting offsets to tree, so nothing ever credits offsets relative to `sync`. The secondary `A3` (tree, tree, global) is compared only to `chain`, not to `sync`/`A1`/`A2`, and is explicitly "not decided on." If Claims 2 and 3 both fail (A1 ≈ sync, A2 ≈ sync), a reader has no registered way to learn whether `sync`'s whole edge over `chain` came from the offsets change alone. Add a fourth ablation (e.g. `A4` = sheaf, log, tree) and a matching claim, or state plainly that offsets' marginal contribution is left undecided by design and why that's acceptable.

2. **The exclusion rule's scope across agent counts is unstated.** Claim 4 pairs the same 20 seeds across 50/150/450 agents; Claims 1-3 use per-(agent-count, noise) cells. The exclusion rule ("fewer than 10 evaluated agents, or a fit raises") doesn't say whether a raise at one agent count (say 450) removes that seed from the 50- and 150-agent cells too. If it doesn't, Claim 4's "paired by seed" requirement silently breaks for that seed; if it does, a late-stage numerical failure at 450 agents (most likely, given the matrix sizes below) could shrink n for cells that otherwise looked fine. State explicitly which scope applies.

3. **The offsets solver for 450 agents is unspecified and untested against the dense baseline at scale.** `glue.py`/`sync.py` — the scripts the draft says the module reimplements — build the offsets system by one dense length-n row per *(pair, shared station)* triple and solve with `np.linalg.lstsq`. Using `placement.txt`'s measured overlap counts (176 pairs at 50 agents, 1536 at 150, radius 0.13) and a Poisson approximation for stations-per-agent (verified against the same table), I estimate roughly 13,000+ pairs and 110,000+ constraint rows at 450 agents; built the way `sync.py` builds them, that's on the order of 1-2 GB just for the dense design matrix — consistent with the draft's own "a dense one would need gigabytes." The draft's fix ("a sparse solver") names no algorithm, no tolerance, and is mentioned only in the Memory bullet, not committed as part of the registered method. Since every prediction is grounded in the dense development numbers, pin down the actual method before registering, and add an instrument check that it agrees with a dense re-solve at a non-trivial, non-zero noise level at some N between 50 and 450 (e.g. 150, kept inside development, spending no new seeds) — the registered "Zero-noise control" already runs at 450 agents, but only at noise 0, which is the best-conditioned case and the least likely to expose a sparse method's divergence from the dense one.

## Optional suggestions

4. State a reason for "fewer than 10 evaluated agents" and "18 of 20 kept" — defensible as pre-registered judgment calls, but currently bare numbers.
5. Note explicitly that Claim 4b's primary is a difference of two paired log-ratios (an interaction term), not a single paired log-ratio as the earlier general definition states; it's already spelled out in formula form, so this is a clarity nicety only.
6. Record the pair count and offsets-row count per run as a secondary measure at 450 agents, so a reader can see how close the Memory check ran to its limit rather than only a pass/fail.

## What I checked, and how

- Read the draft, the README and its five scripts/outputs, the forced-preregistration spec, and `swarm/independence.py` in full.
- Re-ran `sync.py` (50 agents, seeds 3300-3304) with the specified venv and `sheaf_core` path; output matched `sync.txt` digit-for-digit.
- Hand-recomputed chain/sync and chain/{lsq,eig} ratios from `sync.txt`'s raw numbers against the README's claimed ranges at noise 1e-4, 1e-3, 1e-2 ("1.1-5.8", "1.2-4.9", "1.2-2.7", "3.6-64") — all matched.
- Recomputed the bootstrap's Bonferroni quantile indices by hand for m=33 (entries 7 and 9992) and confirmed they match the forced-preregistration precedent's own worked indices for m=32 — the quantize-to-10000 discretization makes them coincide, not a bug.
- Confirmed 9+9+9+3+3 = 33 intervals as claimed.
- Traced `glue.py`/`sync.py`/`shrink.py` to confirm `chain`/`sync`/`A1`/`A2` never touch `sheaf_core` (only `lsq`/`eig`, which aren't among the four registered fits) — consistent with "`sheaf_core` is not a dependency."
- Confirmed all four fits share the identical ">=2-station" pair graph for rotations/scales, so placement/connectivity can't differ between them — answers the "which agents each fit places" confound question negatively (no confound there).
- Traced that fitting over "every agent placed in its own world" while evaluating only the fixed 50-agent evaluated set is deliberate (needed for Claim 4's "more maps help the same core" question), not a bug.
- Grepped the repo for seeds 6000-6019 and 3000-3304 outside the cited files, and read `b.json`/`forced.json`'s seed offsets (0/1000, 400/1400) — found no collisions, supporting the draft's "unused" claims.
- Confirmed `swarm/maps/` does not yet exist — the draft is pre-implementation, as its own framing states.
- Estimated the 450-agent offsets system's row/pair count from `placement.txt`'s measured overlap counts (quadratic extrapolation, cross-checked two ways).

**Untested:** the as-yet-unwritten module itself (`world.py`, `stages.py`, `fits.py`, `analysis.py` under `swarm/maps/`); the 150- and 450-agent worlds and any ablation (A1/A2) numerically, per the memory-bound instruction; `placement.py`/`detection.py` were read and cross-checked against their `.txt` outputs but not re-run (their own grids include 150 agents, outside the bound I was given); the sheaf_core conformance test (not merged); anything on seeds 6000-6019 (explicitly off-limits).
