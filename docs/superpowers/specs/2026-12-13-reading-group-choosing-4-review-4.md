# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The "newest book's test holds the whole `CHOSEN` dict" chain is broken, and two comments are now false.**
   Jerusalem's test still says `assert group.CHOSEN["jerusalem"] == 2   # the whole of CHOSEN is held by the
   newest book's test` (test_group.py:1214, unchanged). Mary Prince's test was narrowed to
   `assert group.CHOSEN["mary-prince"] == 3   # the whole dict grows with each choosing (as for Jerusalem)`
   (test_group.py:1352), following the exact precedent set when Jerusalem's own test was narrowed. That
   precedent requires the new "newest" book's test to pick up holding the complete dict. It doesn't:
   `test_heart_of_darknesss_words_and_their_second_sentence_in_the_source` (test_group.py:1473) asserts only
   `group.CHOSEN["heart-of-darkness"] == 4`, never the whole dict. So right now no test anywhere asserts
   `group.CHOSEN == {"equiano": 1, "jerusalem": 2, "mary-prince": 3, "heart-of-darkness": 4}`, and both the
   Jerusalem and Mary Prince comments describe a test that no longer exists.
   I checked whether this is a real coverage gap, not just a stale comment, by mutating
   `CHOSEN["equiano"]` from 1 to 9 in a scratch copy and running the full private suite: it is caught, but
   only incidentally, by 20 of equiano's own generic fixture-based tests (e.g.
   `test_a_chosen_books_unit_comes_with_its_label_and_its_folder_and_nothing_is_written`), none of which
   exists to pin `CHOSEN`'s exact value. Jerusalem's, Mary Prince's, and Heart of Darkness's own values are
   each pinned directly by their own test. So today's suite still kills a corrupted value for every key, but
   only because of this redundancy, not because of a single assertion whose job is to pin the exact dict,
   which is what the stated precedent promises and what the two stale comments claim exists.
   Fix: add `assert group.CHOSEN == {"equiano": 1, "jerusalem": 2, "mary-prince": 3, "heart-of-darkness": 4}`
   to the Heart of Darkness test (restoring the chain), and update Jerusalem's and Mary Prince's comments to
   point at it by name, as Jerusalem's did at Mary Prince before this build.

## Optional suggestions

1. Decision 9 defers the SYSTEM template's "this conversation ends after each chapter" line, which sits two
   paragraphs above the book-specific "talking about it after each part" line for every part-based book.
   This spec is the fourth time it has shipped unfixed (Mary Prince's 9 sittings, now Heart of Darkness's 7,
   4 of which end mid-chapter — more than any book yet). I traced the actual risk mechanically: the generated
   closing prompt (group.py:347-349, `f"That's the end of {label}. First remember what you want to keep from "
   f"{'this chapter' if book is None else 'it'}."`) always uses the true label and never claims "chapter" for
   a chosen book, so the one instruction that actually triggers `remember` is accurate every time, regardless
   of the SYSTEM template's looser framing sentence. That bounds the downside to a possibly-less-proactive
   `remember` mid-part, not a lost save at the real boundary. Given that bound, and that the build review of
   drafts 1 and 2 already weighed and deferred this same tension for Mary Prince with no reported incident
   across 9 sittings, I agree it may wait for its own spec. But at 4 of 7 units now, I'd make that spec the
   next thing written, before a fifth book makes it worse again.
2. Consider a direct `CHOSEN["equiano"] == 1` test (there is none), both to close the redundancy-only gap in
   required change 1 and because every other key already has one.

## What I checked, and how

Copied `reading/`, `tests/` (as `tests_reading/`), `group.py`, `test_group.py`, `reach_check.py`,
`backgrounds.py`, `repair.py`, the `.bak-before-*` files and `books/` into a scratch directory outside the
review folder (deleted after this review), pointed `group.py`'s `sys.path.insert` at the scratch copy of
`reading/`, and ran `/usr/bin/python3 -m pytest` (the only local interpreter with pytest 8.4.2 installed). No
reader, model, or network call was made anywhere in this review.

**Check 1 (rebuild).** Ran `reading.texts.read_epub` and `reading.books.book_units("heart-of-darkness", ...)`
directly on `books/pg219-images-3.epub`: sha256 `a84116057e...8352d7e` (matches), 218 paragraphs, 38,312
words, `dropped_words` 2673 (matches the pinned value, not draft 3's withdrawn 408). Heading "I"/"II"/"III"
found once each at paragraphs 10, 85, 123; chapter word/paragraph counts 14258/74, 12053/37, 11593/87 (I used
paragraph ranges 11:85, 86:123, 124:211). Built the seven units and ran `texts.passages` at 300 words: words
4948/4259/5051/6325/5728/6319/5274 and passages 20/15/15/15/17/20/17, openings and unit-7's closing
"...into the heart of an immense darkness." — all exactly the spec's table. Each of the four kept cuts
matches `startswith` at exactly one paragraph index (40, 62, 103, 153). Confirmed the pin is load-bearing by
mutating a scratch copy's `dropped_words` to 408 and to 2672, and its sha256 to all-zeros: all three refuse
with the expected `TextError`, nothing is read.

**Check 2 (suites + mutants).** `tests_reading`: 252 passed. `test_group.py`: 141 passed. Reran
`test_group.py.before-hod` with its own backups: 135 passed, confirming the +6 the build notes claim for
this suite. Reverse-applying `repo.diff`'s `books.py` hunk and recollecting showed 3 failures against the
unreverted test file, consistent with a true before-count of 249 (252 − 2 dedicated tests − 1 fewer
parametrize case). Ran 7 mutants of my own, none on the build notes' list of 14, each isolated in its own
scratch copy and confirmed confined to Heart of Darkness:
  - Swapped the first two entries of `rule.kept`'s order → killed by
    `test_heart_of_darknesss_rule_is_the_one_measured_on_gutenbergs_epub3` (kept-order check).
  - Dropped heading "II" from `rule.headings` (not swapped, removed) → killed by the same rule test and by
    `test_a_book_with_labels_has_one_for_each_unit[heart-of-darkness]` (label/heading count).
  - Chapter II's label range off by one, producing an 8th bogus label → killed by
    `test_heart_of_darknesss_labels_name_the_chapter_and_the_part` and the same count test.
  - `dropped_words` off by one (2672) → killed by the rule test (see check 1).
  - `reach_check.py`'s `FILES["heart-of-darkness"]` pointed at a nonexistent `pg219-images-9.epub` → killed by
    `test_the_reach_check_names_heart_of_darknesss_file_and_every_file_it_names_is_here`.
  - `READING["heart-of-darkness"][1]` written as `READING["jerusalem"][1]` instead of `["equiano"][1]`
    (a wrong but existing source reference) → killed by the AST check in
    `test_heart_of_darknesss_words_and_their_second_sentence_in_the_source`.
  - Added a spurious `notes="FOOTNOTES:"` to the Rule → killed by the rule test's `rule.notes is None` check.
  - `CHOSEN["equiano"]` corrupted 1 → 9 → killed, but only by 20 incidental equiano tests (required change 1).
Each single-point mutant produced exactly one or two related failures, never a wider or unrelated spread.

**Check 3 (narrowed test).** Traced the `CHOSEN`-pinning convention from Jerusalem's test through Mary
Prince's to Heart of Darkness's (test_group.py:1214, 1352, 1473); found the chain's last link missing
(required change 1). The narrowing itself follows exact precedent and isn't weakened in isolation.

**Check 4 (dry run).** Read all six captured first-prompt files in `dryrun-hod1-out/`; the prompt text past
the per-reader identity block is byte-identical across all six. Grepped all six plus `letter-prompt.txt` for
"Kurtz", "ivory", "savage", "intended", "pilgrim", "brickmaker", "chief accountant", "Africa", "skull",
"mistress": no matches. Confirmed the SYSTEM template (group.py, `SYSTEM = """..."""`) and the per-book
sentence (`READING["heart-of-darkness"]`) match the dry run's captured text exactly by calling
`group.system_prompt` directly. Confirmed the closing-prompt code path (reasoned about above) rather than
trusting only the build notes' prose summary.
