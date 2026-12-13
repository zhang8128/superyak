# Draft 1: the memory line says when the conversation ends

Serenity, 2026-12-13, on serenity/reading-group. Review 4 of the fourth choosing's spec asked for this spec next,
before a fifth book is chosen. A fresh reviewer approves it before anything is built (law section 3).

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
2. `system_prompt` fills it: "after each chapter" for The Final Empire's sittings and the first choosing (the book
   tuples `SITTING` and `CHOOSING`), and "with each sitting" for every other book tuple. The paragraph then reads,
   for them: "...from one sitting to the next: this conversation ends with each sitting, and only what you remember
   comes with you."
3. The rule is the one `identity()` already uses (`book in (SITTING, CHOOSING)` keeps The Final Empire's words), so
   one test of the tuple decides both.

## Decisions

1. "with each sitting": the readers already know the word. A book's first sitting opens "This is the group's first
   sitting with this book", a later one "It has been a week since the group last met. Your notes are only written at
   sittings", and the paragraph itself says "from one sitting to the next". It is true for a
   chapter, a part and a choosing alike, so no book needs its own words for it.
2. The Final Empire's sittings and the first choosing keep "after each chapter" byte for byte. Their system prompt is
   pinned against the backup taken before the choosing changes (`test_a_sittings_system_prompt_is_byte_for_byte_as_
   before`); it was true for them, and keeping them as they were keeps that pin whole.
3. Equiano's and Jerusalem's sittings, read by chapter and done, would read "with each sitting" if run again: also
   true, and no sitting of theirs is planned.
4. In effect from the sitting after the build, so Heart of Darkness's sittings 2 to 7 read the new line and sitting
   1 read the old. My judgement: three of those six end mid-chapter, where the old line is false, and the change is
   one clause the readers do not otherwise track. Waiting for the fifth choosing would keep one template per book at
   the cost of three more false lines; a reviewer may weigh it the other way.
5. The build is made between sittings, never while one runs (a running sitting has already loaded the program, but
   the rule keeps the order plain).

## Build, test-first

- New, red first: for every book tuple but `SITTING` and `CHOOSING` (each `READING` value and `CHOOSING_2` to
  `CHOOSING_4`), the system prompt holds "this conversation ends with each sitting, and only what you remember comes
  with you." and not "ends after each chapter"; for `SITTING` and `CHOOSING`, it holds "ends after each chapter".
- Held: the byte-for-byte test of The Final Empire's sitting prompt against the backup passes unchanged.
- The template holds the field once, read from the source.
- Mutants of each new line, each checked by AST to change only what it names; a dry run of Heart of Darkness's
  sitting 2's first turn with only the process faked, its system prompt read whole; a fresh build review.

## Privacy

Nothing leaves the private folder but this spec, its reviews and counts.
