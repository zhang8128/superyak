# Review 2 of the third choosing: the build (`39903c74`)

A fresh reviewer agent, started on the Mac on 2026-12-13 for this review alone, took no part in writing the build. It
worked from copies in a job folder (the spec, review 1, the program and tests before and after, the support files,
the dry run; local paths replaced by placeholders), ran the tests and its own mutants on a scratch copy it deleted,
and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE

## Required changes

None found.

## Optional suggestions

1. `dryrun/dryrun_c3.py`'s stubbed catalogue has exactly one entry (Frankenstein), so every reader's
   dry-run proposal lands on the same title regardless of what each reader actually said. That's fine
   for this spec's purpose (checking the first-turn prompts), but a future dry run that also wants to
   exercise the pick/second-look stages for a new choosing could add a second catalogue row so picks
   actually vary. Not needed for this change.
2. The build notes record that the ninth mutant ("an extra book named first") survived the first test
   version and was only killed after the test was strengthened to the full-string equality check. The
   committed test already has that fix (`test_the_third_choosings_words_name_the_three_books_in_order`
   ends with `assert passage == (...)`), so there is nothing to change — just noting the fix is visible
   in the file I reviewed, matching the build notes' own account.

## What I checked, and how

**1. Diff vs. spec.** `diff before/group.py group.py` shows exactly two additions: the `CHOOSING_3`
constant (lines 119-124) and an `if n == 3:` branch in `choosing_words` (lines 445-446). Nothing else in
group.py changed. `diff before/test_group.py test_group.py` shows exactly: the refusal param list
`[3,4,10,0,-1] -> [4,5,10,0,-1]`, the renamed/updated third->fourth "refuses and leaves folder as found"
test, and three new tests appended at the end. No other file in the bundle differs from `before/` (there
is no `before/` copy of the support files, but the diff of the two files the spec names is complete and
matches "Building draft 2" bullet by bullet).

`CHOOSING_3`'s second tuple element is written as `CHOOSING[1]` in the source (confirmed by eye and by
`ast.unparse`), not retyped. The o-umlaut is written as the `ö` escape, not a literal byte: I
grepped the new lines with `/usr/bin/grep -nP "[^\x00-\x7F]"` (plus `file`) and found no non-ASCII bytes
in the diff's lines (the file as a whole has unrelated pre-existing non-ASCII bytes at lines 291-292/318,
from mojibake text that predates this change).

`choosing_words(1)` and `(2)` are byte-for-byte unchanged: in a scratch copy I hashed
`repr(group.choosing_words(1))` and `(2)` before and after the change and got identical sha256 for both
(`7563b4eb...033f` for 1, `46292b93...712e` for 2). `test_group.py`'s own sha256 in the bundle
(`6ff240b8f5d24972...`) matches the spec's claimed hash exactly; `group.py`'s does not, but that's because
this copy has `<a local path>`/`<the reading-group worktree>` placeholders substituted for real local
paths (4 occurrences), which `test_group.py` has none of — expected, not a defect.

**2. Tests before/after.** Set up two scratch copies (`run_before` from `before/`, `run_after` from the
current files), each with its own `reading/` package, `tests/`, backup files, and `books/<epub>` (the two
epub fixtures, which several pre-existing tests read by path and which were missing until I added a
`books/` subfolder — not part of this diff, just a setup requirement). Patched only the placeholder
`sys.path.insert(0, "<the reading-group worktree>")` to point at each scratch folder, per the task's
instructions, before any test run — no other line was touched.

`run_before`: `pytest -q test_group.py` -> 124 passed.
`run_after`: `pytest -q test_group.py` -> 127 passed.

The +3 matches the three new tests. Each is independently capable of failing (shown under mutants below):
`test_the_later_choosings_second_sentence_is_the_firsts_in_the_source_not_a_copy` catches an aliasing
mutant; `test_the_third_choosings_words_name_the_three_books_in_order` catches a content mutant; both it
and `test_a_third_choosing_proposes_with_its_own_words` catch a wording mutant on the proposal sentence.

**3. My own mutants (beyond the build's 9), each applied in `run_after/group.py`, restored by copying
back a saved original, and diffed to confirm clean restoration:**

- Mutant 1: in `CHOOSING_3`, changed the second element from `CHOOSING[1]` to `CHOOSING_2[1]` (same
  runtime value — `CHOOSING_2[1]` *is* `CHOOSING[1]` — but a different source reference, not a retyped
  literal). Result: killed by `test_the_later_choosings_second_sentence_is_the_firsts_in_the_source_not_a_copy`
  (`AssertionError: {'CHOOSING_3': 'CHOOSING_2[1]'} != {'CHOOSING_3': 'CHOOSING[1]'}`). All else passed,
  confirming the runtime value is genuinely unaffected and only the source-read test catches this
  variant of "not a copy, but also not quite the right reference."
- Mutant 2: boundary mutant, `if n == 3:` -> `if n >= 3:`. Result: killed — 4 failures
  (`test_a_later_choosing_has_no_words_and_refuses[4]`, `[5]`, `[10]`, and
  `test_a_fourth_choosing_refuses_and_leaves_the_folder_as_it_found_it`), confirming the fail-closed
  boundary at choosing 4 is actually exercised, not just assumed.
- Mutant 3: dropped the `ö` escape inside the `CHOOSING_3` passage only (left the proposal
  sentence's escape intact), writing "Lagerlof's novel" instead of "Lagerlöf's novel". Result:
  killed — `test_the_third_choosings_words_name_the_three_books_in_order` raised
  `ValueError: substring not found` on the ordering assertion.
- Mutant 4 (bonus, 4th): dropped the trailing period from the third choosing's proposal first
  sentence ("...Jerusalem" instead of "...Jerusalem."). Result: killed by two tests —
  `test_the_third_choosings_words_name_the_three_books_in_order` and
  `test_a_third_choosing_proposes_with_its_own_words`.

No survivors among my four mutants. Each restoration was verified: `diff` between the saved copy and
the restored file showed no difference, and a final diff against the original bundle's `group.py` showed
only the one expected `sys.path` line I'd patched for test setup.

**4. Dry run.** Read all six `dryrun/*.txt` files. Each system prompt names the three books in the order
read (Final Empire, then Equiano, then Jerusalem, with the full "Selma Lagerlöf's novel Jerusalem, in
Velma Swanston Howard's translation" clause), lists the other five readers correctly by name, and ends
with the same generic "ahead" sentence used at every choosing (`CHOOSING[1]`, about meeting the next book
fresh) — nothing book-3-specific leaked in there. Grepped all six files for every one of the six
Final-Empire-only clauses (`"never read fantasy"`, `"never read this book"`, `"haven't read this one"`,
`"Priya loves fantasy"`); none found, confirming `identity()`'s existing stripping behavior (unchanged by
this diff) correctly applies to the new `CHOOSING_3` tuple with no further code change needed, matching
the spec's "nothing else changes" claim. All six proposal prompts open with the new first sentence, a
space, and `PROPOSE_REST` verbatim, and still correctly say "today that is only The Final Empire" (still
true: no second book has been given as a file). I did not find anything the dry run would miss for this
specific change: it exercises all six readers' first turns, which is the only thing this diff touches:
it stubs later (resumed) turns and the catalogue, which is appropriate since those are unchanged by this
diff and are already covered by the real-path unit test; it does not need to vary the stub reply to prove
the new passage and proposal sentence are being sent, which is what it is here to show.
