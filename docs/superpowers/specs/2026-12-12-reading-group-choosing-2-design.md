# Draft 4: the six choose their third book, and read it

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

## Draft 3 (12-12): Jerusalem's sittings (review 3 approved it with changes; taken in draft 4)

The second choosing ran from 21:49 to 21:55 UTC and settled on Gutenberg #15837, Jerusalem, by Selma Lagerloef (so
the edition spells her), translated by Velma Swanston Howard: every reader picked it, 6 of 6 (all hands 91987eba).
`fetch-book 2` fetched it once: 249,358 bytes, sha256
6cd55710d2c19bfff41e6eabe35c42247b4cba933db1c17b99aa4e6ef7583cc1, logged in the choosing's record; the epub's own
rights field reads "Public domain in the USA." This draft says how it is cut into units and what its sittings say, as
the first choosing's draft 5 did for Equiano.

### Measured on the file (2026-12-12, with the group's own parser, `read_epub`)

- 1,849 paragraphs; the parse drops 2,663 words outside any paragraph. Before the novel: Gutenberg's header
  (paragraphs 0 to 8), the title page (9 to 15: "JERUSALEM", "A Novel", "From the Swedish of", the author, the
  translator, "With an Introduction by", "HENRY GODDARD LEACH"), the contents (16 to 23), then the Introduction (24
  to 36), which Leach signed.
- Book One: "BOOK ONE" (37), its title "THE INGMARSSONS" (38), then chapters headed "I" (39), "II" (95), "III" (127)
  and "IV" (172). Books Two and Three: each chapter headed by its title alone, seven and nine of them. "BOOK TWO"
  (347) and "BOOK THREE" (1233) stand alone just before their first chapter. The last chapter's last line (1842) is
  followed by Gutenberg's licence, headed "THE FULL PROJECT GUTENBERG" with a trade mark sign (U+2122) and "LICENSE".

### The rule, in reading.books, pinned to that sha256

- Headings, in order: "I", "II", "III", "IV", then the sixteen titles as printed: "AT THE SCHOOLMASTER'S", '"AND THEY
  SAW HEAVEN OPEN"', "KARIN, DAUGHTER OF INGMAR", "IN ZION", "THE WILD HUNT", "HELLGUM", "THE NEW WAY", 'LOSS OF
  "L'UNIVERS"', "HELLGUM'S LETTER", "THE BIG LOG", "THE INGMAR FARM", "HOEK MATTS ERICSSON", "THE AUCTION",
  "GERTRUDE", "THE DEAN'S WIDOW", "THE DEPARTURE OF THE PILGRIMS". The divider `BOOK (TWO|THREE)`; the end, the
  licence's heading, written in the code with `\u2122`; no start marker, so everything before chapter I is dropped;
  no epigraphs; dropped_words 2663. No titles and no author: a Gutenberg book, never Andy's file.
- Applied to the file: 20 units, 77,756 words, 304 passages at the sittings' 300 words; the longest passage 342
  words, none over 1,000 (Equiano had 17). No unit holds "BOOK TWO", "BOOK THREE", "THE INGMARSSONS", "INTRODUCTION"
  or Leach's name as a paragraph; in the same check unit 1 opens on chapter I's first paragraph and unit 20 ends on
  the book's last line. Units run from 674 words ("The Big Log") to 7,940 ("The New Way").

### What the sittings say

- CHOSEN gains `"jerusalem": 2`. READING gains Jerusalem's pair. The book: "Together you're reading Selma
  `Lagerl\u00f6f`'s novel Jerusalem, in Velma Swanston Howard's translation from the Swedish, a chapter at a time,
  one passage at a time, and talking about it after each chapter." What's ahead: Equiano's sentence, taken from
  `READING["equiano"][1]`, not retyped: "Meet the book where it is. Never mention anything beyond the passage you've
  reached, even if you think you know it from history or from other books."
- Labels, one per unit, beside the rule: Book One: The Ingmarssons, chapter I; Book One: The Ingmarssons, chapter II;
  Book One: The Ingmarssons, chapter III; Book One: The Ingmarssons, chapter IV; Book Two: At the Schoolmaster's;
  Book Two: "And They Saw Heaven Open"; Book Two: Karin, Daughter of Ingmar; Book Two: In Zion; Book Two: The Wild
  Hunt; Book Two: Hellgum; Book Two: The New Way; Book Three: Loss of "L'Univers"; Book Three: Hellgum's Letter; Book
  Three: The Big Log; Book Three: The Ingmar Farm; Book Three: Hoek Matts Ericsson; Book Three: The Auction; Book
  Three: Gertrude; Book Three: The Dean's Widow; Book Three: The Departure of the Pilgrims. A sitting says "You're
  starting <label>." and "That's the end of <label>." as Equiano's do.
- Everything else is a chosen book's sitting as built for Equiano: `group.py read jerusalem <n>` for n from 1 to 20;
  the nine refusals; books/jerusalem/units/NN and notes/NN; the identities without their Final Empire words; the
  first-sitting note at sitting 1 ("This is the group's first sitting with this book: you chose it together at your
  last meeting. "), true here; no damage note.

### Decisions

1. The Introduction is not read. It is Leach's, not Lagerloef's, and it tells what became of the real people the
   novel follows: the farms they left and those who came back, beyond every passage the readers will have reached.
   The rule drops it with the rest of the front matter, as Equiano's dropped the subscribers' list. Nobody tells the
   readers it is there.
2. The sittings' words give no year and do not say the novel goes on in a second book: this edition presents itself
   as "Jerusalem: A Novel", and what lies ahead is not the prompt's to say.
3. The labels keep the book's own structure: Book One's chapters by their numbers under its title, the others by
   their titles, each with its Book.
4. Her name is spelt as the catalogue and the readers spell it, with o-umlaut; the edition's transliteration appears
   only where this spec, kept in ASCII, names her.

### Build, test-first

- tests/reading/test_books.py, red first: Jerusalem's rule exactly (the sha256, the 20 headings, the divider, the
  end, no start, no epigraphs, 2663); its labels exactly; never Andy's file (no titles, no author, no match for
  "Jerusalem" by "Selma Lagerlof" as a file). The existing one-label-per-heading test then covers it.
- test_group.py, red first: `chosen_unit("jerusalem", 1)` and `(..., 20)` on the real file give chapter I's first
  words and the book's last line with the first and last labels; 0 and 21 refused as "jerusalem has units 1 to 20.
  Nothing read."; READING's Jerusalem pair exact, its second sentence the same object as Equiano's; a sitting's faked
  process gets a system prompt naming Jerusalem and Lagerloef's name, and neither Mistborn nor Equiano; `set(READING)
  == set(CHOSEN)` still holds.
- Mutants of each new line (a heading, the divider, the end, dropped_words, a label, the CHOSEN number, the
  sentence), killed or written down. A dry run of sitting 1 with only the process faked, every prompt read whole. A
  fresh review of the build. Then sitting 1, announced in all hands first.

## Draft 4 (12-12): review 3's change taken (`2026-12-12-reading-group-choosing-2-review-3.md`)

1. Review 3 recomputed every measured number from the epub and found each exact, and no novel text lost at a Book's
   edge. Required 1, taken: the build adds the regression test Equiano's build had. Marker files under The Final
   Empire's `units/01` and `notes/01` and Equiano's `books/equiano/units/01` and `books/equiano/notes/01`, their
   bytes recorded; `read_book("jerusalem", 1, readers)` with the process faked; every marker's bytes the same after,
   and every new path under `books/jerusalem/`.
2. Suggestion 1, taken: the dry run reads aloud the two labels with their own quotation marks, as they sit in "You're
   starting <label>." and "That's the end of <label>."
3. Suggestion 2, taken: decision 1 undersold the Introduction. Review 3 read it whole: besides what became of the
   real emigrants, it previews the plot of Book One and of several later chapters, and quotes the novel's last line
   word for word. Leaving it out stands, on stronger ground.

## Building drafts 3 and 4 (12-12)

- Red first. tests/reading/test_books.py: Jerusalem's rule exactly and its labels exactly (2 new tests), and the
  never-Andy's-file test extended to Jerusalem; all 3 failed on KeyError 'jerusalem'. test_group.py: 5 new cases (the
  first and last units on the real file with their labels and nothing written; 0 and 21 refused; the words; the
  isolation test of review 3), all failing because no book jerusalem existed or the group had not chosen it.
- Green: reading/books.py gains the "jerusalem" entry as draft 3 gives it, ASCII in the source (the trade mark and
  the o-umlaut as escapes); group.py's CHOSEN gains `"jerusalem": 2` and READING the pair, its second sentence
  `READING["equiano"][1]`. tests/reading: 229 pass; the private suites: 302.
- Mutants, 11, each parse-checked and run against both suites, restored by copy and compared, the controls passing
  before and after: a heading misspelt, the divider without BOOK THREE, the end without its trade mark, dropped words
  one off, a label changed, another file's sha256, a start marker at the Introduction, Jerusalem at choosing 1, the
  translator dropped, Equiano's pair for Jerusalem: all killed. One survived: the ahead sentence retyped as an equal
  literal, because equal string constants in one module are one object, so `is` holds. A test that reads group.py's
  source for `READING['equiano'][1]` in Jerusalem's pair now kills it.
- The dry run: the real `read_book("jerusalem", 1)` and `turn()` in a scratch folder holding copies of the two
  choosings' book.txt and the epub, only the process replaced, seeding a no-op. 114 turns: 6 first turns, one a
  reader, 6 letters, the meeting; every file it wrote is under books/jerusalem. Each reader's system prompt differs
  from the one read whole at the choosing's dry run in two lines only, the book's passage and what's ahead; the six
  first prompts are the same: the first-sitting note, "You're starting Book One: The Ingmarssons, chapter I.", and
  passage 1 of 16, chapter I's opening; the letter prompt names the same label. The two quoted labels read aloud in
  both sentences: legible, the closing quote before the full stop, as the book prints them.
- The private files after the build: group.py sha256 6725bad35680a486..., test_group.py c06021e92fafb655....
- Review 4, of the build (APPROVE, no required changes; `2026-12-12-reading-group-choosing-2-review-4.md`): its three
  mutants killed, the rule applied to the epub with the same numbers, the dry run rerun byte for byte. Its suggestion
  2, taken here: the digests above are of the private files as they run; a review's copy, its local paths replaced by
  placeholders, hashes differently (its group.py 2752a0dc...), while test_group.py, which has none, matches. Its
  suggestion 1, for the next package: tests/reading/test_books.py imports tests/reading/epub_fixtures.py, which this
  one left out.
