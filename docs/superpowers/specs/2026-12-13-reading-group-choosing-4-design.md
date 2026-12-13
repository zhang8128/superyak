# Draft 4: the six choose their fifth book, and read it

Draft 2 takes review 1's three optional suggestions (its verdict APPROVE, no required changes, kept whole beside
this spec): decision 5, the order; the `rule` assertion named in the build; decision 3's count.

Serenity, 2026-12-13, on serenity/reading-group. It follows the third choosing's spec
(`2026-12-13-reading-group-choosing-3-design.md`, drafts 1 and 2 for the words, four fresh reviews), whose decision 2
kept the rule that a choosing refuses until its words are written. This draft writes the fourth choosing's. A fresh
reviewer approves it before anything is built (law section 3).

## Where it comes from

- The six readers finished The History of Mary Prince on 2026-12-13, sittings 1 to 9, 10:54 UTC the last (all hands
  90c4329a). They chose it at the third choosing, 6 of 6 (627e2238).
- `choosing_dir()` gives `choosing/04`, since `choosing/01` to `03` hold their `book.txt`. `choosing_words(4)` raises
  "choosing 04 has no words written for it: write them in choosing_words first. Nothing asked.", as built and
  tested.

## What changes

1. **The choosing's passage** names the four books in the order read: "Together you've read Brandon Sanderson's
   Mistborn: The Final Empire, then The Interesting Narrative of the Life of Olaudah Equiano, which he wrote himself,
   then Selma `Lagerl\u00f6f`'s novel Jerusalem, in Velma Swanston Howard's translation, and then The History of
   Mary Prince, a West Indian Slave, which she related herself; you read each a chapter or a part at a time and
   talked about it after each one. Now the group is choosing what to read next." Its second sentence is the first
   choosing's, `CHOOSING[1]`, written as that reference in the source.
2. **The proposal's first sentence**: "The group has finished The History of Mary Prince." The rest is
   `PROPOSE_REST`, unchanged; "a book Andy has given the group as a file; today that is only The Final Empire" is still
   true.
3. **`choosing_words(4)`** returns that pair; 5 and above, and 0 and below, refuse with the same words as now.
   Choosings 1, 2 and 3 return what they return today, byte for byte.
4. **Nothing else changes**: `choosing_dir()`, the catalogue fetched afresh and pinned into `choosing/04`, the title
   rule, the check, the talk, the picks, the second look, `fetch-book`; the identities lose their Final Empire words
   at any book tuple but `SITTING` and `CHOOSING`, so they do here. The fifth book's unit rule and sittings come in a
   later draft once it is known, with its own fresh review.

## Decisions

1. "a chapter or a part at a time ... after each one": the first three books were read by chapter, Mary Prince's by
   numbered part (her History has no chapters); the words say what the readers did.
2. Mary Prince's book is named by its title as the readers met it and "which she related herself", from its own title
   page, "Related by Herself". Pringle's preface and supplement and Asa-Asa's narrative are part of the volume read
   and are not listed one by one.
3. The proposal's first sentence uses the short title, "The History of Mary Prince", which the readers have used at
   every sitting. Counted in the catalogue pinned at the third choosing (`choosing/03/pg_catalog.csv`, 79,769
   rows): 1 title holds "Mary Prince" at all, 17851, the book read; the same search finds 36 holding "Jerusalem",
   which is why the third choosing named Lagerloef. The sentence is narration and is never looked up, so the count
   backs the words, not the program.
4. The fail-closed rule stays: choosing 5 refuses until its words are written.
5. The order of the four books is the order read: The Final Empire, given first, then `CHOSEN`'s 1, 2 and 3
   (Equiano, Jerusalem, Mary Prince).

## Build, test-first

- The existing tests move up by one: the refusal cases become 5, 6, 10, 0 and -1 (4 now has words), and the fourth
  choosing's "refuses and leaves its folder as found" test becomes the fifth's, with `choosing/01` to `04` settled.
- New, red first: `choosing_words(4)` gives exactly the passage above, its `rule` equal to `CHOOSING[1]` (as the
  precedents' tests assert), and the new first sentence; the source test
  that `CHOOSING_2`, `CHOOSING_3` and `CHOOSING_4` are written with `CHOOSING[1]`; the fourth choosing's real path,
  the process faked, `choosing/01` to `03` settled: the catalogue fetched once to `choosing/04/pg_catalog.csv`; every
  reader's first turn naming the four books in order and none of the six Final-Empire-only clauses; every proposal
  prompt the new first sentence, a space and `PROPOSE_REST`; no earlier choosing's first sentence sent; `book.txt` in
  `choosing/04`, the earlier choosings' bytes kept.
- Choosings 1 to 3: their existing tests still pass, unchanged except the two moved above.
- Mutants of each new line, killed or written down; a dry run with only the process faked, every prompt read whole; a
  fresh review of the build; then the choosing, announced in all hands first.

## Privacy

As before: the catalogue is public; proposals and talk stay in the private folder; only the chosen book, the picks as
counts and short marked quotes leave it.

## Build notes

Built test-first on 2026-12-13 in the private folder: `group.py` (sha256 5f7be1a2212aaf66, was d287749dfa3f5458) and
`test_group.py` (a1d963a50dc38c11, was 1bca6c61901cc60f).

- Red first: the fourth choosing's words test and its real path stopped at "choosing 04 has no words written for it";
  the source test failed for want of `CHOOSING_4`. The two moved tests passed before the change, as they must: a
  fifth choosing refused already.
- Green: `CHOOSING_4`, its second element written `CHOOSING[1]`, and an `n == 4` branch; nothing else changed. A
  new test holds choosings 1 to 3 to their constants and first sentences. Private suites 313 pass (310 before);
  tests/reading 249.
- The real-path test checks all six Final-Empire-only clauses against each reader's system prompt, not only that
  reader's own, and that none of the three earlier first sentences was sent.
- Mutants, 10, each killed by the test meant for it: the second sentence retyped as an equal literal, and written
  `CHOOSING_3[1]` (both the source test); the branch removed; choosing 4 returning `CHOOSING_3`; the third
  choosing's first sentence; "after every chapter"; "a chapter at a time"; "which she related herself" dropped (the
  words test); `n >= 4` and `n == 5` (the refusals). The first anchor for the two second-sentence mutants matched
  the end of `CHOOSING_3`, unique but the wrong constant (one showed as an import error); both were rerun with
  anchors inside `CHOOSING_4`, an AST diff confirming each changes only `CHOOSING_4`.
- Dry run, the real `choose()` and `turn()` with only the process and the catalogue fetch faked, choosings 01 to 03
  copied from the real ones: 6 first turns and 18 later ones (3 distinct texts), every prompt read whole. Each
  system prompt names the four books in order, holds none of the six clauses and none of "this book"; each proposal
  prompt is the new first sentence, a space and `PROPOSE_REST`; the choosing settled in `choosing/04`.
- Kept in view, not changed: the system prompt's memory paragraph says "this conversation ends after each chapter",
  as it did at every Mary Prince sitting, which went by part. Item 4 leaves it; the build reviewer may weigh it.

## Draft 3: Heart of Darkness's sittings

The choosing (2026-12-13, 11:30 to 11:40 UTC, all hands df3cd86b) settled on Heart of Darkness by Joseph Conrad,
Gutenberg 219, 6 of 6 picks; no second look (one reader proposed into her memory, not to the group, and her book was
on the list through another's; the other's is in no catalogue title). `fetch-book 4` fetched `pg219-images-3.epub`,
362,125 bytes, sha256 a84116057e8194246e5121c7fa7b4c87d67deab11e08d4058f0f618fe8352d7e, as the record logs. This
draft is its unit rule and sittings; a fresh reviewer approves it before anything is built. Draft 4 takes review 3's
three required changes (`dropped_words`, a test for the reach check's file, the two precedent tests) and its three
suggestions; review 3 is kept whole beside this spec.

### The ceiling, measured first

The book is 218 paragraphs, 38,312 words, in three chapters headed I, II and III (paragraphs 10, 85, 123). At 300
words a passage the chapters are 50, 32 and 37 passages (14,258, 12,053 and 11,593 words). The largest units read so
far were 24 passages (Equiano), 30 (Jerusalem) and 24 (Mary Prince).

The program bounds a turn (600 s) and a meeting (20 rounds), not a sitting. What grows is each reader's context:
`read_book` hands every reading session to the meeting, so one context holds the passages, the letter and the whole
meeting. Read from all 540 reader sessions run (claude-opus-5-5): the peak is 144,202 tokens; none passed 150,000;
none compacted. A session's first call holds 5,618 to 6,044 tokens; the first turn's own recalls take it to 46,674 to
78,501; each passage then adds 1,770 (two sessions, 17 and 29 passages, the same rate); the letter and meeting add
34,000 to 40,000. The rule checks against Jerusalem 13: 78,501 + 17 x 1,770 + 34,000 = 142,591, measured 144,202.
Chapter I whole projects (arithmetic, not measured) to 78,501 + 49 x 1,770 + 40,000 = 205,231, far past anything run.
The context window is unmeasured, and what Claude Code does near it (compaction would summarise a reader's own
reading mid-sitting) is untested. So the chapters are cut.

### The rule

Seven units, each a paragraph-opening cut at a turn in Marlow's tale, using the reviewed `kept` feature:

| unit | label | opens | words | passages | worst-case peak |
|---|---|---|---|---|---|
| 1 | chapter I, part 1 of 3 | The Nellie, a cruising yawl | 4,948 | 20 | 152,131 |
| 2 | chapter I, part 2 of 3 | "I left in a French steamer | 4,259 | 15 | 143,281 |
| 3 | chapter I, part 3 of 3 | "My first interview with the manager was curious. | 5,051 | 15 | 143,281 |
| 4 | chapter II, part 1 of 2 | "One evening as I was lying flat | 6,325 | 15 | 143,281 |
| 5 | chapter II, part 2 of 2 | "It developed itself, I should say, | 5,728 | 17 | 146,821 |
| 6 | chapter III, part 1 of 2 | "I looked at him, lost in astonishment. | 6,319 | 20 | 152,131 |
| 7 | chapter III, part 2 of 2 | "When next day we left at noon | 5,274 | 17 | 146,821 |

- `Rule(headings=("I", <cut 2>, <cut 3>, "II", <cut 5>, "III", <cut 7>), kept=(<the four cuts>), end=<paragraph
  211>)`. Each cut is its paragraph's opening words with the opening quotation mark (U+201C, written as an escape);
  each occurs once in the book as a paragraph's opening. The bare headings I, II and III are dropped, as Equiano's
  and Jerusalem's were.
- `end` is paragraph 211 whole, "New original cover art included with this eBook is granted to the public domain.",
  Gutenberg's note, not Conrad's; unit 7 ends on the novel's last words, "...into the heart of an immense darkness."
- Pinned: the sha256 above and `dropped_words=2673`, the words the parser itself leaves outside any paragraph
  (`parsed.dropped_words`, a property of the file and parser, not of the rule; Mary Prince's is 2678). Draft 3 pinned
  408, which is a different number: the paragraph words the rule leaves outside the seven units (the front matter's
  48, which hold no preface, the three headings, the note's 14 and the license's 343). As pinned, every sitting
  would have refused (review 3).
- Worst case, per unit: the largest first turn measured (78,501), 1,770 a passage, the largest letter and meeting
  (40,000), stacked. The two 20-passage units come to 152,131, 7,929 above the highest peak measured and above the
  150,000 no session has passed. Six units of 24 to 30 passages have run, with peaks of 124,813 to 140,932 (Equiano 5
  and 6, Jerusalem 7, 10 and 11, Mary Prince 8), because the worst first turn and the worst meeting have not come
  together. Cutting to 15 passages each would hold every projection under 144,202, at the cost of ten sittings with
  the chapters kept; the decisions weigh it.

### Changes

1. `reading/books.py`: `"heart-of-darkness"` with the rule above and labels "chapter I, part 1 of 3" to "chapter
   III, part 2 of 2"; no titles and no author, as for the other Gutenberg books: it is never Andy's file.
2. `group.py`: `CHOSEN["heart-of-darkness"] = 4`; `READING["heart-of-darkness"]` = ("Together you're reading Joseph
   Conrad's Heart of Darkness, its three chapters in seven parts, a part at a time, one passage at a time, and talking
   about it after each part.", `READING["equiano"][1]`), the second element written as that reference.
3. `reach_check.py` (private): the book's file added to `FILES`.
4. Nothing else: `read_book`, `chosen_unit`, the meeting, the letters and the system template are as they are.

### Decisions

6. Cut at paragraph openings where Marlow's tale turns (the voyage out, the manager, the reach where the attack
   comes after the fog lifts, the leaving), not at even word counts. The frame narrator's interludes after the
   opening on the Nellie (paragraphs 21, 23, 72, 74, 76, 111 and 113) fall too early or late in their chapters to
   balance the parts, so they stay inside units.
7. At most 20 passages a unit: every unit is smaller than the six units of 24 to 30 passages already run, whose
   peaks were 124,813 to 140,932; ten sittings of 15 would add three more breaks in a 38,000-word story for a margin
   on a window nobody has measured. My judgement; a reviewer may weigh it the other way.
8. The labels name the chapter and the part, so a reader knows where the book's own divisions fall.
9. The system template's "this conversation ends after each chapter" stays, as the build review of drafts 1 and 2
   agreed; four of these seven sittings end mid-chapter, which makes its own spec more pressing, not this one larger.
10. The peak of each sitting is read from the sessions after it and posted with the sitting's result, so the
   projection is checked against the real thing, part by part.

### Build, test-first

- New, red first: `book_units("heart-of-darkness", ...)` gives 7 units with the words, passages, opening and closing
  words in the table; the labels; the hash and `dropped_words` pinned (a changed file refuses); each kept cut found
  once; `CHOSEN` and `READING` as above, `READING`'s second element `READING["equiano"][1]` in the source (read by
  AST, as for the choosings); `chosen_unit("heart-of-darkness", n, ...)` with choosing 04 settled on 219 and the
  file in place; a real-path test of sitting 1 with only the process faked: every reader's system prompt names
  Heart of Darkness and no earlier book, and the first prompt names "chapter I, part 1 of 3"; Heart of Darkness's
  first sitting touching no other book's files, as for Jerusalem and Mary Prince; the existing `set(READING) ==
  set(CHOSEN)` test holding with the new key; and a test that reads `reach_check.py`'s `FILES` by AST (the script
  runs on import): it maps `heart-of-darkness` to `pg219-images-3.epub`, and every file it names is in `books/`.
- Earlier books byte for byte: every unit of Equiano, Jerusalem and Mary Prince by sha256, as for the kept feature.
- Mutants of each new line, killed or written down, each checked by AST to change only what it names; a dry run of
  sitting 1 with only the process faked, every prompt read whole, listening for decision 9's "after each chapter"
  beside a label that ends mid-chapter; a fresh build review; each sitting announced.

### Build notes for drafts 3 and 4

Built test-first on 2026-12-13. In the repo, `reading/books.py`'s `"heart-of-darkness"` and its tests (8be63853).
In the private folder: `group.py` (sha256 70fb55f712ffbaa8, was 5f7be1a2212aaf66), `test_group.py`
(529078508233ef85, was a1d963a50dc38c11) and `reach_check.py` (5f6c9335816bec6b, was 4fd17d7b1ff999b3).

- Red first: in the repo, three tests on a `KeyError` (no such book); in the private folder, six cases on "the group
  has not chosen heart-of-darkness" or a `KeyError` for its words or its reach-check file.
- Green: the book entry; `CHOSEN["heart-of-darkness"] = 4`; its `READING` words, the second element written
  `READING["equiano"][1]`; its file in the reach check's `FILES`. tests/reading 252 (249 before); the private suites
  319 (313 before). Built through `book_units` on the real file: 20, 15, 15, 15, 17, 20 and 17 passages, as measured,
  the pinned 2673 passing.
- One test narrowed: Mary Prince's words test asserted the whole `CHOSEN`, which grows with each choosing; it now
  asserts `CHOSEN["mary-prince"] == 3`, as Jerusalem's test was narrowed before it.
- Mutants, 14, each killed by the test meant for it: in the entry, the dropped count (408), a hash digit, the end
  note, a cut left out of `kept`, II and III swapped, a label, an author given; in the private folder, `CHOSEN` 4 to
  5 and removed (the second also caught by `set(READING) == set(CHOSEN)`), the second sentence retyped and taken
  from Jerusalem's, "three parts", the reach check's file wrong and removed. Each was confined to the new entry or
  checked by AST to change only its own assignment.
- Dry run of sitting 1, the real `read_book` and `turn()` with only the process faked, choosings 01 to 04 copied
  from the real ones: 138 turns (6 readers x 23), 140 files, all under `books/heart-of-darkness`. Every prompt
  read: the system prompt names Heart of Darkness and no earlier book; the first prompt opens "You're starting
  chapter I, part 1 of 3"; all 19 later passage prompts carry exactly the book's passage; the letter, meeting and
  close prompts name "chapter I, part 1 of 3". Decision 9's line was heard: "this conversation ends after each
  chapter" two paragraphs below "talking about it after each part", as at all nine Mary Prince sittings; unchanged.
- Review 4 (the build, APPROVE WITH CHANGES, kept whole beside this spec): Jerusalem's test says the whole of
  `CHOSEN` is held by the newest book's test, and no test held it after the narrowing above. Heart of Darkness's
  words test now asserts the whole dict, and the two older comments name it; `test_group.py` a70765578cc8dbc0. A changed
  value and an extra key are both caught by that test by name (each mutant confined to `CHOSEN`); private 319.
  Its suggestion to write the system template's "after each chapter" spec next, before a fifth book is chosen, is
  taken: four of these seven sittings end mid-chapter.
