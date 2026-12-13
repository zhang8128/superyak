# Review 1 of the third choosing's spec (draft 1, `20ef2371`)

A fresh reviewer agent, started on the Mac on 2026-12-13 for this review alone, took no part in writing it. It
worked from copies in a job folder (the spec, the second choosing's spec and reviews 1 and 2, the program and its
tests with their support files, the reading package and its tests; local paths replaced by placeholders), ran one
throwaway check it deleted, and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The planned test for "held once" will not catch a retyped-but-equal copy; it must read the source, not
   compare objects at runtime.** Draft 1 says CHOOSING_3's second sentence "is the first choosing's, `CHOOSING[1]`,
   held once as before," and its build plan's new-test bullet asks for "the second sentence the same object as
   `CHOOSING[1]`." This codebase already hit exactly this trap once: review 4 of the choosing-2 spec found a
   surviving mutant where `READING["jerusalem"][1]` was retyped as an identical literal instead of reusing
   `READING["equiano"][1]`, because "equal string constants in one module are one object, so `is` holds" — the
   fix was `test_jerusalems_ahead_sentence_is_equianos_in_the_source_not_a_copy` (`test_group.py:1248-1253`), which
   parses `group.py`'s AST and checks `ast.unparse(value.elts[1]) == "READING['equiano'][1]"` rather than comparing
   objects. I confirmed this empirically: two separately-written, byte-identical multi-part string literals in one
   module compile to the same object (`is` and `==` both `True`), with no network or model call, in a throwaway
   `/tmp` script run with `python3 -I` (deleted after). A runtime `is`-or-`==` test of `CHOOSING_3[1]` against
   `CHOOSING[1]` would pass identically whether the build writes `CHOOSING[1]` or quietly retypes its text, so the
   mutant this project's own history says to expect ("the second passage without its second sentence" was already
   one of choosing-2's 7 build mutants, and a retyped-but-equal copy is its sibling) would survive silently. The
   build plan should add a source-read test for `CHOOSING_3` in the same shape as line 1248-1253's, before the
   mutant round, not discover the gap at that round the way draft 3/4's build did.

## Optional suggestions

1. The proposal's first sentence, "The group has finished Selma Lagerlöf's Jerusalem," names the author; choosing
   1's and 2's first sentences ("...finished The Final Empire." / "...finished [Equiano's long title].") never do.
   This is probably right — "Jerusalem" alone is a title generic enough to need the disambiguation the big passage
   also gives it ("Selma Lagerlöf's novel Jerusalem") — but the spec's Decisions section doesn't say so, and a
   reader checking it against the two precedents would ask. Say in one line why this sentence breaks the pattern.
2. The real-path test for choosing 3 is specified to check the three book names, the absence of all six
   Final-Empire-only clauses, and the new proposal sentence. Choosing 2's analogous test
   (`test_a_second_choosing_proposes_with_its_own_words`, `test_group.py:1144-1162`) also checks the catalogue is
   fetched exactly once to `choosing/03/pg_catalog.csv`, `book.txt` settles under the right folder, and the prior
   choosing's prompt (`group.PROPOSE`/`SECOND_FIRST`) was never sent. Naming these in the build plan, not leaving
   them to be inferred as "a parallel test," would match the precedent's own required-change 2 (name the wiring and
   the real-path assertions, not just the unit-level ones).

## What I checked, and how

Read draft 1 of the choosing-3 spec in full, then the choosing-2 spec (drafts 1-4) and both its reviews in full,
for precedent on required depth and on what already went wrong once (review 1's three required changes; review 2's
and review 4's mutants and suggestions).

Read `group.py`'s `CHOOSING`, `CHOOSING_2`, `PROPOSE`/`PROPOSE_REST`, `READING`, `FINAL_EMPIRE_ONLY`, `identity()`,
`system_prompt()`, `choosing_words()`, `propose()`, `choose()`, `choosing_dir()`, `settled_book()`, `second_look()`
and `fetch_book()` in full, to confirm: `choose()` already resolves `choosing_words(int(where.name))` before the
catalogue fetch, `note()`, or seeding (so the fail-closed-before-any-side-effect guarantee review 1 required for
choosing 2 carries over to 3 unchanged); `identity()`'s `book in (SITTING, CHOOSING)` check already strips the
Final-Empire words for any other book tuple, including a new `CHOOSING_3`; `propose()`/`choose()` are already
generic over the `words` tuple, so item 4's "nothing else changes" claim holds; `second_look()`/`fetch_book()`/
`settled_book()` key everything by `n`, generically.

Grepped `test_group.py` and `group.py` for `"03"`, `choosing/03`, `CHOOSING`, `PROPOSE`, and `choosing_words` to
find every test and line keyed to a specific choosing number. Found and read in full:
`test_a_later_choosing_has_no_words_and_refuses` (parametrized `[3, 4, 10, 0, -1]`),
`test_a_third_choosing_refuses_and_leaves_the_folder_as_it_found_it`,
`test_a_second_choosing_proposes_with_its_own_words`,
`test_the_first_choosings_words_are_todays_byte_for_byte`,
`test_the_second_choosings_words_name_both_books_in_order`, the `Readers`/`Second` fakes, and the `room`/`chosen`
fixtures — confirmed the draft's claim that the refusal set becomes `{4, 5, 10, 0, -1}` (the far value 10 and the
sentinels 0/-1 don't move; only the two values adjacent to the newly-written choosing do) and that the
folder-untouched test becomes the fourth choosing's with `choosing/01` to `03` settled, matching what the draft
says. Found no other choosing-number-specific test or line the draft misses. Confirmed `reading/choosing.py`,
`backgrounds.py` and `repair.py` hold nothing keyed to a choosing number.

Checked the order and content of the new passage against `CHOSEN = {"equiano": 1, "jerusalem": 2}` and the choosing-
2 design's own "Where it comes from" section: Final Empire (given, read first) then Equiano (choosing 1) then
Jerusalem (choosing 2) is the true order, and the draft names them in that order.

Weighed decision 1 (not naming Jerusalem's sequel) against the established pattern: the choosing passage never
states that any book is part of a series (The Final Empire's own trilogy is never named as one either), so leaving
the sequel out is the *consistent*, not a selectively withholding, choice, and it keeps a reader's own recall of the
sequel on the same footing as any other proposal the check would look up. I agree with the decision as written.

Found no risk to choosings 1 or 2 staying byte for byte: nothing in the draft touches the `CHOOSING`, `CHOOSING_2`,
or `PROPOSE` constants or the `n == 1`/`n == 2` branches of `choosing_words`; the only change is an additive
`n == 3` branch and a new constant.

Did not run any reader, call any model, or touch the network. Made one throwaway `/tmp` script (string-interning
check only, no files from this bundle) with `python3 -I`, and deleted it immediately after. No scratch copy of this
review bundle's own files was needed or made, since the draft proposes an unbuilt change and no test run against it
was possible or required.
