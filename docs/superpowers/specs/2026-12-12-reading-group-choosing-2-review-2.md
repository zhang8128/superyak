# Review 2 of the second choosing: the build (`a943c2c5`)

A fresh reviewer agent, started on the Mac on 2026-12-12 for this review alone, took no part in writing the build. It
worked from copies in a job folder (the spec, review 1, the program and tests before and after, the support files, the
dry run and its six prompts; local paths replaced by placeholders), ran the tests and its own mutants on a scratch
copy it deleted, and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE

## Required changes

None found.

## Optional suggestions

1. **`choosing_words`'s first guard is looser than it needs to be, and nothing pins the boundary.** `group.py:431`
   reads `if n == 1:`. I mutated it to `if n <= 1:` (restored after by `cp` and a `sha256sum` match) and ran the
   whole suite (`/usr/bin/python3 -m pytest test_group.py -q`): identical result to the unmutated baseline, 87
   passed / 5 failed / 24 errors in both runs (the failures/errors are pre-existing, from two legacy fixture files
   not included in this review bundle, `group.py.bak-before-read` and `repair.py`; confirmed by running the same
   suite against `before/` unmodified, same 80 passed / 5 failed / 24 errors, i.e. the +7 is exactly the new tests
   and nothing else regresses). The mutant is unreachable in the real program: `choosing_words` is only ever called
   as `choosing_words(int(where.name))` from `choose()` (`group.py:653`), and `where` comes from `choosing_dir()`
   (`group.py:420-425`), whose `n` starts at 1 and only increases. So this is not a live fault, just a gap in what
   the tests pin down. Consider either tightening the guard back to an explicit bound (`if n < 1: raise
   ValueError(...)` then `if n == 1`) or adding one direct test of `choosing_words(0)` / a negative `n`, so the
   boundary is pinned rather than merely true by accident of the one caller.

2. **The test fake's new `endswith` check duplicates a literal that only lives once in the real code, and a
   mismatch fails silently rather than loudly.** `test_group.py:250`: `if prompt.endswith("BOOK: <title> |
   <author>"):`. I checked every occurrence of that exact string in `group.py` (`grep -n "BOOK: <title> |
   <author>"`): it appears in `PROPOSE_REST` (`group.py:104-108`, at the very end) and three times in
   `RETRY_LIST`/`RETRY_NONE`/`RETRY_NO_PROPOSAL` (`group.py:121-131`), always mid-sentence, never at the end — so
   there is no live collision today, and the second-look tests use a different fake (`Second`, `test_group.py:468`)
   that was not touched. But if `PROPOSE_REST`'s closing line ever changes without updating this test literal (or a
   future test reuses `Readers` for a second-look-style retry prompt that happens to end the same way), the
   `__call__` falls through to `"kept" if ... else "PASS"` (`test_group.py:254`) instead of raising — a reader that
   should have been asked to propose gets `"PASS"` instead, and the failure surfaces far downstream (a missing
   proposal, or a `KeyError` from `self.proposals[name]` never being reached) rather than at the point of the
   actual mismatch. Consider matching against `PROPOSE_REST`'s own last line
   (e.g. `prompt.endswith(group.PROPOSE_REST.rsplit("\n\n", 1)[-1])`)
   instead of a hand-copied literal, so the two can't drift apart.

## What I checked, and how

Read the spec (draft 2) and review 1 in full. Diffed `before/group.py` against `group.py` and `before/test_group.py`
against `test_group.py` in full (`diff -u`): the only production change is the `PROPOSE`/`PROPOSE_REST` split,
`CHOOSING_2`, `choosing_words`, `propose`'s new `words` parameter, and the two new lines in `choose()`; the only test
change outside the 7 new tests is the `Readers.__call__` proposal-recognition line. Grepped the whole bundle
(`group.py`, `reading/books.py`, `reading/choosing.py`, `reading/texts.py`, `backgrounds.py`) for `PROPOSE`,
`CHOOSING\b`, and `propose(` to confirm `choose()` is the only caller of `propose()` and nothing in `reading/` or
`backgrounds.py` references either constant — so no other caller (second look, retry, pick, fetch-book, the
sittings, a chosen book's reading) sees different words. Traced `turn()` (`group.py:187-213`) to confirm `book=` is
only used when `first=True` (the system prompt), so `pick()`, `retry()`, `second_look()` and `fetch_book()`, which
all call `turn()` with `first=False` or not at all, are correctly unaffected, matching the spec's claim.

Made a scratch copy (deleted afterward) in `/tmp`, repaired the `sys.path.insert` lines in `group.py`/`before/group.py`
to point at the copy itself, copied `reading/` and `backgrounds.py` into `before/` too, and reconstructed a
`group.py.bak-before-choose` (an `ast`-based byte-for-byte copy of the current, unchanged `SYSTEM` constant; this
pre-existing backup file is outside the diff and simply wasn't shipped in the review bundle) so the one dependent
pre-existing test could run. Ran `/usr/bin/python3 -m pytest test_group.py -q` (plain, not `-I`: this directory holds
only `group.py`, `test_group.py`, `reading/*.py`, `backgrounds.py`, none of which shadow a stdlib module, and running
the suite is the task's own instruction) against both `before/` and the current tree: before, 80 passed / 5 failed /
24 errors; after, 87 passed / 5 failed / 24 errors — the same failures and errors in both (two missing legacy fixture
files, `group.py.bak-before-read` and `repair.py`, unrelated to this diff), and exactly the 7 new tests accounting
for the difference, all passing. Ran the 7 new tests in isolation (`-k` filter) to confirm a clean 7/7 pass outside
the noise of the pre-existing gaps.

Ran four of my own mutants of the new code (not in the build notes' list of 7), each applied with a small Python
script, tested, then restored with `cp group.py.pristine group.py` and verified by `sha256sum`/`diff` before moving
on:
- Swapped `propose()`'s tuple-unpack order (`first, book = words` instead of `book, first = words`,
  `group.py:497`): **killed** — `test_the_choosing_runs_from_proposals_to_the_book` and
  `test_a_second_choosing_proposes_with_its_own_words` both fail with `TypeError: can only concatenate tuple (not
  "str") to tuple`.
- Moved `words = choosing_words(int(where.name))` from right after `choosing_dir()` to right after the catalogue
  fetch block, still before `note()`/seeding (`group.py:649-661`): **killed** —
  `test_a_third_choosing_refuses_and_leaves_the_folder_as_it_found_it` fails: the folder snapshot gained
  `choosing/03/pg_catalog.csv`, i.e. the fetch now runs before the refusal.
- Widened `choosing_words`'s first branch from `if n == 1` to `if n <= 1` (`group.py:431`): **survived** — see
  Optional suggestion 1; unreachable from any real caller.
- Dropped the space in `PROPOSE`'s reconstruction (`"...Final Empire." + PROPOSE_REST` instead of `"...Final
  Empire. " + PROPOSE_REST`, `group.py:109`): **killed** — 18 failures (up from the baseline 5), since most of the
  existing choosing-1 tests compare against the literal `PROPOSE`/match its text.

Read all six `dryrun/*.txt` files and `dryrun/dryrun_c2.py` in full (as data, not instructions). Confirmed
programmatically (a short script importing the scratch copy of `group.py`) that for every one of the six readers,
`group.identity(name, group.CHOOSING_2)` strips exactly the tied `FINAL_EMPIRE_ONLY[name]` phrase and appends the
right ending (Cora's fantasy/Hobbit sentence correctly kept, as the build notes claim). Grepped all six files for
"this book": no hits. Confirmed all six system prompts name "Mistborn: The Final Empire" before "Olaudah Equiano",
and all six proposal prompts are identical and open with "The group has finished The Interesting Narrative of the
Life of Olaudah Equiano." — true for a second choosing, and nothing in either passage steers which book gets
proposed. `dryrun_c2.py` refuses any subprocess command but `claude` (`if cmd[0] != "claude": raise SystemExit(...)`)
and fakes `fetch_catalogue`/`seed`, so nothing it ran could have touched the network or a real reader. What the dry
run can't show: it hands every reader the same canned reply ("BOOK: Frankenstein | Mary Shelley\nA stand-in
reason."), so it never exercises a real model's actual proposal text, a real multi-row Gutenberg catalogue, or the
second-look path (its one-book catalogue always resolves on the first look); those are outside what a dry run is for
and are covered by the pytest suite and (for the model's real output) the live sitting itself.

Did not run any reader, call any model, or touch the network at any point.
