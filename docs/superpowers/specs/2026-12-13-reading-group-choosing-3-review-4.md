# Review 4 of the third choosing's spec: Mary Prince's build and draft 5 (`d47dc378`)

A fresh reviewer agent, started on the Mac on 2026-12-13 for this review alone, took no part in writing the build or
draft 5. It worked from copies in a job folder (the spec, review 3, the six changed files before and after, the three
epubs, the support files and fixtures, the dry run; local paths replaced by placeholders), rebuilt the units, ran the
tests, its own mutants and the dry run on scratch copies it deleted, and called no model and no network. Its verdict
follows whole, as it returned it. It is the first review of draft 5.

# Verdict: APPROVE

## Required changes

None found. Draft 5's numbers, the kept/notes implementation, the diff's scope, and the dry run
all check out against the real file and the real code. See evidence below.

## Optional suggestions

1. `dryrun/dryrun_mp1.py`'s docstring still reads "Dry run of Jerusalem's sitting 1" — a stale
   copy-paste from the prior book's script (it actually runs `group.read_book("mary-prince", 1,
   ...)`, and its own output confirms this). Harmless, but worth fixing before this script is kept
   as part of the record for Mary Prince's build.
2. Review 3's suggestion 3 (the shared "this conversation ends after each chapter" sitting beside
   this book's own "a part at a time ... after each part") is present verbatim in the live first
   system prompt I generated. It is a stated, deliberate tradeoff, and draft 5's own build log says
   it was read aloud and kept; I agree it is acceptable, but it is still the kind of line worth one
   more human listen at the real sitting 1, same as review 3 flagged.
3. The provided dry run exercises only sitting 1 (unit 1), which has no mid-unit cut and no notes.
   The `kept`+`notes` interaction (unit 8, "Here perhaps...") and the four cuts inside her History
   are exercised only by `tests/test_texts.py` and `test_group.py`'s
   `test_mary_princes_units_come_with_their_labels_cuts_and_notes` — both of which I ran and which
   pass — not by any live `read_book()`/`turn()` dry run. Low risk given that test's directness, but
   a later sitting's own dry run (part 5, "Here perhaps...") would be the first live look at it.
4. The build log's "the private suites: 310" could not be checked: this bundle holds only
   `test_group.py` (132 passing), not whatever else "the private suites" includes.

## What I checked, and how

Copied the folder to a scratch directory (deleted after this review), split into `before/` and
`after/` trees, restored the support files `before/` lacked (`reading/__init__.py`,
`reading/choosing.py`, `tests/epub_fixtures.py`, `tests/test_choosing.py`, `backgrounds.py`,
`repair.py`, the two `group.py.bak-*` files — unchanged by this diff, so identical in both trees),
and pointed each `group.py`'s worktree `sys.path.insert` at its own tree. Ran everything with
`python3 -I`; never invoked `claude`, `curl`, or `sqlite3` for real.

**1. Draft 5's numbers, on the epub itself.** `read_epub` on `pg17851-images-3.epub` gave 267
paragraphs, 2,678 dropped words, sha256 matching the pinned value exactly. I built the real 9 units
with the real `Rule` from `books.py` and got per-unit words 562, 2607, 2767, 2907, 2881, 3438, 4172,
6136, 1788 — sum 27,258 — and passage counts 2, 11, 12, 13, 14, 14, 18, 24, 10, and a 600-word
longest passage ("I am often much vexed..."). All exactly match draft 5. For "could a kept heading
match the wrong paragraph": I scanned all 267 paragraphs for every occurrence (exact and prefix) of
each of the 9 headings. Eight of the nine are unique matches at their intended paragraph. "THE" (the
shortest) also prefixes paragraphs 13, 33, and 261, but each is reached only after `want` has
already advanced past it in the sequential scan, so none can be mismatched; I confirmed 7 is the
first occurrence anywhere in the file (0-6 read "The", lower-case, which doesn't match "THE"). I
checked the notes block (206-242) for any paragraph starting with the next heading, "NARRATIVE OF
LOUIS ASA-ASA," — none — so the "block runs to the next heading" rule can't be fooled into ending
early on this file. For "anything else in draft 4 draft 5 doesn't say": `start=None` isn't new or
risky — it's the same default Equiano's and Jerusalem's rules already use; `dropped_words`, `end`,
and `notes` are unchanged in the diff; I found nothing drift-shaped.

**2. `reading/texts.py` against draft 4.** A kept unit's `title` is the `rule.headings` entry, not
the matched paragraph (`found.append((heading, current))`, confirmed by a mutant, below, and by
`test_a_kept_heading_opens_its_unit_and_stays_in_its_text`). Citations are read from `"\n\n".join
(body)` before `body.extend(...)` appends notes — each unit's own pre-notes text only, confirmed by
`test_citations_are_read_from_a_units_own_text_not_from_its_notes` and by a mutant. I count five
feature-level refusals, all implemented and tested: a `kept` entry not among `headings`; a citation
to a note the notes block doesn't hold; a note no unit cites; a note cited from two units; and the
notes marker itself not found — plus three more defensive checks (a note given twice, stray text
before any note, and the two `Rule`-shape validations for an empty or heading-duplicate `notes`
field). I ran `before/`'s and `after/`'s `book_units("equiano", ...)` and `book_units("jerusalem",
...)` side by side: unit counts, titles, and every `sha256` are identical, both books, confirming
the refactor is a no-op for rules with `kept=()` and `notes=None`. The Final Empire's epub isn't in
this bundle, so I couldn't run it; its `Book` entry is textually unchanged in the diff, its rule
also has `kept=()`/`notes=None`, and the pre-existing `epigraph_before`+`divider` tests in
`test_texts.py` (229 of them, unmodified by this diff) all still pass unchanged under the new code.

**3. Diff.** `diff -u` of all six named files, `before/` against the top level, shows only: the new
`mary-prince` `Book` entry and its comment in `books.py`; the `kept`/`notes` fields, their
validation, and `_place_notes` in `texts.py`; new test functions only (no existing assertion
changed) in `test_texts.py` and `test_books.py`; the `CHOSEN`/`READING["mary-prince"]` additions in
`group.py`; and new test functions plus the one line draft 5 itself names (`CHOSEN ==` replaced by
`CHOSEN["jerusalem"] == 2`, "the whole of CHOSEN is held by the newest book's test") in
`test_group.py`. Nothing else changed.

**4. Tests.** `before/`: `tests/` 229 pass, `test_group.py` 127 pass (after adding `backgrounds.py`,
the two `.bak` files, and `repair.py`, which it also needs). `after/`: `tests/` 249 pass (229 + the
20 new kept/notes and book tests), `test_group.py` 132 pass (127 + the 5 new Mary Prince tests).
Matches the build log's "tests/reading: 229" (pre-change) and "249" (post), self-consistently.

Five of my own mutants, in `reading/texts.py`/`books.py`, each restored by `cp` from a saved copy
and diffed clean afterward:
- M1: `kept = heading in rule.kept` → always `False`. Killed: 7 failures (the heading search breaks
  immediately on Mary Prince's real units).
- M2: dropped the "cited from two units" raise in `_place_notes`. Killed: 1 failure (only the
  made-up test catches this — the real book never double-cites — which is itself informative: a
  real-file-only mutant run would have missed this gap).
- M3: `mary-prince`'s `dropped_words` 2678 → 2679. Killed: 5 failures, `book_units` itself refuses.
- M4: widened the citation search to also scan already-placed notes' own text. Killed: 9 failures,
  including on the real book ("the note [1] is cited from two units, 'THE' and 'THE HISTORY...'"),
  confirming required-change-2's "own text only" rule is load-bearing, not cosmetic.
- M5: a kept unit's title set to the whole matched paragraph instead of its `rule.kept` entry.
  Killed: 3 failures.

No survivors.

**5. Dry run.** I re-ran `group.read_book("mary-prince", 1, group.READERS)` myself (fake `claude`
and `sqlite3` only) in a fresh scratch `HERE`, independent of the supplied `dryrun/` files, and got
the same shape the build log claims: 30 turns, 6 first turns, 6 letters, every written file under
`books/mary-prince`, `books/pg*`, `choosing/`, or `readers/`. All six readers' first system prompt
and first user prompt are byte-identical apart from persona. I read `dryrun/ada.txt` and the other
five whole: the first prompt opens "THE / HISTORY OF MARY PRINCE, / A WEST INDIAN SLAVE. ...
PREFACE. / The idea of writing..." — the fix draft 5 describes, not draft 4's bug. I rebuilt unit
1's two passages directly: passage 2 ends on Pringle's "T. P." and does not spill into "THE HISTORY
OF MARY PRINCE..." — the Preface names Pringle, Joseph Phillips, and George Stephen, matching review
3's optional suggestion 1 exactly. Nothing in the prompts claims knowledge beyond the passage
reached; the standard "meet the book where it is" clause is present. True and fair for this book's
first sitting, with the dry-run-scope caveat above (optional suggestion 3).
