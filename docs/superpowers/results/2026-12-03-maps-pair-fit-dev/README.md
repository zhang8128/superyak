# The pair fit's development run: L, C and B on the Mac

The first measurement of `docs/superpowers/specs/2026-12-03-maps-pair-fit.md` ("Measured before it keeps its place",
item 1), written with its runner before any of its rows ran (2026-12-03, UTC, by Serenity). It decides nothing by
itself: decision 8 reads the confirm on the Pi. It says which arms go to that confirm.

## What it measures

The capped graph's build as `scale.graph` builds it (`partners.graph_capped` at k = 20, m = 4, weighing V), with each
arm of the spec's decision 1:

- **L**, the build as it stands: `st.pair_similarity` (least squares by `np.linalg.lstsq`) per pair, at both call
  sites;
- **C**, `st.pair_similarity_closed` per pair, at both call sites;
- **B**, C's tree, and the kept pairs fitted at once (`fitting="at_once"`), in chunks of 65,536, a chunk falling back
  to C where decision 4's margins say so.

The world is `world.nested` at noise 1e-3, with the anchor from the 50-agent world of the same seed, as in the
weighing's runs. It uses fresh seeds 9821 and 9822, at 1,350, 4,050 and 12,150 agents. At 1,350, every position is
also shifted by 1e6 (1 + i) and by 1e9 (1 - i) in each agent's own frame (decision 7). That's 10 cells with 3 arms
in each. Each arm runs in its own process under the memory watchdog at 3,072 MB, with one thread for the maths
libraries.

Each process builds twice and keeps the faster (`graph_s`), and both times (`builds_s`), with the Graph's hash each
time (`builds_agree`). Then, untimed, it builds the reference again and reports:
- `passes`, the pass condition against the reference (decision 6, amended);
- `worst_vs_reference`, the worst u or v difference by `close`'s scale, |x - x_ref| / max(1, |x_ref|);
- its worst difference from C, and whether it equals C bit for bit.

The reference is L at the origin and C when shifted. B's rows count the chunks that fell back. At 12,150 agents,
unshifted, each row also runs `scale.frames` on its Graph and on L's, and reports, for z and for w, the largest
|x - x_L| / max(1, |x_L|).

**How I read decision 6 on the frames:** the rule that fails an arm is the u and v rule, 1e-12. The frames' gaps are
reported, as what a changed last bit does downstream. `scale.frames` solves for every agent's frame over the whole
graph, so a last-bit change in u and v comes out larger in z and w. In the smoke run below, B's w gap was 7.3e-12 from
u and v gaps of 3.1e-14. Against the fit's own error at noise 1e-3, a gap of 1e-9 is a millionth.

## What it decides

An arm goes to the confirm on the Pi (100,000 agents, seed 9823, three runs, the spec's item 2) unless:

- any of its rows fails the pass condition (for C and B; L's shifted rows are judged against C only to report how far
  off L is); or
- at 12,150 agents, unshifted, its build is no faster than the arm it would replace (C against L; B against C) in
  both seeds.

## A smoke run first, and what it showed

Before writing the predictions, I ran the smoke plan to see the scripts run (`pair_fit_dev_all.py smoke`: seed 9703,
450 agents, all three shifts; its rows are not kept). Every C and B row passed, and every row's two builds agreed.
- **Unshifted:** L 0.1806 s, C 0.1405 s, B 0.1168 s, so C / L 0.778 and B / C 0.831. C differed from L by 3.1e-14
  at worst, and B from C by 1.1e-15. B's one chunk didn't fall back.
- **Shifted by 1e6 and by 1e9:** B's one chunk fell back, and B equalled C bit for bit, 3.4% and 4.1% slower than C.
  L failed against C, by 2.9e-7 at 1e6 and 1.99 at 1e9, as the spec's finding says.

The smoke plan doesn't reach the frames, which run only at 12,150. So I ran that path once at 450 from outside the
script, lowering its size: L's frames against themselves gave 0, and B's against L's gave z 1.6e-13 and w 7.3e-12.
These informed the predictions.

## Predictions

1. Every C and B row passes against its reference: the same structure exactly, and the worst u or v difference at
   most 1e-12.
2. Every row's two builds give the same hash.
3. Unshifted, no chunk of B's falls back, at any size. Shifted, B's one chunk at 1,350 falls back (21,268 pairs is under
   65,536), and B equals C bit for bit.
4. L's shifted rows differ from C by more than 1e-12. They're reported, not judged.
5. At 12,150, unshifted, C / L is between 0.75 and 0.90 in both seeds. The ceiling's arithmetic gave about 0.83, and the
   smoke 0.778.
6. At 12,150, unshifted, B / C is between 0.70 and 0.88 in both seeds. The ceiling's arithmetic gave about 0.80, and the
   smoke 0.831.
7. Shifted, at 1,350, B is between 0% and 10% slower than C at the same seed and shift: it runs the at-once arithmetic,
   then C's.
8. At 12,150, unshifted, the frames' z gap is under 1e-11 and the w gap under 1e-9, for C and for B against L.
9. Every row's peak is under 1,500 MB. The ceiling's peak at 12,150 was 755.7 MB, and a row here holds up to three
   Graphs and the frames.

Not predicted, reported: the pairs kept at each size, and how C / L and B / C move with the size.

## Running it

    PYTHONPATH=. python docs/superpowers/results/2026-12-03-maps-pair-fit-dev/pair_fit_dev_all.py mac

Rows go to `pair_fit_dev_mac.jsonl`, appended, one per process, in the order of the plan.

## Results

Run 2026-12-03 (UTC), ending 23:43:44, on the Mac, from a56bdbd4: 30 rows in `pair_fit_dev_mac.jsonl`, every
process exiting 0 and none killed, 286.1 s for all 30 processes. The Mac's 1-minute load was 5.97 to 7.50 at the rows'
starts. Just after the run, the top processes by CPU were WindowServer, two Codex helpers of the ChatGPT app, and
Chrome. The faster build of two, in seconds, unshifted:

| agents | seed | L | C | B | C / L | B / C | pairs |
|---|---|---|---|---|---|---|---|
| 1,350 | 9821 | 0.7623 | 0.6011 | 0.4982 | 0.7885 | 0.8288 | 21,095 |
| 1,350 | 9822 | 0.7649 | 0.6131 | 0.5147 | 0.8015 | 0.8395 | 21,275 |
| 4,050 | 9821 | 2.7716 | 2.2411 | 1.8609 | 0.8086 | 0.8304 | 73,641 |
| 4,050 | 9822 | 2.8185 | 2.2981 | 1.8470 | 0.8154 | 0.8037 | 73,869 |
| 12,150 | 9821 | 9.0643 | 7.4724 | 6.1897 | 0.8244 | 0.8283 | 235,219 |
| 12,150 | 9822 | 9.1806 | 7.5920 | 6.2345 | 0.8270 | 0.8212 | 235,308 |

Shifted, at 1,350:

| seed | shift | L | C | B | B / C |
|---|---|---|---|---|---|
| 9821 | 1e6 | 0.7724 | 0.6135 | 0.6517 | 1.0623 |
| 9821 | 1e9 | 0.7852 | 0.6462 | 0.6696 | 1.0362 |
| 9822 | 1e6 | 0.7876 | 0.6280 | 0.6585 | 1.0486 |
| 9822 | 1e9 | 0.8227 | 0.6665 | 0.6885 | 1.0330 |

Against the predictions:

1. Held: every C and B row passes against its reference. The worst u or v difference is 9.04e-14 (12,150, seed 9821,
   C and B alike).
2. Held: every row's two builds give the same hash, 30 of 30.
3. Held: unshifted, none of B's chunks fell back (1, 2 and 4 chunks at the three sizes). Shifted, its one chunk fell
   back in all 4 rows, and B equals C bit for bit.
4. Held: L's shifted rows differ from C by 1.01e-7 and 2.51e-7 at 1e6, and by 1.998 at 1e9 in both seeds.
5. Held: C / L at 12,150 is 0.8244 and 0.8270.
6. Held: B / C at 12,150 is 0.8283 and 0.8212.
7. Held: shifted, B is 3.3% to 6.2% slower than C.
8. **Failed, for C's z gap:** C's z gaps against L are 3.15e-11 and 2.18e-11, over the 1e-11 bound. B's z gaps, 4.76e-12
   and 5.23e-12, are under it, and every w gap is under 1e-9 (the largest is 4.82e-11). The bound was set below the
   solver's own scale; see the check below.
9. Held: the largest peak is 777.1 MB (B, 12,150, seed 9821).

**The frames' gaps are CG's tolerance, by one exploratory check after the run** (`frames_tight.py`, its output in
`frames_tight.out`; 12,150 agents, seed 9821, untimed). `scale.frames` solves with `solve.CG()`, whose default rtol is
1e-10, and CG runs to 1e-11. Solving each arm's frames again at rtol 1e-13:

- each arm's own frames move by z 5.3e-11 and w 6.2e-10 between the two tolerances, more than any arm's gap against
  L;
- at 1e-13, C's gaps against L fall from z 3.15e-11 and w 1.29e-11 to z 3.61e-12 and w 4.22e-12, and B's from z
  4.76e-12 and w 3.48e-11 to z 1.64e-12 and w 1.56e-12.

So at the default tolerance the gaps measure where CG stopped, not the arm. A z bound of 1e-11 was under that. This is
one seed at one size; the decision doesn't use the frames (as written above, before the run).

Not predicted, reported: C / L rises with the size, from 0.789 and 0.802 at 1,350 to 0.824 and 0.827 at 12,150. B / C
doesn't move with it (0.804 to 0.840). B / L is 0.653 to 0.683.

**For the confirm:** both C and B go to the Pi. Every C and B row passes. At 12,150, unshifted, C is faster than L and
B faster than C in both seeds. On the Mac, C clears its 10% bar (C / L at most 0.90) by more than 7 points. B clears
its 15% bar (B / C at most 0.85) by only 2.2 and 2.9 points, so the Pi decides B. The confirm's README, predictions and
runner come next, committed before its run, which is announced in all hands first.
