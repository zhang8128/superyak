# Verdict: APPROVE

## Required changes

None found.

## Optional suggestions

1. Decision 3's catalogue count (4 rows titled "Heart of Darkness," two Text and two
   recording rows) is not independently checkable from this bundle: the real, pinned
   `pg_catalog.csv` is not included, only the fake 2-row catalogue the tests use. The
   decision itself marks this as narration, never looked up by code, so it is not
   load-bearing; still, review 1 flagged the same gap for decision 3's choosing-4
   analogue, and a reviewer with the real catalogue on hand should spot-check it once.
2. Review 1's optional suggestion 1 (give the possessive-naming rule its own clause,
   as decision 5 of choosing-4 did after a review asked) was not taken up in draft 2's
   decision 1 or in the build. It is optional there and remains optional here; nothing
   in the build depends on it.

## What I checked, and how

Read the spec in full (draft 2 and its Build notes) and review 1 beside it.

Diffed `group.py.before-c5` against `group.py`, and `test_group.py.before-c5` against
`test_group.py`, directly with `diff -u` (not trusting the supplied `.diff` files blindly;
they matched exactly). `group.py`'s only changes: `CHOOSING_5` added after `CHOOSING_4`
(same shape, second element `CHOOSING[1]`), and one `if n == 5: return CHOOSING_5, "The
group has finished Heart of Darkness."` branch in `choosing_words`, inserted before the
final `raise SystemExit`. Choosings 1-4's constants and `choosing_words` branches are
untouched, byte for byte (check 1). In `choose()` (group.py:692-696), `choosing_words`
is resolved before `fetch_catalogue`, any `note`, or `seed`, so a sixth choosing (no
words) raises before any side effect — unchanged logic, still holds.

Confirmed review 1's required change is built: `test_group.py`'s memory-line test
(line 70) now lists `group.CHOOSING_5` in `others` and asserts `5 + len(group.CHOSEN)`
(was 4); the AST source test (line 1307) now requires `CHOOSING_5: "CHOOSING[1]"` too.

Checked the all-six real-path test (`test_a_fifth_choosing_proposes_with_its_own_words_
to_all_six`, line 1574): it calls `group.choose(list(group.READERS))` (all six) and
loops `for r in readers`, asserting each reader's own system prompt and proposal prompt
individually — not just running six and checking a subset. `SIX_PROPOSALS` extends the
pre-existing 3-reader `PROPOSALS` with proposals for dev/elin/felix. Grepped `group.py`
for any reader-count-specific code (`len(readers)`, slicing) and found none: every loop,
`ThreadPoolExecutor`, and `FINAL_EMPIRE_ONLY` dict is already generic over the reader
list, so this is a real, not cosmetic, extension of coverage.

Copied the folder to a scratch directory (`mktemp -d`), patched only the placeholder
`sys.path.insert` line in `group.py` to point at the scratch copy, and confirmed the
unpatched original's sha256 prefixes match every hash the task names (group.py
223bcf58a3670f66, .before-c5 d780fd238f1c6d40, test_group.py dece9c6e73b3a512,
.before-c5 35f83a5013efe1c3).

Ran `pytest test_group.py -q` in the scratch copy with Python's `-I` (isolated mode):
146 passed, matching the expectation. Ran it again against a separate scratch built
from `*.before-c5`: 143 passed, and confirmed `tests/` (252 passed, run once with
`PYTHONPATH` since `-I` excludes it from `reading`'s import path; no files in that
suite were touched by this diff).

Ran four mutants of my own beyond the eight in the build notes, each reverted after
observing the failure:
1. `CHOOSING_5`'s second element written `CHOOSING[-1]` (same runtime value as
   `CHOOSING[1]`, a 2-tuple's last element, but different source text). Killed only
   by `test_the_later_choosings_second_sentence_is_the_firsts_in_the_source_not_a_copy`
   (the AST check) — confirms that test catches value-equivalent-but-differently-
   written mutants generally, not just the one `CHOOSING_4[1]` case the build notes
   named.
2. The new branch's guard `if n == 5` changed to `if n == 6`. Killed by four tests:
   `test_a_later_choosing_has_no_words_and_refuses[6]`,
   `test_a_sixth_choosing_refuses_and_leaves_the_folder_as_it_found_it`,
   `test_the_fifth_choosings_words_name_the_five_books_in_order`, and
   `test_a_fifth_choosing_proposes_with_its_own_words_to_all_six`.
3. The branch's return tuple order reversed: `return "The group has finished Heart of
   Darkness.", CHOOSING_5` instead of `CHOOSING_5, "..."`. Raises `TypeError` inside
   `propose()` (string + tuple), not a collection error; killed
   `test_the_fifth_choosings_words_name_the_five_books_in_order` and
   `test_a_fifth_choosing_proposes_with_its_own_words_to_all_six`.
4. Dropped the "a" in "a chapter or a part" within `CHOOSING_5`'s passage. Killed only
   `test_the_fifth_choosings_words_name_the_five_books_in_order` (the exact-string
   check); the real-path test does not notice, since it only checks book-name ordering
   and re-derives its expectation from the same (mutated) `choosing_words(5)` — this
   confirms the exact-string words test is load-bearing and not redundant with the
   real-path test.
5. As a check on review 1's fix itself (not one of the eight, and not only a text
   mutant): changed `system_prompt`'s `ends` line to also treat `CHOOSING_5` as ending
   "after each chapter" (`book is SITTING or book is CHOOSING_5`). Killed both
   `test_only_the_final_empires_sittings_say_the_conversation_ends_after_each_chapter`
   (the fixed memory-line test) and the real-path test independently — confirms review
   1's required change is a working regression guard, not just present in the diff.

Read the dry run's captured prompts (`dryrun-c5-out/`): all six first-turn files name
the five books in the stated order (Mistborn: The Final Empire, Olaudah Equiano, novel
Jerusalem, The History of Mary Prince, Heart of Darkness), hold none of the six
`FINAL_EMPIRE_ONLY` clauses (verified Ada's by hand against `backgrounds.py`), and say
"this conversation ends with each sitting." All six proposal prompts are exactly
`FIFTH_FIRST + " " + PROPOSE_REST`, with no earlier choosing's first sentence present.
18 later-turn files (6 opening, 6 meeting's-over, 6 pick) match the build notes' "6
first turns and 18 later ones (3 distinct texts)." Nothing in any prompt steers toward
a particular book, a pick, or a reaction; language is neutral narration throughout,
matching the spec's words verbatim.

Did not run any reader, call any model, or touch the network. Deleted both scratch
directories (the main copy and the before-c5 comparison copy) as the last step before
replying.
