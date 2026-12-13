# Verdict: APPROVE WITH CHANGES

## Required changes

1. **`dropped_words` must be 2673, not 408; as pinned, `book_units()` will refuse this book every time.**
   `book_units()` (reading/books.py) checks `parsed.dropped_words != book.dropped_words` and raises
   TextError on any mismatch; the spec's own words call this "the hash and `dropped_words` pinned (a
   changed file refuses)." I copied `reading/` and `pg219-images-3.epub` into a scratch directory, put
   `reading/` on `sys.path`, and ran `reading.texts.read_epub` directly with `python3 -I` (no network, no
   model). sha256 matched the spec exactly (`a84116057e...8352d7e`). `parsed.dropped_words` is **2673**,
   not 408. Pinning 408 means every call to `book_units("heart-of-darkness", ...)` raises "the parse
   dropped 2673 words, not 408 as measured," and nothing is ever read.
   408 is a real but different number: 38,312 (total paragraph words, matches the spec) minus 37,904
   (the sum of the spec's own seven unit word counts, which I rebuilt exactly, see below) is 408. That
   gap is the front matter before heading "I" (48 words, paragraphs 0-9, dropped because this Rule has
   no `start` marker, as Jerusalem's Introduction is also dropped this way), the three bare headings
   "I"/"II"/"III" (3 words), the end-marker paragraph itself (paragraph 211, 14 words), and the Project
   Gutenberg license text after it (paragraphs 212-217, 343 words; in this epub's markup the license is
   inside `<li>` elements, unlike the other three books, so it is *not* "outside any paragraph" here).
   48+3+14+343=408 exactly, but none of that is what `Book.dropped_words` represents: that field is
   strictly `parsed.dropped_words`, a fixed property of the file and parser, independent of any Rule.
   Fix the pinned value to 2673.

2. **The one change nobody outside the private folder can check has no planned test.** "Changes" item 3
   says `reach_check.py`'s `FILES` gains the new epub, but "Build, test-first" names a test for every
   other change (`book_units`, `CHOSEN`/`READING`, `chosen_unit`, a real-path test of sitting 1) and
   none for this one. `reach_check.py` is not in this folder, so I cannot judge what it checks or
   whether a missed `FILES` entry would be caught some other way. Given the rest of this draft is
   test-first by design, the one line that touches a file I cannot read needs its own named test (that
   `FILES`, or whatever it exposes, lists the new epub) before "nothing else changes" about it is safe
   to build on trust.

3. **The build plan drops two checks its own precedent used for every earlier book.** Choosing-3's
   drafts 3, 4 and 5 (Mary Prince) each planned, and the build notes confirm each built, "a sitting
   touching no other book's files" and `set(READING) == set(CHOSEN)" in test_group.py; review 3 of that
   spec specifically credited draft 3 for carrying over the file-isolation test as an earlier lesson
   (from Jerusalem's build). This draft's "Build, test-first" section names `book_units`,
   `CHOSEN`/`READING`, `chosen_unit`, and a real-path test, but neither of these two. Add them for
   Heart of Darkness, matching the bar already set for Equiano, Jerusalem and Mary Prince.

## Optional suggestions

1. The ceiling table's two 20-passage units project a worst-case peak of 152,131: decision 7 says this
   is 7,929 above the highest peak ever measured (144,202), and calls the 20-passage cap "my judgement."
   152,131 is also above the "none passed 150,000" band the measures report across all 540 sessions,
   a second number decision 7 doesn't name. Naming it too would let a reviewer weigh the margin against
   the actual track record, not only against the single highest peak.
2. `reading/books.py`'s other three Gutenberg entries each state "no titles, no author" (or the fields
   plainly default that way) in their own comment. Draft 3 doesn't say this for Heart of Darkness; the
   defaults are correct (it's a committed catalogue choice, not a file Andy gave the group), but saying
   so would match the other three entries' level of explicitness.
3. The dry-run bullet doesn't call out decision 9's own tension the way Mary Prince's draft 3 did for
   its "a part at a time... after each chapter" wording. Four of seven Heart of Darkness sittings end
   mid-chapter under the shared "this conversation ends after each chapter" line; worth a listen at the
   dry run, as decision 9 itself invites ("the build reviewer may weigh it").

## What I checked, and how

Copied `reading/` and `pg219-images-3.epub` into a scratch directory outside the repo (deleted after),
pointed `sys.path` at it, and ran everything with `python3 -I`, no network, no model, no reader.

**Re-measurement (check 1).** `read_epub` gives 218 paragraphs, 38,312 words, dropped_words 2673 (not
408, required change 1). Headings "I"/"II"/"III" match by exact equality at indices 10, 85, 123 only,
each once. At 300 words/passage, chapter I (paragraphs 11-84) is 14,258 words/50 passages, chapter II
(86-122) 12,053/32, chapter III (124-210) 11,593/37 — all match the spec's intro paragraph exactly. I
built the spec's exact `Rule(headings=("I", cut2, cut3, "II", cut5, "III", cut7), kept=(cut2,cut3,cut5,
cut7), end=<paragraph 211>)` with the real curly-quote cut strings, called `units()` and `passages()`,
and got exactly the spec's table: words 4948/4259/5051/6325/5728/6319/5274 and passages 20/15/15/15/
17/20/17, in that unit order, with unit 7 closing on "...into the heart of an immense darkness." and
unit 1 opening "The Nellie, a cruising yawl..." Each of cut2/cut3/cut5/cut7 matches `startswith` exactly
once across all 218 paragraphs, so "each cut occurring once" holds. Sum of the seven units' words is
37,904; 38,312-37,904=408, which is the number the spec mislabeled as `dropped_words` (see change 1).

**Ceiling argument (check 2).** Verified the stated formula (78,501 + 1,770×(passages-1) + 40,000)
reproduces every worst-case peak in the table exactly (e.g. 20 passages: 78,501+1,770×19+40,000=
152,131); reproduces the Jerusalem-13 check (78,501+17×1,770+34,000=142,591, against measured 144,202,
a 1,611-token gap the spec doesn't hide); and reproduces the Chapter-I-whole projection
(78,501+49×1,770+40,000=205,231). Verified "ten sittings of 15" for the alternative: ceil(50/15)+
ceil(32/15)+ceil(37/15)=4+3+3=10. For decision 7's "six units of 24 to 30 passages have run," I rebuilt
every unit of Equiano, Jerusalem and Mary Prince from their real epubs and already-committed `Book`
rules (`book_units`), mechanically: Equiano units 5 and 6 are 24 and 24 passages, Jerusalem units 7, 10
and 11 are 28, 25 and 30, Mary Prince unit 8 is 24 — matching the spec's list and range exactly. I could
not check the token peaks attributed to those units (124,813-140,932) or to Heart of Darkness's own
projections (46,674-78,501 first-turn range, 144,202 measured peak, 1,770/passage rate): these come
from private reader session files not in this folder, per the task's framing, treated as given data.

**Cuts and spoilers (check 3).** Read the text on both sides of all seven unit boundaries and the frame-
narrator interludes decision 6 names (paragraphs 21, 23, 72, 74, 76, 111, 113), all found at the exact
indices claimed. Each chosen cut is a genuine narrative turn, matching its description: cut2 (the aunt's
farewell into the sea voyage), cut3 ("My first interview with the manager"), cut5 (the fog lifts into
the attack), cut7 (leaving the Inner Station after Kurtz is aboard). The interludes do fall "too early"
(21, 23, within the first third of chapter I) or "too late" (72/74/76 near chapter I's end; 111/113 near
chapter II's end) to give a balanced 2- or 3-way split, as decision 6 claims. The seven labels
("chapter I, part 1 of 3" etc.) and the `READING` sentence are purely structural; neither names any
event, place, or character not already known from the chapter headings themselves.

**Build plan (check 4).** Confirmed `chosen_unit` and `read_book` (group.py) are fully generic over
`key` (reads `books.BOOKS`, `CHOSEN`, `books.BOOKS[key].labels`, `READING[key]`), so the draft's claim
that nothing there needs to change is correct, matching how Mary Prince's own addition needed no changes
there either. Compared the "Build, test-first" section against choosing-3 drafts 3-5 and their build
notes line by line; found the two gaps above (changes 2 and 3). Did not run any reader, call any model,
or touch the network. Scratch directories deleted after use.
