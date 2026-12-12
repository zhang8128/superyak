# Review 1 of the second choosing's spec (draft 1, `bc4a19c9`)

A fresh reviewer agent, started on the Mac on 2026-12-12 for this review alone, took no part in writing it. It
worked from copies in a job folder (the spec, the first choosing's spec and its build review 5, group.py with its
tests, backgrounds.py and the reading package; local paths replaced by placeholders), ran a small check on a
scratch copy it deleted, and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The fail-closed refusal for a third choosing must be checked before `choose()` does anything, and the spec
   doesn't say it will be.** `choose()` (`group.py` lines 630-648) runs, in order: `choosing_dir()`, then
   `fetch_catalogue()` (a network fetch) if the catalogue isn't already there, then `note(where, "catalogue: ...")`
   (writes `record.md`), then seeds every reader's Engram store (`pool.map(seed, readers)`), and only after all of
   that calls `propose()` per reader. `choosing_words(n)`'s refusal is described only as something `choose()`
   "takes its words from... for the number `choosing_dir()` gives" — it isn't said to run *first*. If the refusal is
   only discovered inside `propose()`/`turn()` (where `book=` is actually used), a choosing/03 attempt would already
   have fetched the catalogue, written a `record.md` note, and seeded six readers' real memory stores before
   failing — breaking this codebase's own rule, stated in `chosen_unit`'s docstring, that "each refusal raised
   before anything is written." The spec should say explicitly that `choose()` resolves and validates the words
   (raising `choosing_words`'s refusal) before the catalogue fetch, and the build plan should require a test that a
   third choosing leaves the folder exactly as it found it (no `pg_catalog.csv`, no `record.md`, no reader seeded),
   matching the "folder's file list the same after" discipline draft 5's own refusal tests used.

2. **The build plan doesn't name how `choosing_words(n)`'s output actually reaches the system prompt and the
   proposal text — and the current code's wiring is hardcoded, not parametrized, at exactly the spot review 5 was
   written to fix.** `propose()` (`group.py` lines 477-486) calls `turn(name, session, True, PROPOSE, readers,
   book=CHOOSING)`, using the module constants `PROPOSE` and `CHOOSING` directly, with no parameter for which
   choosing's words to use. For `choose()` to use `choosing_words(n)` at all, something has to change `propose()`'s
   signature (or an equivalent), and the invariant remainder of `PROPOSE` (everything after "The group has finished
   ___.") has to live in exactly one place so it isn't retyped into a second string that silently drifts from the
   first — the same class of bug review 5 found ("`system_prompt()` reuses `BACKGROUNDS[name][0]` verbatim for any
   book," with no per-book substitution). I confirmed on a scratch copy that `identity()`'s existing dispatch
   (`book in (SITTING, CHOOSING)`, line 166) already strips the Final Empire words correctly for *any* book tuple
   that isn't literally equal to `CHOOSING`/`SITTING` — so item 3 of the spec ("the identities... are without their
   words about The Final Empire") needs no change to `identity()` itself, and depends entirely on `choose()`/
   `propose()` actually being rewired to pass the new tuple through. The spec's build section should name the
   changed function(s) and signature(s) the way draft 5 named `read_chapter`'s and `meeting`'s (it did this for
   every earlier change in this spec family), and require a test of the real path — `choose()`'s actual
   `propose()` call for a second choosing, with the process faked — asserting the sent system prompt has none of
   the six Final-Empire-only clauses and the proposal prompt's first sentence is the new one, not unit tests of
   `choosing_words()` and `identity()` taken separately. The existing test
   `test_the_choosing_runs_from_proposals_to_the_book` (`test_group.py` lines 280-298) is hardwired to
   `group.CHOOSING`/`group.PROPOSE` and `choosing/01`; the plan should say a parallel test is added for choosing 2,
   not left to the dry run alone to catch.

3. **`choosing_words(n)`'s refusal for n ≥ 3 has no stated wording or exception type.** Every other refusal in this
   codebase is a `SystemExit` ending in a fixed phrase ("... Nothing read.", "... Nothing fetched.", "... Nothing
   asked."), and review 4 of the first choosing's spec required exactly this ("the nine refusals and their words")
   before approving the build. Draft 1 should give `choosing_words`'s exact message and confirm it raises
   `SystemExit` (not a bare `ValueError` or similar), since `choose()` has no `try`/`except` around it and `main()`
   relies on `SystemExit` propagating cleanly.

## Optional suggestions

1. The new system-prompt passage's clause "...Olaudah Equiano, which he wrote himself, a chapter at a time, and
   talked about each after every chapter" reads, on a strict parse, as if it could be Equiano who "talked about
   each after every chapter." It mirrors the structure of the already-approved `READING["equiano"]` sentence
   ("which he wrote himself and published in 1789, a chapter at a time... and talking about it after each
   chapter"), so this isn't a new pattern, but with two books now named it's denser; consider a semicolon
   ("...which he wrote himself; you read each a chapter at a time and talked about it after every chapter") to
   remove the ambiguity outright rather than rely on a reader parsing it the intended way.
2. The spec doesn't say what `choosing_words(n)` returns (a 2-tuple of the passage-pair and the proposal sentence,
   or something flatter). Pinning the shape in the spec, as draft 5 did for `CHOSEN`/`READING`, would save a
   back-and-forth at build review.
3. Consider stating directly that `choosing_dir()` itself needs no change (it already returns `choosing/02`); draft
   1 says this in passing ("Where it comes from") but not in "What changes," where a reader checking the build
   against the spec would look first.

## What I checked, and how

Read draft 1 in full, then grepped `group.py`, `reading/choosing.py`, `reading/books.py` and `backgrounds.py` for
every string and keyword the brief named (Mistborn/Final Empire/Equiano, `choosing_dir`, `CHOSEN`, `READING`,
`identity`, `system_prompt`, `PROPOSE`/`CHOOSING`/`PICK`, `second-look`/`fetch-book`) to find every place a choosing
assumes one book. Read `group.py`'s constants and `identity()`/`system_prompt()`/`turn()`/`propose()`/`pick()`/
`retry()`/`choose()`/`second_look()`/`fetch_book()`/`chosen_unit()` in full to trace exactly which turns get a fresh
system prompt (`first=True`) versus a resumed session (where `book=` is inert), confirming `second-look` and
`fetch-book` are already choosing-number-generic and need no change, as the spec says. Read `reading/books.py` and
`reading/choosing.py`'s `match_file`/`look_up` to confirm "today that is only The Final Empire" still holds: the
`equiano` entry in `books.BOOKS` has empty `titles`/`author`, so `match_file` can never match it as a file; a
second-choosing proposal of Equiano would correctly resolve through the Gutenberg catalogue, as the spec intends.
Read the relevant tests in `test_group.py` (the system-prompt, `turn()`, choosing, and review-5 identity tests) to
see exactly how the current code is pinned down and which of those pins a second-choosing build would have to
extend or duplicate. Read review 5 in full for precedent on what "every place" means in this codebase and the
"Draft 5"/"Building draft 5" sections of the first choosing's design doc for the level of naming and refusal-wording
detail this project expects before a build starts, which this draft falls short of. Made an isolated scratch copy
of `group.py`, `backgrounds.py` and `reading/` in `/tmp` (deleted after use) and ran a small `python3 -I` script
against it, with no network or process calls, to confirm empirically that `identity()`'s existing tuple-equality
check strips the Final Empire words for any book tuple unequal to `CHOOSING`, which underlies required change 2.
Did not run any reader, call any model, or touch the network. Did not open `2026-12-12-reading-group-choosing-
design.md` past what was needed for precedent (drafts 2-4's full text, beyond draft 5 and the parts grepped, was not
read line by line, since the spec under review follows only draft 5 and review 5).
