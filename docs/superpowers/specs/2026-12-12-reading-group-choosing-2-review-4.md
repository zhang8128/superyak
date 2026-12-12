# Review 4 of the second choosing: Jerusalem's build (`4205c781`)

A fresh reviewer agent, started on the Mac on 2026-12-12 for this review alone, took no part in writing the build. It
worked from copies in a job folder (the spec, review 3, the four changed files before and after, the support files,
both epubs and the dry run; local paths replaced by placeholders), ran the tests, its own mutants and the dry run on a
scratch copy it deleted, and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE

## Required changes

None found.

## Optional suggestions

1. The review folder's `tests/epub_fixtures.py` (imported by `tests/test_books.py`, both before and after) was
   not included among the files handed to this review. It is unrelated to this diff (none of the pre-existing
   tests that use it were touched, and neither of the two new Jerusalem tests in test_books.py import it), so it
   did not block judging this change, but a future review package should include every file a given test module
   imports, or note that one is deliberately left out.
2. The spec's "private files after the build" line (design doc, line 255) gives group.py's post-build sha256 as
   `6725bad35680a486...`; the group.py handed to this review hashes to `2752a0dc584d01889e...`. This is explained
   by the stated redaction of local paths (group.py's `sys.path.insert` and `EPUB`/`ENGRAM_PY`/`ENGRAM_SERVER`
   placeholders change its bytes); test_group.py has no such placeholders and its hash matches exactly
   (`c06021e92fafb655...`). Not a defect, but worth a one-line note in the build record so a future reviewer does
   not have to re-derive this.

## What I checked, and how

**1. Diff against spec.** Diffed `before/` against the top-level files. `reading/books.py` gains exactly one
`Book` entry: sha256 `6cd55710d2...7583cc1` (matches `shasum -a 256` of the real epub), the 20 headings in the
exact order and spelling draft 3 gives (including the embedded quotes/apostrophes), divider `r"BOOK (TWO|THREE)"`,
end `"THE FULL PROJECT GUTENBERG™ LICENSE"`, no `start`, `epigraph_before` left at its `False` default,
`dropped_words=2663`, and the 20 labels exactly as drafted (Book One by chapter number, Books Two/Three by
title). `group.py` gains exactly `CHOSEN["jerusalem"] = 2` and `READING["jerusalem"] = (book_sentence,
READING["equiano"][1])` — the second element is the same object, not retyped, as required. `tests/test_books.py`
gains the two new tests draft 3/4 call for, plus one line extending the existing "never Andy's file" test; the
existing `test_a_book_with_labels_has_one_for_each_unit` parametrization picks up `jerusalem` automatically.
`test_group.py` gains the 5 new test functions (6 cases with the `[0, 21]` parametrize) that drafts 3/4 and
review 3 call for, including the third-book isolation test review 3's required change demanded (it marks files
under both top-level `units/01`/`notes/01` and `books/equiano/units/01`/`notes/01`, broader than the minimum
asked). Nothing changed that the spec doesn't name.

**2. Ran the tests.** Scratch-copied `before/` and the current top-level files into two directories, repaired
group.py's worktree-path insert and pointed test_group.py's `HERE` at each copy by construction (`Path(__file__)`
already does this), copied in the epubs and `.bak`/support files, and ran with
`python3.14 -m pytest test_group.py tests/test_books.py`. `test_group.py` alone: 118 pass before, 124 after (+6,
matching the 6 new/parametrized cases). `tests/test_books.py` needed a stub `epub_fixtures.py` (see suggestion 1,
not used by either new test) to collect at all: 12 pass before, 15 after (+2 new tests, +1 new
`test_a_book_with_labels_has_one_for_each_unit[jerusalem]` case from the existing parametrization over
`sorted(books.BOOKS)`). Combined: 130 before, 139 after, all green, no failures either side.

**3. Three of my own mutants on the new code (beyond the build's 11), each applied to `reading/books.py`, run,
then restored by `cp` from the untouched original and `diff -q`-verified clean:**
   - Flipped Jerusalem's `epigraph_before` from the implicit `False` to `True`: killed —
     `test_jerusalems_rule_is_the_one_measured_on_gutenbergs_epub3` fails
     (`assert ... not entry.rule.epigraph_before`).
   - Dropped the last label ("The Departure of the Pilgrims") from the labels tuple (19 vs 20 headings): killed
     4-fold — the exact-labels test, `test_a_book_with_labels_has_one_for_each_unit[jerusalem]`, and two
     test_group.py tests that call `chosen_unit`/`read_book` (`SystemExit: jerusalem has 20 units and 19 labels`).
   - Swapped the order of "THE WILD HUNT" and "HELLGUM" in the headings tuple: killed 5-fold, both by direct
     tuple inequality in test_books.py and, independently, by `book_units` failing against the *real* epub inside
     test_group.py (`TextError: the heading 'THE WILD HUNT' was not found after 'HELLGUM'`) — this one
     specifically exercises the real file's paragraph order, not just a synthetic fixture.
   All three restorations verified byte-identical to the pristine file before moving to the next mutant; final
   sanity run back at 139 passed.

**4. Applied the rule to the real epub directly** (`reading.books.book_units("jerusalem", "pg15837-images-3.epub")`
in a fresh interpreter, no test harness): 20 units, 77,756 words total — exact. Unit 1's title is "I" and its text
starts "A young farmer was plowing his field one summer morning." (chapter I's real opening). Unit 20 ends "...we
want to go home." (the book's real last line). Scanned every unit's paragraphs for "BOOK TWO", "BOOK THREE", "THE
INGMARSSONS", "INTRODUCTION", "LICENSE" and "Project Gutenberg"/"trademark": none found in any unit — no front
matter, no Introduction, no licence text leaked into a unit. Also independently recomputed passages at 300 words:
304 passages, longest 342 words, none over 1,000; smallest unit "THE BIG LOG" (674 words), largest "THE NEW WAY"
(7,940 words) — all exact matches to the spec and to review 3's independent numbers.

**5. Dry run.** Ran `dryrun/dryrun_j1.py` myself end to end (fresh scratch folder, real `read_book`/`turn`, only
`subprocess.run` replaced, `seed` a no-op, the script itself refuses any non-`claude` command) against the real
epub and a fresh `choosing/02/book.txt`. Output matched the build notes exactly: "turns: 114 | first turns: 6
[...] | letters: 6", "files under books/jerusalem: 116 | elsewhere: []". The six generated `<reader>.txt` and
`letter-prompt.txt` files I produced are byte-for-byte identical (`diff -q`) to the ones shipped in `dryrun/`.
Read all six system/first-prompt pairs: each names "novel Jerusalem" and "Lagerlöf", correctly cites Velma
Swanston Howard as translator, carries the shared "Meet the book where it is" sentence (same object as Equiano's,
confirmed by the AST-source test too), opens with the first-sitting note, states "You're starting Book One: The
Ingmarssons, chapter I." and shows "Passage 1 of 16" with the book's real opening text — true and fair, no
spoilers, nothing the Introduction would have given away. The letter prompt reads naturally. The two labels with
embedded quotes render legibly when I generate them live: `You're starting Book Two: "And They Saw Heaven Open".`
and `That's the end of Book Three: Loss of "L'Univers".` — matching review 3's suggestion-1 read-aloud exactly.
One real gap in the dry run's coverage: because only sitting 1 runs, the quoted-label rendering above was printed
by the script's own f-string, not produced by an actual `read_chapter`/`turn` call on units 6 or 12 (where those
labels are real); the code path is identical either way, but no live sitting has exercised those two units yet,
so the first real run past Book One is worth a human glance at the label line specifically.
