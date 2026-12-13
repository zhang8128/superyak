# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The "Measured" section's per-chapter word/passage figures are wrong: they exclude each chapter's title
   paragraph, which the committed Rule actually includes.** The spec says "chapters run 336 to 3,386 words and
   2 to 13 passages, 201 in all; the largest are chapter 21 (13) and chapter 6 (13)." I built the spec's exact
   `Rule(headings=tuple(f"CHAPTER {n}" for n in range(1,33)), end="THE FULL PROJECT GUTENBERG™ LICENSE")`,
   made a candidate `Book` with the pinned sha256 and `dropped_words=2838`, and ran it through
   `reading.books.book_units` (not `units()` alone) on the real `pg708-images-3.epub`, then `reading.texts.passages`
   at 300 words. Real result: 339 to 3,388 words, 2 to 14 passages, **207** passages total. Chapter 21 is the sole
   largest at 14 passages (3,388 words); chapter 6 is second at 13 (3,181 words); chapter 32 is smallest at 339
   words. Subtracting each chapter's own title paragraph (e.g. chapter 21's "The Escape", 2 words; chapter 6's
   "The Little Miner," 3 words; chapter 32's "The Last Chapter," 3 words) from these real counts reproduces the
   spec's exact wrong numbers (3,386, 3,178, 336) and the wrong total (201), confirming the cause: decision 9 is
   right that "each unit opens on its chapter's title paragraph," but the Measured section's own arithmetic was
   done as if it didn't. `pg-measures.txt` has the identical bug (its "median 1,457" is also title-excluded; the
   real median, computed from book_units, is 1,423.5). I confirmed 207 and the per-chapter table a third way, by
   running the real `group.chosen_unit("princess-and-the-goblin", n, ...)` for all 32 units against the real
   epub file: labels, title-paragraph openings, and the 207-passage total all match `book_units`, and no bare
   "CHAPTER n" paragraph leaks into any unit's text. Fix: update the word/passage range, the 201 total, and
   "the largest are chapter 21 (13) and chapter 6 (13)" (should read chapter 21 at 14, chapter 6 at 13).

2. **The ceiling projection and the 32-sitting timing-fit total both inherit required change 1's wrong totals.**
   "13 passages project ... to 78,501 + 12 x 1,770 + 40,000 = 139,741" uses the wrong max (13); at the real max
   of 14 passages it is 78,501 + 13 x 1,770 + 40,000 = **141,511**. This is still under the highest peak ever
   measured (144,202) and under 150,000, so the safety conclusion is unaffected, but the margin is 2,691, not
   4,461, and the quoted number is wrong. Likewise "32 sittings take 438 minutes by the fit" uses the wrong total
   of 201 passages; at the real total of 207, 32 x 10.0 + 0.59 x 207 = **442.1**, not 438.6. The "about 14
   sittings ... about 260" alternative is unaffected in practice: grouping to ~15 passages still needs
   ceil(207/15) = 14 sittings, at 262.1 minutes, still "about 260." Because both projections share the same
   passage total, the claimed savings of "about 180 minutes" is actually exact either way (442.1 - 262.1 = 180.0,
   and 438.6 - 258.6 = 180.0), so decision 8's headline comparison survives the fix; only the two absolute
   numbers (139,741 and 438) need correcting.

3. **Decision 8's claim "every book with chapters went by chapter" is not true, and the spec's own text two
   sections earlier says so.** Heart of Darkness (choosing-4 draft 3, included in this bundle) has three chapters
   but was cut into seven parts, each at most 20 passages, specifically because its chapters would otherwise
   exceed the measured context ceiling — it did not go "by chapter." Of the five earlier books, four with
   chapters (Final Empire, Equiano, Jerusalem) went by chapter; Heart of Darkness, the one book whose chapters
   were long enough to matter, did not. Stating the rule as universal, right after the spec's own "Measured"
   section has just distinguished Princess and the Goblin from Heart of Darkness by the ceiling, reads as
   overclaiming a precedent that the one case where it was tested went the other way. The decision should say
   the chaptered books went by chapter except Heart of Darkness, cut only because of the ceiling, and that
   Princess and the Goblin's chapters (even at the corrected 14-passage, 141,511-token max) stay safely under
   it, which is the real reason no cut is needed here.

## Optional suggestions

1. "Build, test-first" doesn't name the existing `set(group.READING) == set(group.CHOSEN)` test, unlike Heart
   of Darkness's plan ("the existing ... test holding with the new key"). I added the book to a scratch copy's
   `CHOSEN`/`READING`/`reach_check.py` and ran the full suite: this test, and the memory-line test, both pass
   unmodified since they're already generic over `READING.values()`. Nothing is missing; naming both would
   just match the precedent's level of documentation.
2. `pg-measures.txt`'s median figure has required change 1's bug too; worth fixing there since it may be
   reused as a script for the next book.

## What I checked, and how

Copied `reading/`, `books/`, `tests/`, `group.py`, `test_group.py`, `reach_check.py`, `backgrounds.py`, `repair.py`
and the `.bak-before-*` files to a scratch directory (`mktemp -d`), with `group.py`'s and `test_group.py`'s
`sys.path.insert` already pointing at `HERE`. Ran everything with `/usr/bin/python3` (pytest 8.4.2 is only on
this interpreter, matching choosing-4 review 4's setup).

Re-measured `pg708-images-3.epub` directly with `reading.texts.read_epub`: sha256, byte count, 1,291 paragraphs,
51,205 total paragraph words, and `dropped_words` 2838 all match the spec exactly. Confirmed all 32 "CHAPTER n"
headings occur exactly once each, at the indices `pg-measures.txt` gives (first at paragraph 11, last at 1278);
confirmed paragraphs 0-10 are the Gutenberg header/title/"by"/author/CONTENTS; confirmed each heading is followed
immediately by a short title paragraph (all 32 checked); confirmed the licence heading occurs exactly once, at
paragraph 1285, immediately after chapter 32's last body paragraph.

Built the spec's exact `Rule` and a candidate `Book` (pinned sha256, `dropped_words=2838`, labels "chapter 1" to
"chapter 32"), ran it through `reading.books.book_units` (required change 1's method). Separately added the same
entries into a scratch copy of `reading/books.py`, `group.py` (`CHOSEN`, `READING`), and `reach_check.py`
(`FILES`), then ran `test_group.py`: 146 of 147 tests pass unmodified; the one failure is Heart of Darkness's
"whole of `CHOSEN`" test, exactly what decision 10 says must be narrowed. Narrowed it and added an equivalent
pinning test for the new book (as decision 10 and the precedent's review 4 require): full suite is 147/147.

Called the real `group.chosen_unit("princess-and-the-goblin", n, group.READERS)` for all 32 units against the
real epub, in a shelf laid out the way `hshelf`/`mshelf` are built in `test_group.py`, with choosing 01-05
settled. Confirmed labels, each unit opening on its title paragraph, 207 total passages, no bare "CHAPTER n"
text in any unit. Checked `group.system_prompt` and `read_chapter`'s prompt-building (lines 326-353): the
system prompt names only "George MacDonald's The Princess and the Goblin," none of the other four books or
any Final-Empire-only clause, and says "ends with each sitting," not "ends after each chapter"; the first
prompt is `FIRST + "You're starting chapter 1."`, as the draft claims.

Compared the "Build, test-first" section against choosing-4 draft 3/4's own build-test-first text and build
notes, and against review 3's and review 4's required changes there (the `dropped_words` pin, the reach-check
test, the file-isolation test, the whole-`CHOSEN` chain): all four have a named equivalent here except the
generic `set(READING) == set(CHOSEN)` test, which the optional suggestions note.

Did not run any reader, call any model, or touch the network. Deleted the scratch directory
(`/tmp/pg-review.uwcB4Q`) as the last step before replying.
