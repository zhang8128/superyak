# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The build notes' sha256 hashes for group.py are wrong.** The notes say: "`group.py` (sha256
   d5ecd79e197a76c6, was 70fb55f712ffbaa8)". I hashed the actual files with both `shasum -a 256` and
   Python's `hashlib.sha256`, independently: `group.py` is `d780fd238f1c6d4065430207fccdd6520dc1b976c
   b282c68c8dfd67da1c2b7dc` (prefix `d780fd238f1c6d40`), `group.py.before-memline` is `43c1d3c502569
   2ab6088e6e55221b4c334871fab96393fe31a3931684b6f6d30` (prefix `43c1d3c5025692ab`). Neither matches the
   claimed value. `test_group.py`'s two hashes in the same sentence are correct (`35f83a5013efe1c3` and
   `a70765578cc8dbc0`, both confirmed). The content itself is right — `diff group.py.before-memline
   group.py` shows exactly the two hunks `group.py.diff` claims, nothing else, and the tests and mutants
   below confirm the behavior — so this is a transcription error in the notes, not a build defect. But a
   false hash is exactly the kind of claim this project otherwise uses as hard evidence; fix the two
   numbers before this build notes entry is trusted by a later reader.

No other required change. The spec's own required fix from review 1 (give the first choosing `CHOOSING`
"with each sitting" too, and adjust `test_only_the_two_book_passages_differ`, rather than leaving the
false rationale) is correctly built: `system_prompt`'s rule is `"after each chapter" if book is SITTING
else "with each sitting"`, matching "What changes" point 2/3 exactly, not draft 1's `book in (SITTING,
CHOOSING)`.

## Optional suggestions

1. Review 1's optional suggestion 1 (Decision 1 cites FIRST/WEEK, which never reach a choosing's own
   first turn, overstating what a choosing's reader sees) is still present in draft 2, word for word.
   Not required — the conclusion still holds on the shared "one sitting to the next" clause alone — but
   it would be cheap to trim now that the file is open again.
2. `dryrun_hod2.py` only saves the first turn of each reader and one shared letter prompt; a full capture
   (all 108 turns) would have let a reviewer see the whole sitting without re-running it, as I did below.

## What I checked, and how

Copied the folder to a scratch directory (`/tmp/memline-review.*`, deleted after this review), pointed
`group.py`'s `sys.path.insert` at the copy. Ran `/usr/bin/python3 -m pytest test_group.py`: 143 passed,
matching the build notes. Re-ran `test_group.py.before-memline` against `group.py.before-memline`: 141
passed, a delta of +2 matching the claimed private-suite delta (321, was 319) exactly, though I could not
see the other three private suites.

Traced every book tuple that reaches `system_prompt`: `SITTING` (default in `read_chapter`), the four
`READING` values (via `read_book`), and `CHOOSING`/`CHOOSING_2-4` (via `choose`→`propose`→`choosing_words`).
Nine tuples, matching the spec's enumeration and `test_only_the_final_empires_sittings_...`'s own count
(`4 + len(group.CHOSEN)`). `pick`/`retry` never call `turn(first=True)`, so no other tuple is ever used.
`identity()`'s separate `book in (SITTING, CHOOSING)` rule is untouched, as the spec says it would be.

Confirmed the moved test is still a real guard, not weakened: it now also pins the "ends" sentence's exact
text for both SITTING and CHOOSING (via `SITTING_ENDS`/`OTHER_ENDS`, counted and substituted), and the
shared body outside the two book passages and the ends field is proved correct for every one of the nine
book tuples, not just SITTING and CHOOSING, because `system_prompt` formats one shared `SYSTEM` string for
all of them — any typo in that shared text shows up identically everywhere. I checked this isn't merely
asserted: I mutated the shared body (changed "Nobody grades you" to "Nobody grade you") and it was caught
by `test_a_sittings_system_prompt_is_byte_for_byte_as_before` (SITTING's full-text pin against the pre-
choosing backup) and by `test_the_choosing_system_prompt_says_...` — not by the moved test itself, since
the typo lands identically in both SITTING and CHOOSING text and so survives the differ check, but it is
still killed elsewhere. No gap: a change anywhere in the shared template is caught by the SITTING pin.

Ran the six mutants from the build notes, plus seven of my own, each as a standalone edit to the scratch
copy's `group.py`, with pytest run after each and the file restored before the next:

- `book in (SITTING, CHOOSING)` (draft 1's rule): killed by the two new tests.
- `is` → `is not`: killed by 4 tests, including the SITTING byte-for-byte pin.
- "with each sitting" → "after each part" for others: killed by the two new tests.
- "after each chapter" → "after each sitting" for SITTING: killed by 4 tests.
- the template's literal restored (drop `{ends}`, hardcode "after each chapter"): killed by 3 tests,
  including the AST test that checks the template holds `{ends}` exactly once — not by the SITTING pin,
  since that case happens to leave SITTING's own text unchanged.
- `ends` a constant ("with each sitting" regardless of book): killed by 4 tests.
- mine: `ends` always "after each chapter": killed by the two new tests.
- mine: `book == SITTING` instead of `is SITTING`: **not killed** (143 passed). Confirmed this is a true
  equivalent mutant, not a gap: I listed every book tuple's value and found no two are equal by content
  (`==` across all 9 tuples found zero duplicates), so `==` and `is` agree at every real call site.
- mine: "each sitting" → "every sitting": killed by the two new tests.
- mine: `{ends}` appearing twice in the template: killed by 5 tests, including the AST count check.
- mine: typo outside the ends field ("Nobody grades you" → "Nobody grade you"): killed by the SITTING pin
  and the choosing-specific test (not the moved test — see above).
- mine: SITTING's `ends` set to `""`: killed by 4 tests.
- mine: "chapter" → "Chapter" (case) for SITTING: killed by 4 tests.

For the dry run, I read all six captured `dryrun-hod2-out/*.txt` and `letter-prompt.txt`: each holds "this
conversation ends with each sitting" exactly once and "ends after each chapter" zero times; the six differ
only in each reader's own identity and "others" list; the first prompt matches the build notes' quotes
exactly. I then reconstructed the fixture state (copied `books/pg219-images-3.epub`, whose sha256 matches
`reading.books.BOOKS["heart-of-darkness"]`'s pinned hash, and wrote a `choosing/04/book.txt` marker) and
ran `read_book("heart-of-darkness", 2, ...)` myself with the process faked the same way: 108 turns, matching
the build notes exactly. I scanned all 108 captured prompts: all 15 passages appear in order exactly once
each per reader, no chapter II/III text or part-3 label appears anywhere, "ends after each chapter" never
appears, and "Kurtz" appears only inside the real, in-sequence Gutenberg text of passage 11 (the book's own
first mention of him, not an added spoiler). No reader, model, or network call was made in any of this.
