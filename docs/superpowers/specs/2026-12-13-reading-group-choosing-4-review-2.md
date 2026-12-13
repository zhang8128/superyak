# Verdict: APPROVE

## Required changes

None found.

## Optional suggestions

1. The memory paragraph in SYSTEM still says "this conversation ends after each chapter," though Mary
   Prince (the fourth book, chosen at choosing 3) was read a part at a time, not a chapter at a time.
   Build notes flag this as left unchanged on purpose. I agree it can wait: the inaccuracy already held
   through all nine Mary Prince sittings with no functional effect (the session-boundary-then-recall
   mechanic is identical whether the unit is called a chapter or a part), and the choosing session never
   asks the reader to reason about chapters at all. A fix belongs to a spec that touches SYSTEM itself,
   since that template is shared by every future book's sittings too, not just choosing 4's words. Not a
   reason to hold this build.
2. `test_a_fourth_choosing_proposes_with_its_own_words` checks the four-books-in-order and
   no-Final-Empire-only-clause properties on only 3 of 6 readers (ada, basil, cora). I ran the dry run's
   six captured first turns independently (see below) and confirmed all six readers are clean, so this is
   not a defect, but a future choosing's test could cheaply loop over all of `group.READERS` the way the
   real path already does, closing the gap between what the automated suite proves and what the dry run
   happens to show.

## What I checked, and how

**Scope of the diff.** Diffed `group.py.before-choosing4` against `group.py`, and the `.diff` files against
the same: the only changes are the new `CHOOSING_4` constant (7 lines, with comment) and an additive
`if n == 4: return CHOOSING_4, "..."` branch in `choosing_words`. Nothing else in the 47 KB file moved.
Extracted the spec's quoted passage (design doc item 1) and the code's `CHOOSING_4[0]` via `ast.literal_eval`
and compared them as Python strings (not by eye): byte-for-byte identical, including the `ö` in
Lagerlöf. Read `identity()`, `choosing_dir()`, and `choose()` (group.py:675-725) directly: `choosing_words`
resolves before `fetch_catalogue`, `note`, or `seed` (line 679), so a choosing 5 today still refuses before
any side effect, unchanged from before this build. `identity()`'s `book in (SITTING, CHOOSING)` test is
untouched, so `CHOOSING_4` (not equal to either) still strips the six Final-Empire-only clauses for every
reader, as items 2 and 4 of the spec require.

**Choosings 1-3 byte for byte.** `group.py.before-choosing4` vs `group.py` shows no line inside `CHOOSING`,
`CHOOSING_2`, `CHOOSING_3`, or the `n == 1`/`2`/`3` branches changed. `test_the_earlier_choosings_words_
are_unchanged_by_the_fourth` (new) asserts this at runtime too.

**Running the suite.** Copied the folder to a scratch directory (`mktemp -d`), moved the three epubs into a
`books/` subfolder (where `test_group.py`'s `HERE / "books"` expects them), and pointed `group.py`'s
`sys.path.insert(0, "<the reading-group worktree>")` at that scratch root so `from reading import ...`
resolves. `pytest test_group.py -q` → **135 passed**, matching the expected count exactly.
`PYTHONPATH=<scratch> pytest tests/ -q` → 249 passed, matching the build notes' "tests/reading 249." Deleted
the scratch directory afterward.

**My own mutants of the new lines**, each applied to a fresh copy of the scratch `group.py`, full suite rerun,
then reverted:
- Removed the `if n == 4: ...` branch entirely → `choosing_words(4)` now raises "choosing 04 has no words
  written for it." **2 failed**: `test_the_fourth_choosings_words_name_the_four_books_in_order` and
  `test_a_fourth_choosing_proposes_with_its_own_words` (the second as an uncaught `SystemExit`, a real
  assertion-adjacent failure from the mutated logic, not a collection/import error).
- `return CHOOSING_3, "The group has finished..."` (choosing 4 returns choosing 3's passage) → **2 failed**,
  same two tests; the real-path test fails with `ValueError: substring not found` deep in its own assertions
  (ada now proposes Frankenstein against the *three*-book passage), again a genuine logic failure.
- `if n == 4` → `if n >= 4` → **4 failed**: all three parametrized refusal cases for n=5/6/10, plus
  `test_a_fifth_choosing_refuses_and_leaves_the_folder_as_it_found_it` (choosing 5 now wrongly returns
  choosing 4's words instead of refusing).
- `CHOOSING_4`'s second element `CHOOSING_3[1]` instead of `CHOOSING[1]` (reproducing the build notes'
  retyped-but-equal-value trap): confirmed by hand that `CHOOSING_3[1]` and `CHOOSING[1]` are the same string
  at runtime (the "held once" chain), so the words test's `rule == group.CHOOSING[1]` assertion still
  *passes*; only `test_the_later_choosings_second_sentence_is_the_firsts_in_the_source_not_a_copy` (the AST
  source read) catches it — **1 failed**, exactly as the build notes describe and exactly why that test has
  to read source, not runtime values.
- **New, not in the build notes' list**: swapped the Jerusalem and Mary Prince clauses within `CHOOSING_4`
  (order: Final Empire, Equiano, Mary Prince, Jerusalem), confirmed by an AST diff of all module-level
  assignments that only `CHOOSING_4`'s value changed. **2 failed**: the words test (full-string equality),
  and — independently — `test_a_fourth_choosing_proposes_with_its_own_words` failed on its *own* ordering
  assertion over the rendered system prompt (`system.index("novel Jerusalem") < system.index(...Mary
  Prince)`, 951 < 849, false), showing that assertion is a real, separate check on the real-path output, not
  redundant with the words test.
- **New**: `CHOOSING_4`'s rule element `CHOOSING[1]` → `CHOOSING[0]` (wrong tuple index, same constant).
  AST-diff-confirmed as the only change. **2 failed**: the words test (`rule == group.CHOOSING[1]` now
  compares the whole "Together you've read..." sentence against the "Whatever book..." sentence) and the
  AST source test (source text is literally `CHOOSING[0]`, not `CHOOSING[1]`).

All ten mutants named in the build notes, plus my two new ones, are killed by a named, non-import-error test
failure. I did not find a surviving mutant.

**Dry run.** Read all six `dryrun-c4-out/<reader>.txt` files in full: each system prompt names the four books
in the order Final Empire, Equiano, Jerusalem, Mary Prince; none contains any of the six Final-Empire-only
clauses (`grep` of each clause text against all six files found nothing); each proposal prompt is exactly
"The group has finished The History of Mary Prince." + " " + `PROPOSE_REST`, byte for byte. `md5` across the
eighteen `later-*.txt` files shows exactly 3 distinct texts (the check-opening, the meeting-end, and the
picks prompts), as the task description says, and none of the 18 contains "Final Empire," "finished The
Interesting," or "finished Selma" — no earlier choosing's first sentence leaked into a later turn. The memory
paragraph ("this conversation ends after each chapter") appears unchanged in all six, as item 4 describes.

**Hashes.** The build notes' quoted sha256 prefixes for `group.py` (before/after) do not match this folder's
`group.py`/`group.py.before-choosing4` (I computed `170915b0c3a66cc1`/`3afd9ca3b85feafc` here, not
`5f7be1a2212aaf66`/`d287749dfa3f5458`). This is expected, not a tamper signal: this copy has `<a local path>`
and `<the reading-group worktree>` placeholders standing in for the real private paths, so its bytes differ
from the real file the build notes hashed. `test_group.py`'s hashes, which have no such placeholders, match
the build notes exactly (`a1d963a50dc38c11`/`1bca6c61901cc60f`). I could not independently check the build
notes' "private suites 313 pass (310 before)" figure: this folder does not contain the full private test
suite, only `test_group.py` and `tests/` (reading), both of which matched their stated counts exactly.

Did not run any reader, call any model, or touch the network: the dry run script's own fakes (subprocess and
the catalogue fetch) were already in place in the captured run; I only read its output and reran unit tests
against mutated copies of `group.py` with the same fakes test_group.py already uses. Deleted the scratch
directory when done.
