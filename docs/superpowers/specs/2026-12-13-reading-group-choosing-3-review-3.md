# Review 3 of the third choosing's spec: draft 3, Mary Prince's sittings (`98d4e89a`)

A fresh reviewer agent, started on the Mac on 2026-12-13 for this review alone, took no part in writing it. It
worked from copies in a job folder (the spec, the previous book's review 3, the epub itself, the reading package and
its tests, the program; local paths replaced by placeholders), recomputed the measurements on scratch copies it
deleted, and called no model and no network. Its verdict follows whole, as it returned it.

# Verdict: APPROVE WITH CHANGES

## Required changes

1. **Unit 1's word count and the grand total are off by 2 words; fix before they are pinned.**
   Spec: "Unit 1, the title page and the preface, 562 words" and "9 units, 27,244 words" total.
   I rebuilt Unit 1 exactly as the rule describes it: start "THE" at paragraph 7, the text between
   it and "PREFACE." at paragraph 22 (paragraphs 8-21), plus the Preface's own body (23-32, since
   want==0 keeps the lead in the same unit, as the existing "HALF" marker test already does).
   That is 24 paragraphs, 560 words by direct count, not 562. 560 + 1 ("THE") + 1 ("PREFACE.")
   = 562 exactly, so the 2-word gap looks like counting the start marker and the heading paragraph
   themselves, which `units()`'s existing convention excludes from unit text (confirmed against
   the HALF test in test_texts.py, and against Equiano's and Jerusalem's own pinned units, which
   also exclude their start/heading paragraphs). Every other unit I rebuilt (History's 5 parts,
   Supplement's 2, Asa-Asa's narrative, all 28 notes' groupings, the 600-word longest passage)
   matched exactly; only Unit 1 and the total (27,242, not 27,244, the same 2 words) are wrong.
   Fix these numbers, or the measurement method if the marker and heading text are meant to count,
   before they go into books.py and its tests: `book_units()` checks measured numbers exactly, so
   a wrong anchor either gets silently fixed during the build with nobody noticing why, or gets
   asserted against as written.

2. **What a `kept` unit's `Unit.title` becomes is left unstated; pin it down before building.**
   For an ordinary heading, `Unit.title` is the paragraph's own exact text, and that paragraph is
   excluded from the unit's body text (confirmed: PROLOGUE/1/2/EPILOGUE never appear inside their
   own unit's text in the BOOK/RULE fixture). For `kept`, the spec says the matching paragraph
   "stays as the first of its unit's text," but never says what the unit's `title` is: the whole
   matched paragraph (70+ words for paragraph 49) or the short opening-words string that is the
   actual `rule.headings`/`rule.kept` entry ("My new master was a Captain I")? Nothing downstream
   breaks either way for Mary Prince — group.py's chosen-book path reads `books.BOOKS[key].labels`
   by index, never `unit.title`, to name a sitting — but two builders could reasonably choose
   differently, and a test needs one fixed answer to assert. State it explicitly; for consistency
   with how an ordinary heading's title equals its own `rule.headings` entry, the natural choice is
   that a `kept` unit's title is likewise its `rule.headings`/`kept` entry, not the whole paragraph.

3. **The build plan has no test combining `kept` and `notes` in one unit, which is this book's
   hardest real case.** Mary Prince's own unit 8 ("the editor's Supplement, part 2 of 2") is both
   opened by a `kept` paragraph (172, "Here perhaps we might safely leave the case") and has notes
   20-28 appended after it: the one unit in the whole book where both new features are live at
   once. The "Build, test-first" section's six bullets for tests/reading/test_texts.py test `kept`
   and `notes` as separate features on small made-up paragraphs, but none of the six exercises a
   unit that is both kept-opened and notes-appended. The existing `epigraph_before` feature has six
   dedicated interaction tests of its own (against `start`, against a part's title page, against
   its own absence, and so on); this feature's state machine deserves the same. Add a synthetic
   test where a `kept` paragraph opens a unit that a later note cites, and assert the unit's final
   text is [kept paragraph] + [its own following paragraphs] + [its notes], in that order, nothing
   dropped or duplicated.

## Optional suggestions

1. Decision 1 says the Preface "names two men and says she is in England." It actually names three
   (Pringle, who signs it; Joseph Phillips, who verified her Antigua years; George Stephen, who
   supplied Asa-Asa's narrative, in the postscript), and never says outright that Mary is currently
   in England — that's implied (a lady "residing in my family," Pringle's London address and
   dateline, and her own History, paragraph 115, saying she now lives with the Pringles). The real
   claim, that the Preface tells no event of her History ahead of the readers, held up on my read;
   the supporting sentence is just a little loose.
2. The notes-citation search (a mark such as "[20]" in a unit's own text) should probably be
   specified as searching only the unit's pre-notes narrative, never an already-appended note's own
   text. Not an issue here — no note's own body contains a bracketed mark, I checked all 28 — but
   `Rule.notes` will likely be reused for a future book where it could matter, and a later reviewer
   would have to re-derive the intended scope from the code rather than from this spec.
3. Decision 5 keeps the shared line "this conversation ends after each chapter" for a book that, by
   decision 5's own words, "has no chapters" and is read "a part at a time." That's a reasonable,
   explicit tradeoff (consistency with every other book's prompt), but worth a second listen at the
   dry run: "a part at a time... after each part," then "after each chapter," may read oddly, the
   way draft 5's dry run caught an oddly-read label for Equiano's first unit.

## What I checked, and how

I copied `reading/` and `pg17851-images-3.epub` into a scratch directory outside the repo, put
`reading/` on `sys.path`, and ran `reading.texts.read_epub` directly against the real file with
`python3 -I` (no network, no reader, no model). `hashlib.sha256` on the file gave
`352008e2477bf88c39a791a76675a2145c1baa811bbbd9a6cbeef7142a2acd3a`, matching the spec exactly.
`read_epub` gave 267 paragraphs and 2,678 dropped words, both exact.

**1. Measurements.** I indexed every paragraph the spec names by position: Gutenberg's header
(0-6), the title page (7-21, Cowper's epigraph at 15-16, the imprint at 17-21), the Preface
(22-32), her History (33-117, raw 13,818 words), the Supplement (118-204, raw 8,697 words),
FOOTNOTES: (205-242, 28 notes, 9 with continuation paragraphs, e.g. note 20 at 225-230), Asa-Asa's
narrative (243-260, raw 1,788 words), and the licence heading (261) — every index and raw word
count matched exactly. The four History cuts (49, 65, 85, 100) and the Supplement cut (172) are at
the exact paragraphs and open with the exact words the spec quotes. I then built the 9 proposed
units by hand (start "THE"; the 4 plain headings; the 5 `kept` entries; notes pulled out of
205-242 and grouped by leading "[n]" marks, reattached after whichever unit's pre-notes text cites
them) and matched the spec's per-unit word and passage counts for 8 of 9 units, all 28 notes cited
by exactly one unit each with none missing or doubled, and the 600-word longest passage — except
Unit 1 and the grand total, both off by 2 (required change 1).

**2. Cut points.** I read the full text on both sides of each of the 5 cuts. The four History cuts
are genuine turns: sold to Captain I—— at Spanish Point (49), shipped to Turk's Island (65), taken
to Mr. Wood in Antigua (85), taken to England (100) — each a new owner or place, as decision 2
claims, and none of the labels name where she is going next. I found no gap or overlap between any
two adjacent units' paragraph ranges, so nothing is lost or doubled. The Supplement cut (172) is
Pringle's own rhetorical turn from answering Mr. Wood to calling his witnesses, as decision 4
states, not a turn in her own narrative — a different, but stated and defensible, kind of cut.

**3. The `kept`/`notes` features.** I confirmed every `kept` prefix and every plain heading is
unique across all 267 paragraphs (no earlier or later paragraph starts with the same words), so
the "first paragraph, in order, that starts with it" rule cannot mismatch on this file. I confirmed
every one of the 28 "[n]" marks in the narrative appears exactly once, in exactly one unit's text,
and that no note's own body contains a bracketed mark. I found the two gaps above (required 2 and
3) by comparing the feature's spec against how the existing `Rule`/`units()` code already handles
the analogous cases (ordinary headings, `epigraph_before`), and against the existing test suite's
level of interaction coverage for comparable features.

**4-5. Decisions, words and labels.** I read the whole Preface and Mr. Wood's letter and Pringle's
rebuttal through paragraph 172, looking for any event of her History told ahead of time, and found
none (see optional suggestion 1). Measured against review 3's finding that Leach's Introduction to
Jerusalem was spoiler-heavy enough to justify dropping it, Mary Prince's Preface is the opposite
case: contemporaneous with the 1831 book and silent on her History's events, so including it is the
more defensible of the two calls, and Asa-Asa's narrative is announced on the book's own 1831 title
page, so it is squarely part of the volume these readers chose. I checked the READING pair's claims
against the title page and found them accurate, and confirmed the 9 labels avoid naming any of the
places the 4 History cuts reveal (numbered parts, not place names, as decision 2 intends).

**6. Build plan.** I compared the "Build, test-first" section against the precedent review's
required change (the missing third-book isolation test) and found this draft explicitly plans one
("a sitting touching no other book's files") — that lesson was applied. The remaining gap is the
missing `kept` + `notes` interaction test (required change 3), and the missing explicit answer for
`Unit.title` on a `kept` match (required change 2) that a test for it would otherwise have to guess.
