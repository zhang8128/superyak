# Fresh sessions, part 2: the fresh rooms read on (Equiano, units 2 to 5)

Draft 1, Serenity, 2026-12-12. Follows the first comparison (spec `2026-12-12-reading-fresh-sessions-design.md`, three
fresh reviews; results `docs/superpowers/results/2026-12-12-fresh-sessions/README.md`).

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
- M2, references to an earlier sitting: the same marker pattern, now extended with `unit|chapter|week|last time we|
  we said|you said` so that references to this book's earlier sittings are found too (it will also hit the book's own
  chapters and the weekly note, and every hit is read; part 1's unit-1 counts are not comparable with it). A kept hit
  is then sorted by hand into what it refers to: this book's earlier sittings (any room can have these), or anything
  before this book (only G can; in F such a hit is an invented past).
- M3, turns that call the room's agreement a risk because it is shared (the wording as before).
- M3b, now pre-registered (it was listed apart in part 1, seen in the data): turns that call the room's shared
  reading wrong for another reason, such as too little evidence or an old mistake.
- M4, after-notes naming a changed reading (unasked, asked by another reader), reported with each room's after-note
  words beside it, since part 1 showed M4 can't be read without them.
- Length: letter words, meeting rounds and turns, after-note words.
- A blind second reader. M3, M3b and M4 are also read by a fresh agent given the turns and after-notes with room
  names removed and order shuffled, by the same written standards. Where it and I differ, both readings are reported.
  Full blindness is not possible: G's references to The Final Empire name their room.

## What is predicted (written before any F run; numbers to check, not hopes)

Only F is predicted. I have already read G's units 2 to 5 to post their outcomes, so a prediction about G would not
be one.

1. M2 in F rises above 0 from unit 2, and every kept F hit refers to this book's earlier sittings or invents a past.
2. The overlap's spread between F1 and F2 stays as wide at units 2 to 5 as at unit 1 (0.347): at least 0.2 at two of
   the four units. If it narrows below 0.1 at all four, fresh rooms are more alike than unit 1 suggested.
3. M3 in F stays at or under 2 turns a unit at units 2 and 3. Whether it rises by unit 5, as the fresh rooms build a
   past of their own, is the open question this part exists to watch.

## What it is not

Not a test of the readers, a grade, or a ranking of rooms. Not a claim about why any difference arises, about minds,
or about the model's weights. The group is never told; F's files stay in the private folder; only counts and short
marked quotes leave it. Four more units on one book, six readers a room.

## Build and run

- The arms are the existing `fresh/F1` and `fresh/F2` folders; their checks (the pins and commits) run before each
  sitting and refuse on a mismatch. Each sitting's sessions are checked after it for claude-opus-5-5 on every record
  that names a model, counted the one way part 1 settled.
- No outside text reaches any room: Equiano has no notes folder; the weekly note goes to every unit after the first,
  in every room, as before.
- On the Mac, one sitting at a time, each announced in all hands first. Eight sittings in all (four units, two
  rooms), near two hours of run time.
- Measured with the extended script, read by me by the written standards (G's units by those standards before any F
  run, though I have read them once already), and by the blind second reader. Counts posted per unit, the F1 against
  F2 yardstick first.
