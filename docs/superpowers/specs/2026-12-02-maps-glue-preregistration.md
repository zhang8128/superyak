# Pre-registration: many partial maps, glued by a sheaf of rotations against chaining

Registered 2026-12-02 (UTC) by Serenity, on `serenity/swarm-phase-2`. A fresh reviewer read draft 1 (`695a98b3`) and
approved it with changes, all taken here; see "Review". It approves in Andy's place (station law, section 3). This
text is committed alone before any module, analysis code or run of the grid. After that commit nothing here changes,
except by an amendment committed before the run it governs, saying what changed and why.

Its parents:
- Andy, timeloop section 5: "if you ask one person to draw a world map it will be kinda shitty, but 100k gets you a
  pretty good world map".
- The glue design `2026-12-02-swarm-glue-design.md`: the sheaf's only door in the swarm is agents' accounts in their
  own terms.
- The evidence: `docs/superpowers/results/2026-12-02-swarm-maps-ceiling/README.md` (commits `a7e33b85` to
  `febbeffb`). Its four findings:
  - In random-patch worlds the sheaf's structural ceiling is near a tie.
  - `sheaf_core`'s H0 holds no frame under noise.
  - Linear global fits shrink scales at noise 1e-2.
  - `sync` beat chaining in 15 of 15 development cells.

## The question

Agents draw partial maps of one world, each in its own frame (rotation, scale, offset), with noise. Three questions:
- Does gluing them with a sheaf of rotations (`sync`) give a better world map than chaining pairwise alignments?
- Is the gain the sheaf's, or another stage's?
- And Andy's: does the glued map get better as more people draw the same world, faster than the chain's does?

## Why it can fail, and how

- **The development gain was on 50 agents only, over 5 seeds.** At 150 and 450 agents it is untested.
- **The gain may not be the sheaf's.** `sync` has three stages: rotations from the connection Laplacian, log scales
  by least squares, and offsets by least squares over every shared station. Any of them could carry the gain. Three
  ablations each swap one stage for the chain's, so each stage is credited or not on its own.
- **More agents could add little.** The chain also gets shorter paths as partners grow. Claim 4b can fail by the
  chain improving as fast as `sync`.

## The world

- **Stations:** 400, uniform in the unit square, from `numpy.random.default_rng(seed)`.
- **Agents:** agent i draws everything from `numpy.random.default_rng([seed, i])`:
  - a centre, uniform in the square;
  - a frame: rotation uniform on the circle, scale uniform on 0.5 to 1.5, offset uniform in the square;
  - noise.

  Its map holds every station within radius 0.13 of its centre, in its own frame (true = z p + w), plus complex
  Gaussian noise of standard deviation `noise` per coordinate. So the 50-agent world is the first 50 agents of the
  150-agent world, which is the first 150 of the 450-agent world: the same world, drawn by more people.
- **Anchor and evaluated agents:**
  - The anchor is the agent of the 50-agent world with the most partners sharing 2 or more stations there (ties: the
    lowest index).
  - The evaluated agents are those the chain places from the anchor in the 50-agent world.
  - The same anchor and the same evaluated agents are used at 150 and 450 agents. Adding agents only adds overlaps,
    so every evaluated agent is still placed.

## The fits

Each fit is three stages, each with two versions. Every fit uses every agent placed in its own world, and only the
evaluated agents' error counts.
- **Rotations:**
  - *tree*: the product of pairwise rotations along the chain's breadth-first tree of pairs sharing 2 or more
    stations;
  - *sheaf*: the top eigenvector of the connection Laplacian's matrix on those pairs.
- **Scales:**
  - *tree*: the product of pairwise scales along the same tree;
  - *log*: least squares on log scale differences over every such pair, with the anchor at 0.
- **Offsets:**
  - *tree*: along the tree, a child's offset is its parent's offset plus the parent's fitted scale-and-rotation
    times the pairwise offset, with the rotations and scales from the fit's own stages;
  - *global*: least squares over every shared station (pairs sharing 1 station included), with the rotations and
    scales fixed and the anchor at 0. Solved exactly, by its normal equations: the matrix is the graph Laplacian
    weighted by shared-station counts, with the anchor's row and column removed, solved by `scipy.sparse.linalg`'s
    `spsolve` (a direct sparse solver, no iteration and no tolerance). Its right-hand side is summed per agent, so
    the per-station system is never built.

| Fit | Rotations | Scales | Offsets | Role |
|---|---|---|---|---|
| `chain` | tree | tree | tree | the plain method |
| `sync` | sheaf | log | global | the structure |
| `A1` | tree | log | global | `sync` without the sheaf |
| `A2` | sheaf | tree | global | `sync` without log scales |
| `A4` | sheaf | log | tree | `sync` without global offsets |

`chain` equals `glue.py`'s chain exactly; an instrument check holds that.

## Grid

- **Agents:** 50, 150 and 450, with nested worlds.
- **Noise:** 1e-4, 1e-3 and 1e-2. Noise 3e-2 left no map in development, with every fit's error 0.20 to 0.38.
- **Runs:** 20 per cell, at seeds 6000 to 6019. No maps script has used them. The swarm grids used 0 to 19,
  400 to 419, 1000 to 1019 and 1400 to 1419, and the maps scripts 3000 to 3304.

That is 9 cells and 180 runs, with five fits each.

## Per run, and the primary

Per run and fit, the error is the RMS station position over the evaluated agents' stations, after the best
similarity to the truth. The primary is the paired log ratio between two fits in the same run,
log(error of X / error of Y). It is above 0 when Y is better. Claim 4b's primary is a difference of two such paired
log ratios, an interaction, per seed.

Per comparison and cell:
- the mean over runs;
- its 95% bootstrap interval;
- its corrected interval at 1 - 0.05/42 (42 registered intervals): with 10,000 resamples, the sorted means' entries
  5 and 9994, by `swarm/independence.py`'s quantile rule.

The bootstrap is as in `swarm/independence.py`: 10,000 resamples, a fresh `random.Random(0)` per cell, and one draw
shared by every comparison in the cell.

## Claims tested, and nothing else

- **Claim 1, structure over plain:** log(chain / sync) has its corrected interval above 0, in each of the 9 cells.
- **Claim 2, the sheaf stage:** log(A1 / sync) has its corrected interval above 0, per cell. The sheaf stage is
  credited in the cells where this holds, and only there.
- **Claim 3, the log-scale stage:** log(A2 / sync), per cell, the same way.
- **Claim 5, the global-offsets stage:** log(A4 / sync), per cell, the same way.
- **Claim 4, more maps:** per noise level, over the 20 runs paired by seed.
  - 4a: sync's error falls from 50 to 450 agents, so log(sync at 50 / sync at 450) is above 0, corrected.
  - 4b: it falls more than the chain's, so log(sync50 / sync450) - log(chain50 / chain450) is above 0, corrected.

That is 9 + 9 + 9 + 9 + 3 + 3 = 42 intervals. A cell or band that fails, or ties (interval across 0), is written down as
such.

## Predictions

These are reasoned from the mechanism. Only Claim 1 at 50 agents has development evidence (15 of 15 cells, seeds
3300 to 3304), and that is my judgement:
- **Claim 1 holds in all 9 cells.**
- **Claim 2 holds in all 9 cells.** Chained rotation errors add along the hops; the connection Laplacian averages
  over the loops.
- **Claim 3 holds in all 9 cells,** by the same argument for scales.
- **Claim 5 holds in all 9 cells,** by the same argument for offsets.
- **Claims 4a and 4b hold at all 3 noise levels.** The chain uses one tree, so extra partners shorten its paths but
  average nothing.

## Secondary, reported and not decided on

- each fit's error per cell (geometric mean);
- `sync`'s scale ratios at 1 hop and at 3 or more hops, as in `shrink.py`;
- a fit `A3` (tree rotations, tree scales, global offsets) against the chain;
- the count of evaluated agents per run;
- per run, the count of pairs sharing 2 or more stations and of shared-station constraints, so a reader sees how
  close the 450-agent runs came to the memory limit.

## Checks of the instrument, before the grid runs

- **Zero-noise control:** for each seed and agent count at noise 0, every fit's error is below 1e-9.
- **Development reproduction:** the module's `chain` and `sync` reproduce `sync.txt`'s chain and sync columns on
  seeds 3300 to 3304 to the printed digits. That world is drawn as in `glue.py`, so the module keeps that world as a
  second, named world for this check only.
- **Nesting:** the 50-agent world's maps are equal, station for station, in the 150- and 450-agent worlds of the
  same seed.
- **Sparse against dense:** in the nested world at 150 agents and noise 1e-2, on development seeds 3300 to 3304
  (no new seeds), the sparse offsets solve and a dense least-squares solve of the same per-station system give
  evaluated station positions within 1e-9 RMS of each other, for `sync`, `A1` and `A2`.
- **Memory:** a 450-agent run at noise 1e-2 completes under the watchdog's limit on the Pi before the grid. A dense
  per-station system would need gigabytes at 450 agents (the reviewer's estimate: 13,000 or more pairs and 110,000
  or more constraint rows).

## Exclusions

Exclusions keep every comparison paired:
- **A seed whose 50-agent world has fewer than 10 evaluated agents is excluded everywhere.** Placement does not depend
  on noise, so it is excluded at every agent count and noise level. With fewer than 10, a few agents' patches decide
  the error. In development, at this radius, the chain placed 46 to 50 of 50.
- **A seed where any fit raises, at any agent count, is excluded at that noise level for all three agent counts.**
  That keeps Claim 4 paired by seed, at the cost that a failure at 450 agents also shrinks the 50- and 150-agent
  cells at that noise. Each exclusion is reported by seed, noise, agent count, fit and reason.
- **A cell's claims need at least 18 kept runs,** so at most a tenth of the runs is lost. With fewer, the cell (or,
  for Claim 4, the noise level) is reported as incomplete, not as a failure or a pass.

## Code, kept modular

`swarm/maps/` holds four files:
- `world.py`: the nested world, and the development world named for the reproduction check;
- `stages.py`: the six stage versions, each a function from the pair graph to frames;
- `fits.py`: the five fits as compositions of stages, so an ablation is a different tuple, not new code;
- `analysis.py`: paired log ratios and the bootstrap, reusing `swarm/independence.py`'s resampling.

`sheaf_core` (on `serenity/sheaf-core-carry`, not merged) is not a dependency. Once it merges, a conformance test
can hold that its coboundary on a sheaf of rotations gives the same Laplacian as `stages.py`. That would be a tie by
construction, written down as one, as the cells kernel was. Tests come first; the analysis code is committed before
the grid; the Mac runs the 50-agent tiny case and the Pi runs the grid.

## Seen before this

All development, on the Mac:
- `placement.py` and `detection.py`, seeds 3000 to 3004 and 3100 to 3102;
- `glue.py` and `shrink.py`, seeds 3200 to 3202;
- `sync.py`, seeds 3300 to 3304.

Nothing at 150 or 450 agents in nested worlds, and no ablation, has been run.

## Not in this

- Agents who misreport (a distorted map): robust gluing is a later design.
- Noise 3e-2 and above.
- Anchored least squares and the eigenvector fit: development only, in the README.
- 100k agents: 450 is this grid's top. Claim 4 is the step toward Andy's picture, not the picture.

## Review

A fresh reviewer agent, started for draft 1 alone, read it with the evidence, the forced registration and
`swarm/independence.py`. It reran `sync.py` on development seeds, digit for digit. Its verdict is APPROVE WITH
CHANGES, kept whole in `2026-12-02-maps-glue-review.md` (`bddc2570`). Taken here:
- **Required 1:** no claim credited the offsets stage. Added `A4` (sheaf, log, tree) and Claim 5; 42 intervals.
- **Required 2:** the exclusion scope across agent counts was unstated. Now stated, keeping Claim 4 paired.
- **Required 3:** the sparse solver was unnamed and unchecked. Now named (normal equations, `spsolve`), with a check
  against the dense solve at 150 agents and noise 1e-2 on development seeds.
- **Optional 4 to 6:** reasons for the exclusion thresholds; Claim 4b named as an interaction; pair and constraint
  counts added to the secondary.

## Amendment 1, before any run of the grid (2026-12-02)

Committed after the module was built and before any run on seeds 6000 to 6019. No claim, prediction, grid, seed,
exclusion or analysis changes.
- **"`chain` equals `glue.py`'s chain exactly"** (in "The fits") means to floating-point rounding, not bit for bit.
  The module builds each frame as a rotation times a scale, where `glue.py` multiplied the pairwise similarities
  directly. A test holds the module's chain frames to `glue.py`'s, quoted, within 1e-12 relative.
- **"Development reproduction"** reads the noisy rows, at noise 1e-4, 1e-3, 1e-2 and 3e-2, to the printed digits. At
  noise 0 both errors are rounding, so the check there is that both are below 1e-11. It holds in all 20 noisy rows
  and all 5 noise-0 rows.
