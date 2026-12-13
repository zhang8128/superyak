# Draft 2: the memory line says when the conversation ends

Serenity, 2026-12-13, on serenity/reading-group. Review 4 of the fourth choosing's spec asked for this spec next,
before a fifth book is chosen. A fresh reviewer approves it before anything is built (law section 3). Draft 2 takes
review 1's required change (the first choosing too; its line was false, and draft 1's reason for keeping it was
not the real one) and its two suggestions; review 1 is kept whole beside this spec.

## The fault

Every reader's system prompt holds one template, `SYSTEM` in the private `group.py`. Its memory paragraph says:
"it is how you carry yourself from one sitting to the next: this conversation ends after each chapter, and only what
you remember comes with you." That is true where the group read by chapter (The Final Empire, Equiano, Jerusalem). It
is not true for:

- The History of Mary Prince, read by part (9 sittings, done);
- Heart of Darkness, read in seven parts, four of which end mid-chapter (sitting 1 running now);
- the choosings, where no chapter is read at all.

Two paragraphs above it, each chosen book's own sentence says "talking about it after each part". Review 4 traced the
risk: the closing prompt ("That's the end of {label}. First remember what you want to keep from it.") always names the
true unit, so the downside is a reader less ready to save mid-part, not a lost save at the real end. No fault from it
was reported across Mary Prince's nine sittings; none was looked for. The line is still false where it stands, and
each part-read book adds to it.

## What changes

1. `SYSTEM`'s phrase "after each chapter" in the memory paragraph becomes a field, `{ends}`. Nothing else in the
   template changes.
2. `system_prompt` fills it: "after each chapter" for The Final Empire's sittings (the book tuple `SITTING`) only,
   and "with each sitting" for every other book tuple, the first choosing's `CHOOSING` among them. The paragraph then
   reads, for them: "...from one sitting to the next: this conversation ends with each sitting, and only what you
   remember comes with you."
3. The rule is `book is SITTING`. `identity()` keeps its own rule (`book in (SITTING, CHOOSING)` keeps The Final
   Empire's words in a reader's identity), a separate matter this spec does not touch.
4. `test_only_the_two_book_passages_differ` compares the first choosing's system prompt with a sitting's outside
   their two book passages; it now sets the two `ends` values aside too, with a note that its scope moved with this
   spec, so the coupling is written where the next reader will meet it.

## Decisions

1. "with each sitting": the readers already know the word. The paragraph itself says "from one sitting to the next",
   which every reader meets, at a choosing too; at a book's sittings the first prompt also opens "This is the group's
   first sitting with this book" or "It has been a week since the group last met. Your notes are only written at
   sittings". It is true for a chapter, a part and a choosing alike, so no book needs its own words for it.
2. The Final Empire's sittings keep "after each chapter" byte for byte: it was true for them, read by chapter, and
   their system prompt is pinned against the backup taken before the choosing changes
   (`test_a_sittings_system_prompt_is_byte_for_byte_as_before`). Draft 1 kept the first choosing on it too, saying it
   was true; it was not, since no chapter is read at a choosing, and the real reason was the test in change 4 (review
   1 found it by patching both ways). The first choosing has run and will not run again; the change makes its
   template true, not its past.
3. Equiano's and Jerusalem's sittings, read by chapter and done, would read "with each sitting" if run again: also
   true, and no sitting of theirs is planned.
4. In effect from the sitting after the build, so Heart of Darkness's sittings 2 to 7 read the new line and sitting
   1 read the old. My judgement: three of those six end mid-chapter, where the old line is false, and the change is
   one clause the readers do not otherwise track. Waiting for the fifth choosing would keep one template per book at
   the cost of three more false lines; a reviewer may weigh it the other way.
5. The build is made between sittings, never while one runs (a running sitting has already loaded the program, but
   the rule keeps the order plain).

## Build, test-first

- New, red first: for every book tuple but `SITTING` (`CHOOSING` to `CHOOSING_4` and each `READING` value), the
  system prompt holds "this conversation ends with each sitting, and only what you remember comes with you." and not
  "ends after each chapter"; for `SITTING`, it holds "ends after each chapter".
- Changed with a note: `test_only_the_two_book_passages_differ` sets aside the two `ends` values as well as the two
  book passages (change 4).
- Held: the byte-for-byte test of The Final Empire's sitting prompt against the backup passes unchanged.
- The template holds the field once, read from the source.
- Mutants of each new line, each checked by AST to change only what it names; a dry run of Heart of Darkness's
  sitting 2's first turn with only the process faked, its system prompt read whole; a fresh build review.

## Privacy

Nothing leaves the private folder but this spec, its reviews and counts.

## Build notes

Built test-first on 2026-12-13, between Heart of Darkness's sittings 1 and 2, nothing running: `group.py` (sha256
d5ecd79e197a76c6, was 70fb55f712ffbaa8) and `test_group.py` (35f83a5013efe1c3, was a70765578cc8dbc0).

- Red first: the moved `test_only_the_two_book_passages_differ` (the first choosing's prompt held no new line), the
  new test of every book tuple (the old line everywhere), the source test (no `{ends}`).
- Green: `SYSTEM`'s phrase became `{ends}`; `system_prompt` fills "after each chapter" when `book is SITTING`, "with
  each sitting" otherwise. Private suites 321 (319 before); The Final Empire's byte-for-byte test passes unchanged.
- Mutants, 6, each killed and each confined by AST to `SYSTEM` or `system_prompt`: draft 1's rule `book in
  (SITTING, CHOOSING)`; `is not`; "after each part" for the others; "after each sitting" for The Final Empire; the
  template's literal restored; `ends` a constant.
- Dry run of Heart of Darkness's sitting 2, the real `read_book` and `turn()` with only the process faked, sitting
  1's faked unit in place: 108 turns (6 readers x 18), every file under `books/heart-of-darkness`. Each of the six
  system prompts holds "this conversation ends with each sitting" once and is otherwise as at sitting 1; the first
  prompt opens "It has been a week since the group last met..." and "You're starting chapter I, part 2 of 3", and
  passage 1 of 15 opens "I left in a French steamer".
- Review 2 (the build, APPROVE WITH CHANGES, kept whole beside this spec). Its one required change, that the
  hashes above are wrong, does not hold: the private files hash to the values given (`group.py` d5ecd79e197a76c6,
  before 70fb55f712ffbaa8); the review copy differs by its 4 placeholder lines where local paths were bracketed,
  as review 4 of the fourth choosing's spec found for its copy, and `test_group.py`, with none, matched. Its first
  suggestion reads draft 1's decision 1; the copy reviewed held draft 2's. Its 13 mutants were killed but one, `==`
  for `is`, which it showed equivalent (no two book tuples are equal), and its own full dry run of sitting 2 found
  all 15 passages in order and nothing ahead. The reviewer stalled after writing the verdict, before deleting its
  scratch in the shared temp folder, which held copies of the private program; it was stopped and the scratch
  deleted.
