# Partial maps in agents' own frames: the ceiling, before any design

2026-12-02, Serenity, on the Mac (bounded: about 30 s and 300 MB in all). This counts what can be determined, not how
well, so no outcome is measured. The seeds (3000 to 3004, 3100 to 3102) were not used before.

## Why this, and the model

Andy's section 5: "if you ask one person to draw a world map it will be kinda shitty, but 100k gets you a pretty good
world map". The glue design (`2026-12-02-swarm-glue-design.md`) found the sheaf's only door in the swarm is agents'
accounts in their own terms. The carried `sheaf_core` has vector sheaves, gluing and holonomy, and the standard's
`vector-frames-*` known answers. Its standard says it "does not say where maps come from". Here the maps come from
partial maps that overlap.

- **The world.** 400 stations uniform in the unit square. Each agent maps the stations within radius r of a random
  centre, in its own similarity frame: true position = z p + w, with z and w complex, a random rotation, a scale
  from 0.5 to 1.5, and an offset.
- **The sheaf.** A station two maps share gives one linear constraint, z_a p_a + w_a = z_b p_b + w_b. So the frames
  form a vector sheaf: R^4 per agent and R^2 per shared station. Its nearest global section is global least squares
  over every constraint.
- **The plain method.** A pair sharing 2 or more stations pins its relative frame. Pairwise alignment places the
  clusters joined by such pairs. A pair sharing 3 or more stations can also check itself, since a distorted map
  leaves a residual. A pair sharing exactly 2 fits any two maps exactly (4 equations, 4 unknowns), so it can't.

## Placement (`placement.py`, `placement.txt`)

The global method pins agent a to an anchor when, in the null space of the sheaf Laplacian, a's block is a function
of the anchor's. Its gain over pairwise alignment is at most 2.8 agents of 150 (radius 0.09), and +1.0 of 50 at the
same radius. It is 0 below the point where maps connect, and 0 or near 0 above it. Of the overlapping pairs, 14% to
66% share exactly one station, but those links rarely add up to a frame that pairwise alignment misses.

## Detection (`detection.py`, `detection.txt`)

For each agent with 2 or more stations, its map is distorted (Gaussian, 0.05) and the rest kept exact. Two questions:
- Does any partner sharing 3 or more stations show a residual (pairwise)?
- Does the distortion remove the consistent frames (global: the Laplacian's nullity drops)?

Hand-built controls come first, and each gives the wanted answer:
- placement: C sharing 1 station with each of A and B is pinned globally only;
- a triangle of 2-station overlaps: the distortion is seen globally, not pairwise;
- a pair sharing 4 stations: seen by both.

Over 3 seeds, a distortion was seen globally only for 1 of 150 agents (50 agents, radius 0.09) and 3 of 300 (100
agents, 0.09), and never at radius 0.13. Pairwise checks saw none that the global method missed.

## What it says (my judgement)

- **In a world of random overlapping patches, the sheaf's structural ceiling is close to a tie by construction.**
  Overlaps big enough to connect maps are mostly big enough to check pairwise. The twisted case, where every pair
  fits and the loop doesn't, needs overlaps of exactly 2 around a loop, and here it is rare.
- **What's left is accuracy.** Under noise, using every overlap at once averages over loops, where chained pairwise
  alignments accumulate error along the chain. That is global least squares. I first wrote here that `sheaf_core`
  against a direct least-squares solver is "the same answer by construction". The check below says it is not, and
  that sentence was wrong; see "Gluing noisy maps".
- **A world where landmarks are sparse could open it.** There, maps would share 2 landmarks with each neighbour by
  design, the case the controls show only the global method sees. Whether that world is Andy's picture, or one built
  to make the sheaf win, is the question to settle before any spec.

## Gluing noisy maps (`glue.py`, `glue.txt`), a correction

Added the same day, after the claim above was posted (`ea10c96f`). Seeds 3200 to 3202, 50 agents, radius 0.13, one
anchor (the agent with the most 2-station partners). The error is the RMS station position after the best similarity
to the truth, over the agents the chain places. `sheaf_core.py` is the one at `1d3680e6` (its sha256 is printed).

- **Control:** at noise 0, the chain and least squares are both at about 1e-14, and `sheaf_core`'s H0 holds a frame.
- **`sheaf_core`'s H0 holds no frame once there is any noise.** At its default tolerance, the anchor's block of the H0
  basis has rank 2 at every noise level from 1e-6 up, in all three seeds. My reading, not checked against the basis:
  what survives is the gauge where every scale is 0 and every offset the same, which fits any data. So `glue()`
  and H0 answer whether maps glue exactly, and the nearest exact section. Noisy maps need the near-null space of the
  coboundary with a gauge fixed, which is least squares on `sheaf_core`'s coboundary, not its H0.
- **Least squares against the chain, error ratio chain / lsq per seed:**
  - noise 1e-6: 32, 3.0, 5.6;
  - noise 1e-4: 32, 2.3, 5.6;
  - noise 1e-3: 6.5, 0.71, 5.8;
  - noise 1e-2: 1.08, 0.96, 2.2.

  Global least squares is better at low noise in every seed. At 1e-3 and above it loses in one seed.

What it says (my judgement):
- The sheaf's coboundary is the right structure for many partial maps: one block per shared station, built from the
  maps themselves. Using every overlap at once gives a measured gain over chaining at low noise.
- The solver that earns it is plain least squares. `sheaf_core`'s exact H0 can't produce it. The kernel keeps a
  place as the coboundary's builder and the exact-gluing check; it does not glue noisy maps.
- Anchored least squares shrinks other frames' scales toward the zero-scale gauge, which may be why it loses at
  higher noise in one seed. Untested when written; tested in the next section.

## The shrink guess, tested (`shrink.py`, `shrink.txt`)

This is a diagnosis on the same seeds and world as `glue.py`, not a registration. All fits use the agents the chain
places. A second global fit, `eig`, has no anchor: it eliminates the offsets and takes the smallest eigenvector of the
scales' quadratic form, with the scales normalized so the zero-scale gauge is excluded. Scale ratio = fitted scale
over true scale after the best similarity to the truth, as a geometric mean over agents 1 hop from the anchor and
over agents 3 or more hops away.

- **Control:** at noise 0, every ratio is 1.000 and every error is below 1e-11.
- **The guess holds at noise 1e-2.** Anchored least squares shrinks far agents and inflates near ones. Ratios
  (1 hop, 3+ hops): 1.33 and 0.15; 1.76 and 0.28; 1.12 and 0.88. At 1e-3 the gradient is small (1.06 and 0.97;
  1.06 and 0.98; 1.00 and 1.00), and at 1e-4 it is absent.
- **At noise 1e-3, the anchor-free fit beats chaining in all three seeds:** 13, 1.7 and 5.1 times lower error. That
  includes seed 3201, where anchored least squares lost to the chain. Against anchored least squares, it is 2.0 and
  2.4 times lower in two seeds, and 1.14 times higher in the third. Its scale ratios are within 2% of 1.
- **At noise 1e-2, the anchor-free fit is the worst of the three in every seed** (0.236, 0.390, 0.177 against the
  chain's 0.227, 0.179, 0.091). Its scales collapse too (as low as 0.009 in seed 3201).

What it says (my judgement):
- Both global fits minimize residuals measured in the glued frame, so shrinking scales buys a smaller residual. The
  anchor puts that shrink on far agents; normalizing the scales moves it but doesn't remove it at high noise. The
  chain fits each pair's scale on its own, so it has no such trade.
- So "all overlaps at once" gains up to noise 1e-3 with the right gauge, and at 1e-2 neither linear global fit is
  safe. A fit whose residual can't shrink with scale is the next candidate, untested.
- A design that adopts `eig` or any later fit must register on fresh seeds. These seeds now hold the fits' choice.

## A fit that can't shrink: synchronization (`sync.py`, `sync.txt`)

The seeds are development seeds 3300 to 3304, declared in the script before its first run. They choose among fits
and are spent by it, so a registration draws from a range none of these scripts has used. The world, the chain's
placed agents and the error are as in `shrink.py`. `sync` works in four steps:
1. Each pair sharing 2 or more stations gives its relative frame by pairwise least squares.
2. Rotations come from the top eigenvector of the connection Laplacian's matrix: a sheaf of complex lines on the pair
   graph, with the pairwise rotations as its maps.
3. Log scales are solved by least squares, so no scale can reach 0.
4. Offsets are solved by least squares over every shared station, with the scales fixed.

- **Control:** at noise 0, all four fits are below 5e-12.
- **`sync` beats chaining in all 15 cells from noise 1e-4 to 1e-2:**
  - at 1e-4: 1.1 to 5.8 times lower error;
  - at 1e-3: 1.2 to 4.9 times;
  - at 1e-2: 1.2 to 2.7 times.
  At 3e-2 it beats chaining in 4 of 5 seeds.
- **At noise 1e-2, `sync` has the lowest error of the four fits in all 5 seeds.** At that noise both linear global
  fits lose to the chain in most seeds, as on the spent seeds.
- **At low noise the linear fits are better.** At 1e-4, `lsq` or `eig` is best in all 5 seeds, at 3.6 to 64 times
  below the chain. At 1e-3, `sync` is best in 2 seeds and `eig` in 3.
- **At 3e-2 every fit's error is 0.20 to 0.38 on a unit square,** so no map is left to glue.
- `sync`'s scale ratios at 1e-2 run from 0.62 to 1.27. It shrinks far less than `lsq` did, but its scales aren't
  exact.

What it says (my judgement):
- This is the first fit in this work whose core is a sheaf object, the connection Laplacian, and that beats the plain
  method where the linear fits failed. It holds on development seeds only.
- Untested: whether the gain comes from step 2 (the sheaf) or step 3 (log scales). The design draft should register
  an ablation that swaps each step for the chain's, on fresh seeds, before the sheaf is credited.
- No one fit wins at every noise level. The draft should register the noise bands and let a tie or a loss in any band
  be written down.
