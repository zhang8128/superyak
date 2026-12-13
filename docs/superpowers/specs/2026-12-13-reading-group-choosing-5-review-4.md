# Verdict: APPROVE

## Required changes

None. Every check below passed; I found no discrepancy between draft 4's spec, the build notes, and the
delivered code, tests, and dry run.

## Optional suggestions

1. The build notes say "tests/reading 255 (252)" (a gain of 3), but `repo.diff` adds only two new top-level
   test functions (`test_the_princess_and_the_goblins_rule_is_the_one_measured_on_gutenbergs_epub3` and
   `test_the_princess_and_the_goblins_labels_name_each_chapter_by_number`) plus two extended existing tests
   that add no new collected IDs. My independent run reproduces 255 exactly, so nothing is wrong with the
   delivered suite; the "+3" in the prose just doesn't match the diff's own test count. Worth a one-line fix
   so the build notes' arithmetic matches what `repo.diff` shows, next time this note is read as a reference.
2. Review 3's optional suggestion 2 (fix `pg-measures.txt`'s title-excluded median) isn't checkable here since
   that script isn't in this bundle; confirm it was actually fixed before it's reused for the next book.

## What I checked, and how

Copied `reading/`, `tests/`, `books/`, `group.py`, `test_group.py`, `reach_check.py`, `backgrounds.py`,
`repair.py` and the `.bak-before-*` files into a scratch directory, replaced the `"<the reading-group
worktree>"` placeholder in `group.py`/`reach_check.py` with that scratch path, and confirmed the copies'
sha256 prefixes match the build notes exactly (group.py 1afe147c02f1cd3a, reach_check.py aed8146ecd33acd7,
test_group.py 10ee6c18e0acf91a, and both `.before-pg` files), so I was working from the same bytes the author
built. Ran everything with `/usr/bin/python3 -I`, wiring pytest's user-site-packages directory in explicitly
via `sys.path` in a small runner script (kept outside the copied tree, paths passed as arguments) rather than
relying on `-I`'s user-site inclusion or the working directory, per this session's untrusted-data handling.

**Rebuilding the units (check 1).** Called the real `reading.books.book_units("princess-and-the-goblin", ...)`
and `reading.texts.passages(..., 300)` against the real `pg708-images-3.epub` (sha256 confirmed
ad1f1187678d1fd875a746c2935241ccad8accbb72e7af29da3042b691ab57fe, matching the pinned entry and the fetch
record). Got exactly 32 units, 207 passages total, min 2 / max 14, chapter 21 the sole largest at 14 passages
(3,388 words), chapter 6 second at 13 (3,181 words), word range 339-3,388: all match draft 4's corrected
Measured section exactly (review 3's required change 1). Independently re-parsed the epub with
`reading.texts.read_epub`: 1,291 paragraphs, 51,205 total paragraph words, `dropped_words` 2,838, paragraphs
0-10 are the header/title/"by"/author/CONTENTS, all 32 "CHAPTER n" headings found exactly once each (first at
paragraph 11, last at 1278), each immediately followed by its short title paragraph (confirmed for all 32,
longest title 8 words), and the licence heading at paragraph 1285, immediately after chapter 32's last body
paragraph. Confirmed each unit opens on its title paragraph (printed all 32; e.g. "Why the Princess Has a
Story About Her", "The Last Chapter") and that no unit's text contains a bare "CHAPTER " line. Mutated the
pinned `Book` to `dropped_words=2839` and to sha256 all-zeros: both raise `TextError` with the exact refusal
message `book_units` is supposed to give; unmutated, it passes. Verified the downstream arithmetic by hand:
78,501 + 13×1,770 + 40,000 = 141,511 (margin 2,691 under 144,202); 32×10.0 + 0.59×207 = 442.1; 14×10.0 +
0.59×207 = 262.1; the two totals' difference is exactly 180.0 either way. Decision 8's revised text ("except
Heart of Darkness, cut into parts only because its chapters passed the measured ceiling") now correctly states
the one case where "by chapter" didn't hold, fixing review 3's required change 3.

**Suites (check 2).** `tests/` (the repo's `tests/reading`): 255 passed. `test_group.py`: 152 passed. Both
exactly match the spec's expected counts. Beyond the 14 mutants the build notes list, I ran 12 of my own,
each a single self-contained edit to a fresh copy of the tree, deleted after each run. All 12 were killed,
each by a real `AssertionError` or test-level `SystemExit` mismatch (never a collection or import error):
- `reading/books.py`, `Rule.epigraph_before=True` -> kills
  `test_the_princess_and_the_goblins_rule_is_the_one_measured_on_gutenbergs_epub3` (tests/).
- same file, `Rule.divider=r"PART [A-Z]+"` -> kills the same test.
- same file, bogus `Rule.start="CHAPTER 1"` -> kills the same test.
- same file, bogus `Rule.notes="A NOTE"` -> kills the same test and
  `test_the_earlier_books_have_no_kept_cuts_and_no_notes`.
- same file, non-empty `titles=("The Princess and the Goblin",)` -> kills
  `test_a_gutenberg_book_with_a_rule_is_never_offered_as_andys_file`.
- same file, `labels` collapsed to a constant `"chapter 1"` repeated 32 times (self-consistent length, so the
  tautological `got` comparison in test_group.py can't catch it) -> killed only by
  `test_the_princess_and_the_goblins_labels_name_each_chapter_by_number`'s hardcoded tuple. This confirms that
  test is load-bearing, not redundant with the other one.
- same file, headings shifted to `CHAPTER 2..33` (still 32 of them) -> kills the rule test directly (the
  entry-level assertion, not `book_units`, catches it; `units()` would also refuse if it ran).
- `group.py`, `READING["princess-and-the-goblin"]`'s second element changed from `READING["equiano"][1]` to
  `READING["mary-prince"][1]` -> kills `test_the_princess_and_the_goblins_words_and_their_second_sentence_in
  _the_source`'s AST check (test_group.py), which inspects the source expression, not just the runtime value.
- same file, dropped "one passage at a time" from the first sentence -> kills the same test's string equality.
- `group.py`, `CHOSEN["princess-and-the-goblin"]` changed from 5 to 4 (colliding with heart-of-darkness) ->
  kills 5 tests in test_group.py, including the units test, both out-of-range parametrized cases, the words
  test, and the file-isolation test — a real, broadly-felt failure, not a narrow one.
- `reach_check.py`, `FILES` key capitalized to `"Princess-and-the-Goblin"` -> kills
  `test_the_reach_check_names_the_princess_and_the_goblins_file` with a `KeyError`.
- same file, `FILES` value swapped to heart-of-darkness's epub name (a file that does exist) -> kills the same
  test's equality check, confirming it isn't fooled by an existing-but-wrong filename.

**Whole-CHOSEN chain (check 3).** Grepped test_group.py for `CHOSEN ==`: exactly one hit, in
`test_the_princess_and_the_goblins_words_and_their_second_sentence_in_the_source`, holding all five keys. The
three earlier tests (jerusalem's, mary-prince's, heart-of-darkness's) each now assert only their own key
(`group.CHOSEN["jerusalem"] == 2`, etc.) and each carries the comment "The whole of CHOSEN is held by the
newest book's test, now test_the_princess_and_the_goblins_words_and_their_second_sentence_in_the_source" —
true in every case.

**Dry run (check 4).** Read all 43 files in `dryrun-pg1-out/`. `dryrun_pg1.py` fakes only `subprocess.run`
(fixed replies "PASS" / "a reflection"), so the prompts themselves come from the real `group.read_book` /
`turn()` code path. All six system prompts are identical apart from personal bio and the other-five-readers
list, name only "George MacDonald's The Princess and the Goblin," and carry the exact phrase "this
conversation ends with each sitting." All six first prompts start with `FIRST + "You're starting chapter 1.
Before you read"`, matching `group.FIRST` in source. Passage 1-3 text in the turn files matches
`reading.texts.passages(unit.text, 300)` run directly on the real book's chapter-1 unit, verbatim. The
six-way meeting round (turns 024-029) always shows exactly the other five readers, never self, each
"a reflection," in a consistent simultaneous-round structure. Nothing in any prompt names or hints at
content past the passage reached. `READING["equiano"][1]` (the shared "Meet the book where it is... Never
mention anything beyond the passage you've reached" clause) appears verbatim in every system prompt,
matching the AST-checked source reference.

Deleted the scratch directory (`/var/folders/22/vq214l996slc0yh6d4764rxw0000gn/T/pg-review.LB9z0dmkJ7`) and
all per-mutant temp copies as the last step before replying.
