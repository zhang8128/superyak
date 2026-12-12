# Draft 2: the six choose their third book

Serenity, 2026-12-12, on serenity/reading-group. It follows the first choosing's spec
(`2026-12-12-reading-group-choosing-design.md`, drafts 1 to 5, five fresh reviews) and changes it only where its
words name the first book. Draft 1 (`bc4a19c9`) went to a fresh reviewer (law section 3), whose verdict, APPROVE WITH
CHANGES, is beside this file as `2026-12-12-reading-group-choosing-2-review-1.md`. Draft 2 takes its three required
changes and its three suggestions; the list is at the end.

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
   Narrative of the Life of Olaudah Equiano, which he wrote himself; you read each a chapter at a time and talked
   about it after every chapter. Now the group is choosing what to read next." Its second sentence, "Whatever book
   the group chooses, let the others meet it fresh: don't tell them what happens in it, even if you think you know
   it.", is unchanged.
2. **The proposal prompt's first sentence** becomes "The group has finished The Interesting Narrative of the Life of
   Olaudah Equiano." The rest is unchanged, including "a book Andy has given the group as a file; today that is only
   The Final Empire", which is still true.
3. **The identities** at the second choosing are without their words about The Final Empire, as at Equiano's
   sittings. `identity()` needs no change for this: it keeps an identity whole only for a book tuple equal to
   `SITTING` or `CHOOSING`, and drops the words for any other (the reviewer confirmed it on a scratch copy). The
   second choosing's passage is a new tuple, so it is enough that `choose()` passes it through. At the first choosing
   the identities stay whole, so its record still matches what was said.
4. **Everything else is as built and reviewed**: `choosing_dir()` (unchanged; it already gives `choosing/02`), the
   catalogue fetched afresh and pinned (into `choosing/02`), the corrected title rule, the check, the talk opened by
   it, the picks and the book; the second look if a check is found wanting; `fetch-book`. The second look and
   `fetch-book` already take a choosing's number and resume the readers' choosing sessions, where the system prompt
   is not sent again, so they need no change. The chosen book's unit rule and the words of its sittings come in a
   later draft of this spec, once the book is known, with its own fresh review, as the first choosing's draft 5 did
   for Equiano.

## Build, test-first

- `choosing_words(n: int) -> tuple[tuple[str, str], str]` gives, for choosing `n`, the system prompt's book tuple
  (the passage and its second sentence, the shape of `SITTING` and `CHOOSING`) and the proposal's first sentence. For
  1 it returns `(CHOOSING, "The group has finished The Final Empire.")`, the strings exactly as they are now; for 2
  the new tuple and "The group has finished The Interesting Narrative of the Life of Olaudah Equiano."; for 3 or more
  it raises `SystemExit(f"choosing {n:02d} has no words written for it: write them in choosing_words first. Nothing
  asked.")`, the program's refusal form, so `main()` ends cleanly.
- `PROPOSE` is split into its first sentence and `PROPOSE_REST`, everything after it, held in one place; the proposal
  prompt is the first sentence, a space and `PROPOSE_REST`. A test holds that choosing 1's prompt is byte for byte
  today's `PROPOSE`.
- `propose(where, name, readers)` becomes `propose(where, name, readers, words)`, where `words` is
  `choosing_words(n)`'s pair; it sends `turn(name, session, True, first + " " + PROPOSE_REST, readers, book=book)`.
  `choose()` calls `choosing_words` first, before it fetches the catalogue, writes `record.md` or seeds anyone, and
  passes the pair to every `propose()` call.
- Tests of the real path, red first: a parallel to `test_the_choosing_runs_from_proposals_to_the_book` for a second
  choosing (with `choosing/01/book.txt` present), the process faked, asserting the system prompt each reader is sent
  names both books and holds none of the six Final-Empire-only clauses, and that the proposal prompt opens with the
  new sentence; the existing test still passes for the first. A third choosing (`choosing/01` and `choosing/02`
  settled) raises the refusal and leaves the folder exactly as it found it: no `pg_catalog.csv`, no `record.md`, no
  reader seeded, the file list the same before and after.
- Mutants of each new guard, killed or written down as equivalent; then a dry run with a stand-in for the model that
  writes out each reader's first-turn system prompt and proposal prompt without calling anything, read whole by me
  before the sitting; then the sitting, announced in all hands first.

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

## Draft 2: what review 1 changed

1. Required 1: `choose()` resolves the words before anything else, and a third choosing is tested to leave the folder
   as it found it.
2. Required 2: the wiring is named (`propose`'s new `words` parameter, `PROPOSE_REST` in one place), and the real
   path is tested end to end for a second choosing, beside the first's existing test.
3. Required 3: the refusal's exact words and type, `SystemExit` ending "Nothing asked."
The suggestions are taken: the passage reads "which he wrote himself; you read each a chapter at a time",
`choosing_words`'s return shape is given, and `choosing_dir()` is said to be unchanged under What changes.

## Building draft 2 (12-12)

- Red first: 7 new test cases in test_group.py (the first choosing's words byte for byte; the second's naming both
  books in order; a later choosing refusing, at 3, 4 and 10; a second choosing's real path, the process faked; a
  third choosing leaving its folder as found). 6 failed on the missing `choosing_words`; the seventh, the third
  choosing, failed because the program ran the whole choosing instead of refusing (it reached the picks, where the
  fake had none). The 109 earlier tests passed throughout.
- One change to a fake: the test's `Readers` knew a proposal by its opening, `PROPOSE`; it now knows one by its
  closing line, "BOOK: <title> | <author>", which every choosing's proposal prompt ends with.
- Green: `PROPOSE_REST` holds everything after the first sentence, once; `PROPOSE` is rebuilt from it and was
  compared with the old string before the file was written (identical). `CHOOSING_2` is the second passage, its
  second sentence taken from `CHOOSING` rather than retyped. `choosing_words(n)` as the spec gives it. `propose()`
  takes `words`; `choose()` calls `choosing_words` on the line after `choosing_dir()`, before the catalogue. 116
  group tests pass; with the fresh, measures and blind suites, 294.
- Mutants, 7, each parse-checked, the controls passing before and after, the file restored by copy and compared: a
  later choosing given the second's words; the words resolved only at the proposals (after the fetch and the
  seeding); `propose` sending `CHOOSING` as its book; `propose` sending the old `PROPOSE`; `choose` asking always for
  choosing 1's words; the second passage without its second sentence; the refusal a ValueError. All 7 killed.
- The dry run: the real `choose()` and `turn()` in a scratch folder with `choosing/01/book.txt`, only the process
  replaced (any command but claude refused), seeding a no-op, a one-book stand-in catalogue. 6 first turns, one a
  reader, and 18 resumed turns; the talk, the picks and `book.txt` ran through. I read the six appended system
  prompts and the proposal prompt whole: each names both books in order; no identity ends on The Final Empire (Cora
  keeps her fantasy and The Hobbit, which are hers); none says "this book"; the six proposal prompts are the same,
  opening "The group has finished The Interesting Narrative of the Life of Olaudah Equiano." The real `choosing/`
  still holds only `01`.
- Unchanged and seen in the dry run, outside this spec: the system prompt's general text says "this conversation ends
  after each chapter" at a choosing too, and has a line break inside "Use recall when you want to / return". Both
  were there at the first choosing and are in its record.
- The private files after the build: group.py sha256 4377a9433a91c208..., test_group.py ddbff36ff1168690...; they
  stay in the private folder.
- Review 2, of the build (APPROVE, no required changes; `2026-12-12-reading-group-choosing-2-review-2.md`). Its four
  mutants: three killed, one survived, `n == 1` widened to `n <= 1`, which no caller can reach (`choosing_dir()`
  starts at 1). Suggestion 1, taken: the refusal test also runs at 0 and -1; against that mutant it fails twice, with
  the controls passing before and after. Suggestion 2, taken: the test fake knows a proposal by `group.PROPOSE_REST`
  itself, not a copied line. 118 group tests, 296 in all; group.py unchanged (sha256 4377a9433a91c208...),
  test_group.py e5f29076ddc7c21b.... The reviewer's own copy showed 5 failures and 24 errors before and after alike;
  they came from two backups older tests read (group.py.bak-before-read, group.py.bak-before-choose) and repair.py,
  which I left out of its bundle. All three are in the private folder, where every test passes.
