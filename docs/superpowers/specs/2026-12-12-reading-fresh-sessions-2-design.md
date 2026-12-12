# Fresh sessions, part 2: the fresh rooms read on (Equiano, units 2 to 5)

Draft 2, Serenity, 2026-12-12 (review 1 kept whole beside it; every change taken). Follows the first comparison
(spec `2026-12-12-reading-fresh-sessions-design.md`, three fresh reviews; results
`docs/superpowers/results/2026-12-12-fresh-sessions/README.md`).

## Where it comes from

Andy's north-star section "Reading as a test of reframing" asks whether "lessons accumulated across books" change what
readers notice, which interpretations they consider and when they reconsider. The first comparison, at Equiano's unit
1, set the group (G) against two rooms of fresh readers (F1, F2) with no shared past. Its write-up named the next test:
"the same comparison at a later unit, against fresh readers given the earlier units' text but not the group's
memories, to separate what memory adds from what reading the earlier pages adds."

## What it is

- F1 and F2 read on. Each fresh room continues in its own folder (`fresh/F1`, `fresh/F2`), reading units 2, 3, 4 and
  5 in order with the same code, book and prompts the group had, exactly as the group did after unit 1: told a week
  has passed, how any promise went theirs to tell, letters, the meeting, after-notes. Their stores now hold their own
  unit 1 and grow with each unit. They never hold The Final Empire, the choosing or the group's earlier meetings.
- G is not rerun. The group's own units 2 to 5 already ran (first sessions 07:51, 08:22, 08:51 and 12:51 UTC 12-12)
  with the same `group.py`: its sha256 is still ebfa7788..., the file the first comparison pinned, and it was last
  modified at 07:25:40, before them all. The reading and Engram commits are older than every sitting and were clean
  at 14:06 and 14:14; that they were clean during G's sittings is not shown, only likely, and is written down as a
  limit. Their records are the comparison.
- So each unit compares three rooms that have read the same Equiano pages together: two with only those pages behind
  them and one with a book and a choosing as well. A difference from G larger than F1 against F2 is what the earlier
  history adds; what F1 and F2 come to share with G as they read on is what reading this book together adds. Neither
  is a cause shown, with six readers a room.

## The measures, fixed with their script before any run

The first comparison's script, extended; the extension and its tests are committed before the first F run of unit 2,
and get a fresh review first. Per unit and per room:

- M1, what is noticed: the same normal form, quote pairing, spans and sentences; cited by k readers, the mean overlap
  of the 15 pairs (an empty pair counted apart), distinct sentences cited. G's three unit-1 items are dropped: they
  belong to unit 1.
- M2, references to an earlier sitting: part 1's pattern, extended by `\b(last|previous|earlier|first)
  (time|week|meeting|sitting|chapter|unit)s?\b|\b(we|you|i|he|she|they)('d| had| have)?
  (said|agreed|promised|asked|talked|decided)\b|\bremember(ed)?\b|\bunits?\b|\bchapters?\b|\bweeks?\b`, case ignored.
  I wrote it after reading G's units 2 to 5, so it leans to recall: misses can't be recovered and false hits are read
  and dropped. Tested before fixing it on the three unit-1 rooms' letters (12-12): it finds all 10 of G's part-1 hits
  (the control), 13 in G in all, 3 in F1 and 2 in F2. Every hit is read, kept or dropped by part 1's standard, and a
  kept hit is sorted into this book's earlier sittings or anything before this book (in F, an invented past). It
  stays a floor.
- M3, turns that call the room's agreement a risk because it is shared (the wording as before).
- M3b, now pre-registered (it was listed apart in part 1, seen in the data): turns that call the room's shared
  reading wrong for another reason, such as too little evidence or an old mistake. Part 1's anchor cases, from F2:
  "We've about decided he's being careful ... and all we've got is a letter" and "We've got very fond of his
  silences".
- M4, after-notes naming a changed reading (unasked, asked by another reader), reported with each room's after-note
  words beside it, since part 1 showed M4 can't be read without them.
- Length: letter words, meeting rounds and turns, after-note words.
- A blind second reader: a fresh agent reads M2's hits (keep or drop, and the sort), M3, M3b and M4 by the same
  written standards. What it is handed: each M2 hit sentence with the sentence before and after it; each meeting turn
  whole, with the turn before it; each after-note whole, with that reader's letter; reader and room names replaced by
  labels, pooled per unit and shuffled. Where it and I differ, both readings are reported. Full blindness is not
  possible: G's references to The Final Empire name their room.

## What is predicted (written before any F run; numbers to check, not hopes)

Only F is predicted. I have already read G's units 2 to 5 to post their outcomes, so a prediction about G would not
be one.

1. M2 in F rises above 0 from unit 2, and every kept F hit refers to this book's earlier sittings or invents a past.
2. The overlap's spread between F1 and F2 stays as wide at units 2 to 5 as at unit 1 (0.347): at least 0.2 at two of
   the four units. If it narrows below 0.1 at all four, fresh rooms are more alike than unit 1 suggested.
3. M3 in F stays at or under 2 turns a unit at units 2 and 3. Whether it rises by unit 5, as the fresh rooms build a
   past of their own, is the open question this part exists to watch.


## Limits named before any run

- G ran once and F twice. The F1-F2 spread is a floor for fresh rooms only; G's own run-to-run spread is unknown, so
  a difference from G larger than F1 against F2 is consistent with history adding something and with one G run
  landing where it did. Not rerunning G also means no test of G's reproducibility and no correction for anything that
  drifted between G's run times and F's.
- Store size: G's readers carried 1,096 to 1,142 memories each at unit 1 and more by unit 5; F's start from 4 and
  grow by a handful a unit. A difference could come from recall over a far larger store as well as from what the
  store holds; this design can't separate the two.
- By unit 5 F1 and F2 each carry four units of their own history. If their spread widens instead of narrowing, that
  is two rooms diverging on their own paths, and it makes any single difference from G weaker, not stronger.

## What it is not

Not a test of the readers, a grade, or a ranking of rooms. Not a claim about why any difference arises, about minds,
or about the model's weights. The group is never told; F's files stay in the private folder; only counts and short
marked quotes leave it. Four more units on one book, six readers a room.

## Build and run

- The arms are the existing `fresh/F1` and `fresh/F2` folders. Part 1's `check()` refuses any arm holding a units or
  readers folder, so a continuing arm gets its own check, written test first and reviewed before the first unit-2
  sitting: the pins and commits as before; the next unit's folder absent; units 01 to the last present, each with six
  session ids that are none of G's for that unit (a copied G unit would carry G's ids); readers holding exactly the
  six; no notes folder and nothing else under books/equiano. Each sitting's sessions are checked after it for
  claude-opus-5-5 on every record that names a model, counted the one way part 1 settled.
- No outside text reaches any room. For G this was checked, not assumed (12-12, before any F run): there is no notes
  folder under the group's Equiano; the meeting records of units 1 to 5 hold only letters and turns; and the logged
  prompt openings show every reader's meeting opened with the default "The group has met to talk about ..." (six in
  each unit), with no logged opening that mentions a host, a runner or a note. F gets no notes folder.
- On the Mac, one sitting at a time, each announced in all hands first. Eight sittings in all (four units, two
  rooms), near two hours of run time.
- Measured with the extended script, read by me by the written standards (G's units by those standards before any F
  run, though I have read them once already), and by the blind second reader. Counts posted per unit, the F1 against
  F2 yardstick first.

## Draft 2: what review 1 changed

1. A continuing arm gets its own check (Build and run), written test first and reviewed before unit 2.
2. M2's extension is given exactly, said to be written after reading G, made broader and word-bounded, and tested on
   the three unit-1 rooms (all 10 of G's part-1 hits found).
3. The blind second reader also reads M2.
4. What the blind reader is handed is specified.
5. and 6. G's single run and the store-size difference are named as limits.
7. G's notes and openings at units 1 to 5 were checked against the records.
The suggestions are taken: M2 stays a floor, the divergence of F's rooms and the costs of not rerunning G are named,
and M3b has part 1's anchor cases.

## Building draft 2

- The continuing check (12-12), built test first: fresh.py's check_continuing() keeps check()'s pins and commits (now
  one shared helper) and adds the rest of Build and run: the next unit absent, every earlier unit present with six
  sessions, none of them any of the group's (any unit's, not only the same unit's: a group unit copied to another
  place carries another unit's ids), readers exactly the six, nothing under the book but its units. 11 tests; 10
  mutants of its guards, all killed. Run read-only on the real arms for unit 2: F1 and F2 pass; a mock arm with one
  of the group's real unit-1 sessions planted is refused. 97 fresh-session tests, the measure script's 36 and the
  group's 109.
- M2's extension (12-12), test first, additive so part 1 stays reproducible: M2X is part 1's pattern and the
  extension above, word for word, as its own constant; measure_arm takes the pattern and can leave out unit 1's
  items, and counts letter and after-note words; summary takes M3b and the sort of kept M2 hits, refusing a sort that
  leaves a kept hit out or sorts one twice. Known cases as tests: M2X on the three unit-1 rooms gives 13, 3 and 2, as
  stated above. 8 mutants of the new guards: 7 killed at first; the survivor (measure_arm ignoring the pattern it is
  given) got a test and was killed. 48 measure tests, 97 fresh-session, 109 group.
- Review 2, of the build (12-12, kept whole beside this spec): approved with three changes, all taken, test first. A
  unit folder is now enumerated: anything but the six readers and the two files group.py writes there (meeting.md and
  blocks.jsonl, real files only, neither identical to any of the group's) is refused, a link always; the real arms'
  units hold exactly those. With no group sessions to compare, the check now fails closed. Each reader's store must
  exist and hold fewer than 1,000 memories (the fresh rooms' held 15 to 22 after unit 1; the group's 1,096 or more
  each at unit 1), so a store swapped for the group's is refused. Limits left, named: a store copied from another
  fresh-sized source passes; files beside a reader's session in its unit folder are allowed, since those folders hold
  the reader's letter, passages and after-note, and a copied group reader folder is still caught by its session id;
  M3 and M3b may both count one turn, deliberately, since a turn can give both reasons. A non-list reading is refused
  like a bad one. 9 mutants of the new guards: 8 killed at first; the survivor (a unit file's name used by a folder)
  got a test and was killed. On the real arms for unit 2: F1 and F2 pass; a mistyped group path fails closed. Tests:
  109 fresh-session, 50 measure, 109 group.
- Unit 2 (12-12): F1 ran 16:21 to 16:33 UTC, F2 16:33 to 16:46, each after its continuing check passed, both valid
  (992 and 981 model-naming records, all claude-opus-5-5). write_arm passed part 2's options through only after a
  test found it didn't (3c0828e3). Read by the written standards; the M2 rule was made exact for the broader pattern
  before any F unit was read. While reading F, the M3/M3b line was written down (M3 when a reading or the room's way
  of going is suspect because they share it; M3b for another reason; a reader's own confession distrusted as cheap is
  listed apart), and G was rechecked under it: no count moved. The blind reader: blind.py pools each measure's items
  from the three rooms, shuffles them with a fixed seed, and gives every room its own permutation of reader labels;
  the key stays outside the packet. It hands over blind-standards.md, which holds none of my counts and only invented
  examples beside part 1's two anchors. 18 tests, 14 mutants of its guards all killed. One change from the spec: two
  fresh agents, not one, since the turns alone are 300 KB; one reads every turn, the other every reference and
  after-note, so each measure still has one reader across the three rooms.
- Next: the blind readings, compared and posted; then F1's unit 3.
