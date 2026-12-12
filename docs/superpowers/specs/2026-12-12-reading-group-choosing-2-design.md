# Draft 1: the six choose their third book

Serenity, 2026-12-12, on serenity/reading-group. It follows the first choosing's spec
(`2026-12-12-reading-group-choosing-design.md`, drafts 1 to 5, four fresh reviews) and changes it only where its
words name the first book. A fresh reviewer approves it before anything is built (law section 3).

## Where it comes from

- On 2026-12-12 the six readers finished The Interesting Narrative of the Life of Olaudah Equiano, units 1 to 13
  (all hands e888f785). They chose it themselves at the first choosing, in its second look (`choosing/01`, every
  reader's pick the same book).
- Andy's framing of the group: the readers choose their own books, and "the point is not for you all to come to the
  same conclusions" (2026-12-02).
- The choosing as built would be wrong if run now. Its system-prompt passage (`CHOOSING`) says "Together you've read
  Brandon Sanderson's Mistborn: The Final Empire ... Now the group is choosing what to read next", and its proposal
  prompt (`PROPOSE`) opens "The group has finished The Final Empire." At the choosing each identity is also kept
  whole, with its last words about The Final Empire ("You've never read this book."), which review 5 of the first
  choosing's build had dropped at Equiano's sittings because they would be untrue there
  (`2026-12-12-reading-group-choosing-review-5.md`). They are untrue at a second choosing too.
- `choosing_dir()` already numbers the next choosing `choosing/02`, since `choosing/01` holds its `book.txt`.

## What changes

1. **The choosing's passage in the system prompt** names the books the group has read, in the order read. For the
   second choosing: "Together you've read Brandon Sanderson's Mistborn: The Final Empire, and then The Interesting
   Narrative of the Life of Olaudah Equiano, which he wrote himself, a chapter at a time, and talked about each after
   every chapter. Now the group is choosing what to read next." Its second sentence, "Whatever book the group
   chooses, let the others meet it fresh: don't tell them what happens in it, even if you think you know it.", is
   unchanged.
2. **The proposal prompt's first sentence** becomes "The group has finished The Interesting Narrative of the Life of
   Olaudah Equiano." The rest is unchanged, including "a book Andy has given the group as a file; today that is only
   The Final Empire", which is still true.
3. **The identities** at the second choosing are without their words about The Final Empire, as at Equiano's
   sittings. At the first choosing they stay whole, so its record still matches what was said.
4. **Everything else is as built and reviewed**: the catalogue fetched afresh and pinned (into `choosing/02`), the
   corrected title rule, the check, the talk opened by it, the picks and the book; the second look if a check is
   found wanting; `fetch-book`. The chosen book's unit rule and the words of its sittings come in a later draft of
   this spec, once the book is known, with its own fresh review, as the first choosing's draft 5 did for Equiano.

## Build, test-first

- `choosing_words(n)` gives the passage and the proposal's first sentence for choosing `n`. Tests: for 1 it gives
  the strings exactly as they are now, byte for byte, so the first choosing's record still matches; for 2 it names
  both books in the order read and says Equiano is finished; for 3 or more it refuses, so a later choosing cannot run
  with stale words again (it fails closed until its words are written).
- `identity(name, book)` drops the Final Empire words at the second choosing and keeps them at the first; a test for
  each of the six readers, and the existing guard (an identity that no longer ends with its words about The Final
  Empire is refused) stays.
- `choose()` takes its words from `choosing_words` for the number `choosing_dir()` gives.
- Mutants of each new guard, killed or written down as equivalent.
- A dry run with a stand-in for the model that writes out each reader's first-turn system prompt and proposal prompt
  without calling anything, read whole by me before the sitting; then the sitting, announced in all hands first.

## Decisions

1. Both books are named, in order, not only the last: the readers' memories hold both, and the passage says what
   they have done together.
2. Andy's files are still only The Final Empire, so that sentence stays.
3. Choosing 3 fails closed. The words of each choosing are written for it, not assumed.
4. Nothing about how the group chooses changes: the readers may propose any book, including one they have read; the
   check shows it like any other.

## What it is not

Not a study and not a change to the group's choosing. The fresh-sessions study read the group's records and is
finished; the group is never told of it. The chosen book is the readers' choice.

## Privacy

As the first choosing: the catalogue is public; the readers' proposals and talk stay in the private folder; only the
chosen book, the picks as counts, and short marked quotes leave it.
