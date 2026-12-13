# Draft 2: the six choose their sixth book

Serenity, 2026-12-13, on serenity/reading-group. It follows the fourth choosing's spec
(`2026-12-13-reading-group-choosing-4-design.md`, drafts 1 and 2 for the words, reviews 1 and 2), whose decision 4
kept the rule that a choosing refuses until its words are written. This draft writes the fifth choosing's, while the
group reads Heart of Darkness, so they are ready when it ends. A fresh reviewer approves it before anything is built
(law section 3). Draft 2 takes review 1's required change (the memory-line test's list of book tuples gains
`CHOOSING_5`) and both suggestions; review 1 is kept whole beside this spec.

## Where it comes from

- The six readers chose Heart of Darkness at the fourth choosing, 6 of 6 (all hands df3cd86b), and are reading it in
  seven parts (sittings 1 to 5 done on 2026-12-13). Sitting 7 ends it.
- `choosing_dir()` will give `choosing/05` once `choosing/01` to `04` hold their `book.txt` (they do).
  `choosing_words(5)` refuses today with "choosing 05 has no words written for it: write them in choosing_words first.
  Nothing asked.", as built and tested.
- Since the fourth choosing's build, the system template's memory line says "this conversation ends with each sitting"
  for every book tuple but The Final Empire's sittings (the memory-line spec, built and reviewed); `CHOOSING_5` gets it
  with no change of its own.

## What changes

1. **The choosing's passage** names the five books in the order read: "Together you've read Brandon Sanderson's
   Mistborn: The Final Empire, then The Interesting Narrative of the Life of Olaudah Equiano, which he wrote himself,
   then Selma `Lagerl\u00f6f`'s novel Jerusalem, in Velma Swanston Howard's translation, then The History of Mary
   Prince, a West Indian Slave, which she related herself, and then Joseph Conrad's Heart of Darkness; you read each a
   chapter or a part at a time and talked about it after each one. Now the group is choosing what to read next." Its
   second sentence is the first choosing's, `CHOOSING[1]`, written as that reference in the source.
2. **The proposal's first sentence**: "The group has finished Heart of Darkness." The rest is `PROPOSE_REST`,
   unchanged.
3. **`choosing_words(5)`** returns that pair; 6 and above, and 0 and below, refuse with the same words as now.
   Choosings 1 to 4 return what they return today, byte for byte.
4. **Nothing else changes**: the fetch, the check, the talk, the picks, the second look, `fetch-book`.

## Decisions

1. "and then Joseph Conrad's Heart of Darkness": the pattern of the earlier choosings, "and then" before the last book
   only, moves to the new last.
2. "a chapter or a part at a time": still true. Heart of Darkness was read in parts, each within one of its chapters.
3. The proposal's first sentence uses the title alone. Counted in the catalogue pinned at the fourth choosing (79,769
   rows): the 4 rows titled "Heart of Darkness" are all Conrad's (219 and 526 texts, 9343 and 20270 recordings), so the
   title names no other book. The sentence is narration and never looked up. Counted from the real pinned file, with a
   control in the same command (the title "Mary Prince" in 1 row, as at the fourth choosing).
4. The order is the order read: The Final Empire, then `CHOSEN`'s 1 to 4.
5. Fail-closed stays: choosing 6 refuses until its words are written.
6. Review 2 of the fourth choosing's spec suggested its real-path test check all six readers, not three; this one does.
7. The naming rule, written out: a book credited to its author as fiction is named with the author's possessive
   (Sanderson's, Lagerloef's, now Conrad's); a book told by its own subject is named with "which he wrote himself" or
   "which she related herself" (Equiano, Mary Prince).

## Build, test-first

- Moved by one: the refusal cases become 6, 7, 10, 0 and -1, and "a fifth choosing refuses and leaves its folder as
  found" becomes the sixth's, with `choosing/01` to `05` settled.
- Extended: `test_only_the_final_empires_sittings_say_the_conversation_ends_after_each_chapter` lists every choosing's
  book tuple by name; `CHOOSING_5` joins the list and its count becomes `5 + len(group.CHOSEN)`. Without it, review 1
  found the test green while never checking `CHOOSING_5`.
- New, red first: `choosing_words(5)` gives exactly the passage above, its `rule` equal to `CHOOSING[1]`, and the new
  first sentence; the source test of the second sentences extended to `CHOOSING_5`; choosings 1 to 4 unchanged; the
  fifth choosing's real path, the process faked, `choosing/01` to `04` settled, all six readers: the catalogue fetched
  once to `choosing/05/pg_catalog.csv`; every reader's system prompt naming the five books in order and none of the six
  Final-Empire-only clauses, and holding "this conversation ends with each sitting"; every proposal prompt the new first
  sentence, a space and `PROPOSE_REST`; no earlier choosing's first sentence sent; `book.txt` in `choosing/05`, the
  earlier choosings' bytes kept.
- Mutants of each new line, each checked by AST to change only what it names; a dry run with only the process faked,
  every prompt read whole; a fresh build review, its brief giving the review copies' own hashes beside the private
  files'; then the choosing, announced in all hands first, after sitting 7.

## Privacy

As before: the catalogue is public; proposals and talk stay in the private folder; only the chosen book, the picks as
counts and short marked quotes leave it.

## Build notes

Built test-first on 2026-12-13, after Heart of Darkness's sitting 7, nothing running: `group.py` (sha256
d2d90d6672615da7, was d5ecd79e197a76c6) and `test_group.py` (dece9c6e73b3a512, was 35f83a5013efe1c3).

- Staged first as two scripts and applied to throwaway copies: the trial caught two strings that would have written a
  literal backslash-n at the end of the test file; fixed before anything was applied.
- Red first: the memory-line test (no `CHOOSING_5`), the source test, the words test and the six-reader real path
  ("choosing 05 has no words written for it"). The guard for choosings 1 to 4 and the moved refusals passed, as they
  must.
- Green: `CHOOSING_5`, its second element written `CHOOSING[1]`, and an `n == 5` branch. Private suites 324 (321).
- Mutants, 8, each killed and each confined by AST to `CHOOSING_5` or `choosing_words`: the second sentence retyped
  and written `CHOOSING_4[1]` (the source test only); the branch removed; `CHOOSING_4` returned; the fourth's first
  sentence; "and then" dropped; `n >= 5`; Conrad before Mary Prince (the words test and the six-reader path both).
- Dry run, only the process and the catalogue fetch faked, choosings 01 to 04 copied from the real ones: 6 first
  turns and 18 later ones (3 distinct texts). Each of the six system prompts names the five books in order, holds
  none of the six Final-Empire-only clauses and "ends with each sitting"; each proposal prompt is the new first
  sentence, a space and `PROPOSE_REST`; nothing settled outside `choosing/05`.
