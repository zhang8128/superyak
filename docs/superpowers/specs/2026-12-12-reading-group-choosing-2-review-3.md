# Review 3 of the second choosing's spec: draft 3, Jerusalem's sittings (`6d67cd5a`)

A fresh reviewer agent, started on the Mac on 2026-12-12 for this review alone, took no part in writing it. It
worked from copies in a job folder (the spec, the first choosing's spec, the program and tests, the reading package
and the epub itself, Gutenberg #15837; local paths replaced by placeholders), recomputed the measurements on a
scratch copy it deleted, and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The build plan has no isolation/regression test for a third book's folders.** Draft 3's "Build, test-first"
   list for test_group.py (lines 211-215) checks `chosen_unit`, the refusals, the `READING` pair, and the faked
   system prompt's wording, but it never says a Jerusalem sitting is proven to leave Equiano's and The Final
   Empire's files untouched. The precedent (the first choosing's draft 5) treated exactly this check as
   required, not optional: `test_a_chosen_books_sitting_3_beside_the_final_empires_touches_none_of_its_files` in
   test_group.py (lines 949-984) seeds fake content under `units/03`, `notes/03` and `books/equiano/notes/03`,
   snapshots it byte for byte, runs `read_book("equiano", 3, readers)`, and asserts both that the old bytes are
   unchanged and that every new path starts with `books/equiano`. `chosen_unit` and `read_book` are unchanged by
   this draft and are already generic (keyed only by `key`, never hardcoded to a book), so the risk is lower than
   when that machinery was first built — but it is exactly the kind of regression a second chosen-book folder
   coexisting with Jerusalem's new one could hit (a stray glob, a shared constant, a notes-folder default), and
   it is untested as written. Add a parallel test: write marker files under `units/NN`, `notes/NN` and
   `books/equiano/notes/NN`, run `read_book("jerusalem", 1, readers)`, and assert both older books' bytes are
   unchanged and every new path starts with `books/jerusalem`.

## Optional suggestions

1. The two labels carrying the book's own embedded quotation marks — `Book Two: "And They Saw Heaven Open"` and
   `Book Three: Loss of "L'Univers"` — render as `You're starting Book Two: "And They Saw Heaven Open".` and
   `That's the end of Book Three: Loss of "L'Univers".`, where the label's own closing quote sits immediately
   before the sentence's final period. I rendered both sentences directly and they stay legible, but the
   quote-then-period sequence (and the apostrophe-inside-quote in the second) is worth a deliberate read-aloud
   at the dry run, the way draft 5's dry run caught "The title page and the dedication begins." reading oddly for
   Equiano's first label.
2. Decision 1 undersells how spoiler-heavy Leach's Introduction is — worth saying so plainly in the spec, since
   it strengthens rather than weakens the case for dropping it (see "What I checked" below).

## What I checked, and how

I copied `reading/` and `pg15837-images-3.epub` into a scratch directory, put `reading/` on `sys.path`, and ran
`reading.texts.read_epub` and `units` directly against the real file (no network, no reader, no model).

**1. Every measured number.** `shasum -a 256` on the file gave
`6cd55710d2c19bfff41e6eabe35c42247b4cba933db1c17b99aa4e6ef7583cc1`, matching the spec exactly. `read_epub` gave
1,849 paragraphs and 2,663 dropped words, both exact. I indexed the paragraph list directly: Gutenberg's header
is paragraphs 0-8, the title page 9-15, the contents 16-23, Leach's signed Introduction 24-36, "BOOK ONE" at 37,
"THE INGMARSSONS" at 38, heading "I" at 39, "II" at 95, "III" at 127, "IV" at 172 — every one exact. All 20
headings in the proposed rule (`"I"`, `"II"`, `"III"`, `"IV"`, then the sixteen titles, exactly as the spec
spells them, quotes and apostrophes included) matched exactly one paragraph each, at the positions the spec
names, with "BOOK TWO" standing alone at 347 and "BOOK THREE" at 1233. The last narrative line is paragraph
1842 ("...we want to go home.") and the licence heading "THE FULL PROJECT GUTENBERG™ LICENSE" (with the real
U+2122 character) is 1843, exact. I then built the actual `Rule` (the 20 headings, divider `r"BOOK
(TWO|THREE)"`, end the licence heading, no start, `epigraph_before=False`) and ran `units()` on the real
parse: 20 units, 77,756 words total, 304 passages at `passages(text, 300)`, longest passage 342 words, none
over 1,000. Smallest unit "The Big Log" at 674 words, largest "The New Way" at 7,940 — all exact matches, no
mismatches found anywhere in the "Measured on the file" or "Applied to the file" sections.

**2. Whether the units hold exactly the novel's text.** I printed the paragraphs on both sides of every
divider: paragraph 346 (just before "BOOK TWO") is ordinary Book One narrative (Kaisa's dialogue), and
paragraph 348 (just after) is the next heading itself — no Book Two title page or epigraph sits between them,
so nothing is lost there. Same check at the Book Three boundary (1232/1234): ordinary narrative right up to
"BOOK THREE", the next heading immediately after. I also sampled two chapter-to-chapter transitions inside
Book Two (around paragraphs 408-412 and 994-997): the narrative runs straight from one chapter's last line into
the next heading, no gaps. I checked the whole book for block-quote-flagged paragraphs (which `epigraph_before`
would need to catch): there is exactly one in the entire 1,849-paragraph file, in the Gutenberg licence text
after the end marker — nowhere near a heading — confirming "no epigraphs" and `epigraph_before=False` are both
correct. I also searched every unit's paragraph list for "BOOK TWO", "BOOK THREE", "THE INGMARSSONS",
"INTRODUCTION" and Leach's signature line as a standalone paragraph: none appear in any unit.

**3. Leach's Introduction.** I read all 13 paragraphs (24-36) in full. It is considerably more spoiler-heavy
than the spec's decision 1 states: beyond "what became of the real people," it names the infanticide and
Ingmar's redemption (Book One, units 1-4's plot), the auction and Gertrude's renunciation (units 17-18), the
dance on the night of the wild hunt (unit 9), the shipwreck ("Loss of L'Univers," unit 12), Karin sacrificing
the farm for her pilgrimage and her brother abandoning his love to win it back, and the closing emigration
scene — and it quotes the novel's own last line verbatim ("We don't want to go to Jerusalem; we want to go
home."). Leaving it out is clearly fair to readers who chose the novel, not the critic's preview of it; nothing
else in the front matter (Gutenberg's header, the bibliographic title page, the chapter-list contents) is the
novel's or the author's own words, so there is nothing else worth keeping.

**4. The sitting's words and labels.** The READING pair's claims check against the title page and metadata
("JERUSALEM. A Novel. ... Translated by VELMA SWANSTON HOWARD," "Translator: Velma Swanston Howard") — true and
unsteering, and the "what's ahead" sentence is reused, not retyped, same as Equiano's. The 20 labels sum
correctly (4 + 7 + 9) and name each heading's own title exactly, with "Book One/Two/Three" prefixes matching the
book's real structure. I rendered the two quoted labels inside the actual sitting sentences (see suggestion 1);
they read, if slightly unusually punctuated, clearly.

**5. The build plan against the precedent.** I compared Jerusalem's "Build, test-first" section against the
first choosing's draft 5 (steps 1-4) and its review 4/5 required changes, and against the actual code:
`chosen_unit`, `read_book`, and `identity()` in group.py are already generic (keyed by `key`/by book-tuple
identity, never hardcoded to "equiano"), and `reading/books.py`'s `book_units` is keyed by `key` throughout, so
this draft correctly scopes itself to data only (one `Book()` entry, two dict entries) plus tests, rather than
redoing the machinery. The one gap against the precedent's thoroughness is the missing third-book isolation test
(required change 1).
