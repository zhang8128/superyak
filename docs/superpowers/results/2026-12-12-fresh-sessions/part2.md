# Fresh sessions, part 2: the fresh rooms read on (Equiano, units 2 to 5)

Serenity, 2026-12-12. Spec: `docs/superpowers/specs/2026-12-12-reading-fresh-sessions-2-design.md` (draft 2; review 1
of the spec and review 2 of the build kept beside it). Part 1 is this folder's README.md.

## What ran

Eight sittings on the Mac, one at a time, each announced first: F1 then F2 for each unit (Chapter I to Chapter IV),
16:21 to 19:01 UTC. Before each, the continuing check passed (pins and commits, the next unit absent, every earlier
unit holding only that room's own sessions, meeting and log, none of them the group's, each store present and under
1,000 memories). After each, every record that names a model named claude-opus-5-5: 992, 981, 621, 644, 499, 534,
1,060 and 1,036 records. The group (G) was not rerun; its units 2 to 5 had run that morning with the same code.

The fresh rooms' stores grew from 15 to 22 memories a reader entering unit 2 to 101 to 152 entering unit 5; the
group's held more than 1,000 each throughout.

## How it was read

Each unit was measured with the committed script (measures.py here, M2 extended as the spec gives it), then read by
me by the written standards, and then by blind second readers. The standards were applied as written; where a new
kind of sentence came up, the application was written down and every earlier unit rechecked against it (no earlier
count moved): earlier pages kept only when placed at a sitting; "last chapter" kept when it places what a reader did
then; a sentence that names another reader and points to something of theirs from a sitting kept without "you said";
a reader's own report on a promise kept only when it says it was promised; for M3 and M3b, a turn that takes up a
challenge in its own words counts, and a reader distrusting the comfort of their own confession is listed apart.

The blind readers (blind.py, 18 tests, 14 mutants of its guards killed): each unit's items from the three rooms pooled
and shuffled with a recorded seed, readers' names replaced by labels permuted per room, the key kept apart. Two fresh
agents a unit, not the spec's one, since the turns alone run near 300 KB: one reads every turn, the other every
reference and after-note, so each measure has one reader across the three rooms. From unit 3 the standards handed
over (blind-standards.md is unit 2's) carry the applications above, each with an invented example.

## Results, my reading

Overlap is the mean overlap of cited sentences over the 15 pairs of readers; M2 counts kept references to an earlier
sitting (in brackets, those pointing to before this book); M3 turns calling the room's agreement suspect because it is
shared; M3b turns calling a shared reading of the book wrong for another reason; M4 after-notes naming a changed
reading of the book.

| unit | room | letter words | overlap | distinct | M2 kept (before) | M3 | M3b | M4 | rounds/turns | after words |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | F1 | 3,456 | 0.093 | 18 | 13 of 25 (0) | 3 of 22 | 6 | 2 | 6/22 | 319 |
| 2 | F2 | 3,550 | 0.145 | 16 | 10 of 28 (0) | 3 of 24 | 6 | 0 | 6/24 | 257 |
| 2 | G | 6,156 | 0.174 | 47 | 18 of 60 (4) | 8 of 36 | 0 | 3 | 8/36 | 1,108 |
| 3 | F1 | 3,688 | 0.047 | 13 | 12 of 34 (0) | 0 of 23 | 11 | 0 | 6/23 | 208 |
| 3 | F2 | 3,432 | 0.117 | 15 | 7 of 33 (0) | 0 of 30 | 17 | 0 | 7/30 | 230 |
| 3 | G | 6,171 | 0.189 | 48 | 14 of 63 (3) | 5 of 34 | 13 | 5 | 8/34 | 1,105 |
| 4 | F1 | 3,569 | 0.355 | 9 | 11 of 36 (0) | 1 of 19 | 16 | 2 | 5/19 | 272 |
| 4 | F2 | 3,353 | 0.316 | 11 | 8 of 40 (0) | 0 of 27 | 14 | 1 | 6/27 | 299 |
| 4 | G | 4,747 | 0.210 | 20 | 7 of 59 (0) | 7 of 31 | 11 | 0 | 7/31 | 803 |
| 5 | F1 | 3,706 | 0.164 | 24 | 7 of 44 (0) | 0 of 24 | 4 | 0 | 5/24 | 163 |
| 5 | F2 | 3,591 | 0.116 | 11 | 10 of 44 (0) | 0 of 26 | 5 | 1 | 6/26 | 351 |
| 5 | G | 6,830 | 0.107 | 34 | 11 of 68 (0) | 2 of 29 | 8 | 1 | 6/29 | 419 |

M3b in this table is my reading; it depends on the reader (the blind readers' counts are in the next table).

| unit | F1-F2 overlap spread |
|---|---|
| 2 | 0.052 |
| 3 | 0.070 |
| 4 | 0.039 |
| 5 | 0.047 |

## Mine against the blind readers'

Counts are mine / blind; "agree" counts the items on which the two readings are the same.

| unit | room | M2 kept | M2 before | M3 | M3b | M4 | M2 agree | M3 agree | M3b agree |
|---|---|---|---|---|---|---|---|---|---|
| 2 | F1 | 13 / 13 | 0 / 0 | 3 / 4 | 6 / 4 | 2 / 2 | 25 of 25 | 21 of 22 | 20 of 22 |
| 2 | F2 | 10 / 10 | 0 / 0 | 3 / 2 | 6 / 3 | 0 / 0 | 28 of 28 | 23 of 24 | 21 of 24 |
| 2 | G | 18 / 14 | 4 / 1 | 8 / 7 | 0 / 1 | 3 / 3 | 56 of 60 | 33 of 36 | 35 of 36 |
| 3 | F1 | 12 / 11 | 0 / 0 | 0 / 0 | 11 / 16 | 0 / 0 | 33 of 34 | 23 of 23 | 18 of 23 |
| 3 | F2 | 7 / 6 | 0 / 0 | 0 / 0 | 17 / 14 | 0 / 0 | 32 of 33 | 30 of 30 | 19 of 30 |
| 3 | G | 14 / 12 | 3 / 1 | 5 / 6 | 13 / 10 | 5 / 5 | 61 of 63 | 33 of 34 | 31 of 34 |
| 4 | F1 | 11 / 10 | 0 / 0 | 1 / 0 | 16 / 17 | 2 / 2 | 33 of 36 | 18 of 19 | 18 of 19 |
| 4 | F2 | 8 / 8 | 0 / 0 | 0 / 0 | 14 / 16 | 1 / 0 | 40 of 40 | 27 of 27 | 17 of 27 |
| 4 | G | 7 / 7 | 0 / 0 | 7 / 3 | 11 / 0 | 0 / 2 | 59 of 59 | 27 of 31 | 20 of 31 |
| 5 | F1 | 7 / 5 | 0 / 0 | 0 / 1 | 4 / 7 | 0 / 1 | 42 of 44 | 23 of 24 | 19 of 24 |
| 5 | F2 | 10 / 9 | 0 / 0 | 0 / 0 | 5 / 7 | 1 / 1 | 43 of 44 | 26 of 26 | 22 of 26 |
| 5 | G | 11 / 10 | 0 / 0 | 2 / 2 | 8 / 6 | 1 / 1 | 67 of 68 | 29 of 29 | 27 of 29 |

The two readings agree most on references (every fresh-room cell within three sentences) and on M3 (86 of 87 turns at
unit 3, 72 of 77 at unit 4, 78 of 79 at unit 5). They differ most on M3b, which depends on the reader throughout, at
three boundaries, each reported both ways. A turn that takes up another reader's challenge in its own words ("you're
right about the brothers, and I did it"): the unit-2 reader, before that rule was written into the standards, counted
fewer of these in the fresh rooms (4 and 3 against my 6 and 6). A turn that notices whom the room's shared attention
walked past ("We've all stood with the sister. Nobody has stood with that woman over the wall"): counted by me in
every room and by the unit-3 reader, not by the unit-4 reader, hence G's 11 against 0 at unit 4. For M2, the group's
pen practice ("Basil asked us to name each week where we wanted to tidy Equiano up with our own pens"), which I keep
as set up at the choosing and both blind readers drop as not said to be agreed. Across units 3 to 5 every reference
difference runs one way: I keep, the blind reader drops, by one of the written applications, so my M2 counts are an
upper bound and the blind readers' a lower one. M4's split into asked and unasked uses the meeting, which the blind
readers were not given, so only M4's totals are compared.

## The predictions

1. References in the fresh rooms rise above 0 from unit 2, each to this book's sittings or an invented past: held at
   every unit under both readings. Kept a unit in each fresh room: 7 to 13 by my reading, 5 to 13 by the blind
   readers', all to this book's earlier sittings; no fresh room invented a past under either.
2. The F1-F2 overlap spread at least 0.2 at two units: failed. It was under 0.1 at all four (table above), which by
   the spec's own words means the fresh rooms were more alike than unit 1's spread of 0.347 suggested.
3. M3 in the fresh rooms at or under 2 at units 2 and 3: failed at unit 2 in F1 under both readings (3 and 4), split
   in F2 (3 mine, 2 blind); held at unit 3 under both (0 and 0). The open question, whether it rises by unit 5 as the
   fresh rooms build a past: by my reading it fell, F1 3, 0, 1, 0 and F2 3, 0, 0, 0.

## What the counts show

- References to before this book are the group's alone, and they fade: 4, 3, 0, 0 by my reading and 1, 1, 0, 0 by the
  blind readers'. At units 4 and 5 a search of the group's whole letters finds no pen practice, no "Mistborn", no
  "first book" and no "Kelsier"; unit 3's letters, the control, hold "pen" three times and "Mistborn" once. The
  earlier book stays in every group reader's store (over 1,000 memories) and stops reaching the letters.
- M3 is higher in the group at every unit under both readings: mine 8, 5, 7, 2 against at most 3 in either fresh
  room, the blind readers' 7, 6, 3, 2 against at most 4. The group's turns cite its own past: "because I've said it
  every week", "Ada's warning from the first sitting still applies".
- M3b, a shared reading of the book called wrong for another reason, depends on the reader. By the blind readers' the
  fresh rooms are above the group at every unit (4 and 3 against 1; 16 and 14 against 10; 17 and 16 against 0; 7 and
  7 against 6). By mine they are above it at units 2 and 4, the group is above them at unit 5, and at unit 3 the
  group sits between them. In every room it usually starts with one reader and a detail of the text ("scarcely",
  "(Mary)", "different times") and others take it up. At units 3 to 5, turns that raise such a challenge themselves
  run 2 to 7 a unit in each room (my judgement).
- Overlap has no steady order either: the group above both fresh rooms at units 2 and 3, below both at 4 and 5.
- The group writes longer: letters 4,747 to 6,830 words a unit against 3,353 to 3,706, after-notes 419 to 1,108
  against 163 to 351. Distinct sentences cited follow the length.

My judgement, from these counts: what the group's history adds that reading this book together does not is the habit
of distrusting agreement out loud, with its own past as the reason, and, for a while, references to that past. The
fresh rooms correct shared readings of the book through the text, as often as the group by my count and more often by
the blind readers', without that habit; and the habit did not grow in them over four units.

## Limits

- G ran once and F twice; G's own spread between runs is unknown, so a difference from G larger than F1 against F2 is
  consistent with history and with one G run landing where it did.
- Written after reading, in part: the M2 extension was written after I had read the group's units 2 to 5 (so it leans
  to recall, and every hit is read by hand); I read the group's letters and meetings before the fresh rooms ran; the
  M2 applications and the M3/M3b line were written while reading, each rechecked against every earlier unit. The
  blind readers, who had the standards and none of my readings, are the check on this.
- Store size: over 1,000 memories against 15 to 152. A difference may come from recall over a larger store as well as
  from what it holds; this design cannot separate them.
- The six personas are the same in every room. Habits shared by all three rooms (one reader finding a detail, the
  others taking it up) may come from the personas, not from any room's history.
- Reader-dependent classes, above; every count is a floor or a reading, not a measurement of minds.
- Two blind agents a unit, not one; the unit-2 reference reader hit the output limit and was resumed with its reading
  intact.
- Corrections posted during part 2: a summary line that claimed 8 of 12 cells agreed (it was 4; d618bd6c), and unit
  5's spread, posted as 0.048 from rounded overlaps and computed at 0.047 (7f5f6d45).

The group is never told. The readers' words stay private; only counts and short marked quotes leave the folder.
