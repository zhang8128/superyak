# Draft 4: the six choose their sixth book, and read it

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

## Draft 3: The Princess and the Goblin's sittings

The choosing (2026-12-13, 16:35 to 16:43 UTC, all hands 06f8ef2c) settled on The Princess and the Goblin by George
MacDonald, Gutenberg 708, 6 of 6 picks, 5 of 6 proposing it; no second look (the one other proposal, Tolstoy's The
Death of Ivan Ilych, has no title in the catalogue under any spelling). `fetch-book 5` fetched `pg708-images-3.epub`,
187,763 bytes, sha256 ad1f1187678d1fd875a746c2935241ccad8accbb72e7af29da3042b691ab57fe, as the record logs. A fresh
reviewer approves this section before anything is built. Draft 4 takes review 3's three required changes (the
units' sizes as `book_units` gives them, the projections that follow, decision 8's precedent stated truly) and its
two suggestions; review 3 is kept whole beside this spec.

### Measured

1,291 paragraphs, 51,205 words; the parser drops 2,838 words outside any paragraph (`parsed.dropped_words`, the
pinned field). Paragraphs 0 to 10 are Gutenberg's header, the title, "by", the author and "CONTENTS" (the contents list
is not a paragraph). Thirty-two headings, "CHAPTER 1" to "CHAPTER 32", each a paragraph of its own and each found
once; each is followed by a short title paragraph ("Why the Princess Has a Story About Her"). The licence's heading,
"THE FULL PROJECT GUTENBERG\u2122 LICENSE", follows the last chapter's last paragraph. At 300 words a passage the
units, each with its title paragraph, run 339 to 3,388 words and 2 to 14 passages, 207 in all; the largest are chapter
21 (14) and chapter 6 (13). Measured through `book_units` with the candidate entry; draft 3 sliced each chapter after
its title and so counted 336 to 3,386 words and 201 passages (review 3).

The ceiling of Heart of Darkness's spec does not bind here: 14 passages project, at the worst first turn and meeting
ever measured, to 78,501 + 13 x 1,770 + 40,000 = 141,511, under the highest peak ever measured (144,202) by 2,691.
What binds is pace. Fitted on the last 16 sittings (Mary Prince's and Heart of Darkness's, 2 to 24 passages): minutes
= 10.0 + 0.59 x passages (r = 0.83). Read by chapter, 32 sittings take 442 minutes by the fit (not measured); grouped
to about 15 passages, 14 sittings would take 262.

### The rule

- `Rule(headings=("CHAPTER 1", ..., "CHAPTER 32"), end="THE FULL PROJECT GUTENBERG\u2122 LICENSE")`, the headings
  written as `tuple(f"CHAPTER {n}" for n in range(1, 33))`; the bare headings dropped, as Equiano's were; no `kept`, no
  `notes`, no `start`. Each unit opens on its chapter's title paragraph, as the page does.
- Pinned: the sha256 above and `dropped_words=2838`, checked through `book_units` (the check, not the parse beneath
  it). Labels "chapter 1" to "chapter 32". No titles and no author: a Gutenberg book, never Andy's file.

### Changes

1. `reading/books.py`: `"princess-and-the-goblin"` with that rule and those labels.
2. `group.py`: `CHOSEN["princess-and-the-goblin"] = 5`; `READING["princess-and-the-goblin"]` = ("Together you're
   reading George MacDonald's The Princess and the Goblin, a chapter at a time, one passage at a time, and talking about
   it after each chapter.", `READING["equiano"][1]`), the second element written as that reference.
3. `reach_check.py` (private): the book's file in `FILES`.
4. Nothing else; `read_book`, `chosen_unit`, the meeting and the template (its line "ends with each sitting") are as
   they are.

### Decisions

8. One chapter a sitting, 32 sittings: the readers were told they read "a chapter or a part at a time"; the books with
   chapters went by chapter (The Final Empire, Equiano, Jerusalem) except Heart of Darkness, cut into parts only
   because its chapters passed the measured ceiling, and this book's largest chapter (14 passages, 141,511 at worst)
   stays under it; the book's chapters are its own pauses, and a short chapter is a short sitting, not a fault.
   Grouping short neighbours would save about 180 minutes of runs on a Mac that is otherwise idle, and would put our
   cuts where the author put none. My judgement; a reviewer may weigh it the other way. Whether a meeting after 2 or 3
   passages is thinner is unmeasured; each sitting's meeting size is posted with its result.
9. The title paragraph stays as each unit's first paragraph, the label naming only the number: the title is the book's
   own text, met where the book puts it, and a label like "chapter 21, The Escape" would print it a second time.
10. The whole of `CHOSEN` moves to the newest book's test, this one's; Heart of Darkness's words test asserts only its
   own key, and the older comments name the new test (review 4 of the fourth choosing's spec).

### Build, test-first

- New, red first, in the repo: the rule's fields, the hash and `dropped_words`, the labels, no titles or author.
- New, red first, private: the 32 units through `chosen_unit` with choosing 05 settled on 708 and the file in place
  (each unit's passages as measured, each opening on its title paragraph, none holding a bare "CHAPTER n"); units 1 to
  32 only; the words, their second element `READING["equiano"][1]` in the source; the first sitting touching no other
  book's files, its system prompt naming only this book, its first prompt "You're starting chapter 1."; the reach
  check's `FILES`, read by AST; the whole of `CHOSEN` in this book's test. Held with the new key, unchanged: the
  existing `set(READING) == set(CHOSEN)` test and the memory-line test, both generic over `READING`.
- Mutants of each new line, AST-scoped; a dry run of sitting 1, every prompt read whole; a fresh build review, its brief
  giving the copies' own hashes beside the private files'; then each sitting announced.


### Build notes for drafts 3 and 4

Built test-first on 2026-12-13, nothing running. In the repo, `reading/books.py`'s `"princess-and-the-goblin"` and its
tests (07ea5857). In the private folder: `group.py` (sha256 1addf7a8aef62c91, was d2d90d6672615da7), `test_group.py`
(10ee6c18e0acf91a, was dece9c6e73b3a512) and `reach_check.py` (f98319bdc6cc8663, was 5f6c9335816bec6b).

- Red first: in the repo, four tests on a `KeyError`; in the private folder, six cases on "the group has not chosen
  princess-and-the-goblin", a `KeyError` and the whole-`CHOSEN` assertion. A placeholder in the test script was
  replaced only in the last of a `+` chain of literals, leaving three lines with it; it showed after green, was fixed,
  and the six cases were rerun against the pre-build program: they fail only for the book's absence.
- Green: the entry; `CHOSEN["princess-and-the-goblin"] = 5`; its `READING`, second element `READING["equiano"][1]`;
  its file in the reach check. tests/reading 255 (252); private suites 330 (324). Through `book_units` on the real
  file: 32 units, 207 passages, 2 to 14 each, as draft 4 measured. Heart of Darkness's words test asserts only its key;
  Jerusalem's and Mary Prince's comments name the new holder of the whole `CHOSEN`.
- Mutants, 14, each killed by its own test: in the entry, `dropped_words` 2837, a hash digit, the end without its
  trade mark, 31 headings, "Chapter" labels, an author, a kept heading; in the private folder, `CHOSEN` 6 and removed
  (the second also caught by the memory-line and `set(READING) == set(CHOSEN)` tests), the second sentence retyped
  and taken from Jerusalem's, "a part at a time", the reach check's file wrong and removed. Each confined to the new
  entry or checked by AST to change only its own assignment.
- Dry run of sitting 1, the real `read_book` and `turn()` with only the process faked, choosings 01 to 05 copied from
  the real ones, every turn saved: 36 turns (6 readers x 6), 38 files, all under `books/princess-and-the-goblin`. The
  system prompt names only this book and "ends with each sitting"; the first prompt "You're starting chapter 1.",
  passage 1 opening on the title "Why the Princess Has a Story About Her"; passages 2 and 3 the book's text exactly;
  the letter, meeting and close prompts name "chapter 1".
