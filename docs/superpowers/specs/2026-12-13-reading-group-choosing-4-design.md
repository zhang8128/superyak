# Draft 2: the six choose their fifth book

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
