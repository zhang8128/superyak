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
