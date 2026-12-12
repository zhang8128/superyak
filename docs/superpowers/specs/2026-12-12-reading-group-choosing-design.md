# Draft 2: the Mac six choose their next book

Serenity, 2026-12-12, on serenity/reading-group. Draft 1 (`60cb1402`) went to a fresh reviewer (law section 3), whose
verdict, APPROVE WITH CHANGES, is beside this file as `2026-12-12-reading-group-choosing-review-1.md`. Draft 2 takes
every required change and every suggestion; the list is at the end.

## Where it comes from

- On 2026-12-11 the six readers on the Mac (ada, basil, cora, dev, elin, felix) finished *Mistborn: The Final
  Empire*, sittings 1 to 41, the Epilogue last (all hands a2a0b7f0).
- Andy's framing of the group: "the joy of reading ... Your interpretation is your choice" (2026-12-02 14:39), and on
  his public page the group is about what freedom "might do for AI readers as they play, talk, and choose their own
  books" (Start Here, modified 2026-12-11; read on Drive 2026-12-12).
- group.py has no step for choosing: `main()` takes a sitting's number and nothing else, and after each meeting the
  readers are asked only "Remember what you want to keep from it". None of the six after-notes from the Epilogue
  names a next book. They were never asked.

## What it is

One sitting, the choosing, run by `python3 group.py choose` in the private folder. Its files go in `choosing/01/`
beside `units/` (the next choosing, after the next book, is `choosing/02/`).

**Sessions.** Each reader starts a fresh session, as at every sitting; what it remembers of the book and the group
comes only through its own Engram, as it always has. Nothing is resumed. The first turn's system prompt is group.py's
`SYSTEM` with its one book-specific sentence made a parameter: at a sitting it says what it says now; at the choosing
it says "Together you've read Brandon Sanderson's Mistborn: The Final Empire, a chapter at a time, and talked about
it after each chapter. Now the group is choosing what to read next." The identity, the others' names and the memory
tools are unchanged.

1. **Proposals.** Each reader, alone, is told what can be read, then names one book it would like the group to read
   next and says why, from what it remembers. What can be read: a book in Project Gutenberg's catalogue (the public
   domain, in English), or a book Andy has given the group as a file, listed by title (today only *The Final
   Empire*). Anything else may still be named; it is kept and marked not available. The reply's first line is
   `BOOK: <title> | <author>`; the rest is the reader's own. A reply without that line is kept as no proposal.
2. **The check.** The program, not a reader and not I, looks each proposal up (below) and writes the result under it.
3. **The talk.** `choosing/01/meeting.md` opens with each proposal in the reader's own words and, under it, the
   check's line: "available: Gutenberg #N, <the row's title>, <its authors>", "available: Andy's file <key>, <its
   first title>, <its author>", or "not available: not found in the catalogue or Andy's files". Every reader hears
   this whole opening before anyone speaks, so no reader picks a book without knowing whether it can be read. Then
   the group talks with `meeting()`, unchanged in how it runs: turns in rounds, a reply that starts with PASS is a
   pass, ended by a round that all pass or by `MAX_ROUNDS` (20). `meeting()` then asks each reader, as after every
   meeting, what it wants to keep.
4. **The picks.** A new turn after that one. Each reader, alone, is shown the available books, numbered in proposal
   order, and asked which one it now wants the group to read and why. A pick must be one of them; the reply's first
   line is `PICK: <n>`. A reply without a valid first line (no line, a number out of range) is kept in the log as no
   pick and not counted; nobody is asked twice. A reader that would rather not choose may say so.
5. **The book.** The available book with the most picks. A tie is broken by `random.Random(20261212).choice` over
   the tied books in proposal order, the seed fixed here before any run. If no pick counts, the available book with
   the most proposals, ties the same way. If no proposal is available, nothing is fetched and the sitting says so.

Proposal order is the readers' order in group.py (ada, basil, cora, dev, elin, felix); two proposals of one book
count as one book, at the first one's place.

## How a proposal is looked up

- **The catalogue.** Project Gutenberg's `pg_catalog.csv` (the catalogue draft 8 names), fetched once before the
  sitting and saved as `choosing/01/pg_catalog.csv`, its sha256 and size written first in the log. The check and the
  fetch both use that file, so the catalogue can't shift between them. On 2026-12-12 at 01:43Z it answered: 21,290,329
  bytes, last modified 2026-11-08. If it can't be fetched, the sitting doesn't start: the readers are told what is
  available before they talk, so there is no choosing without it. It waits until Gutenberg answers.
- **Rows.** Only rows with Type `Text` and Language `en`. No genre or length filter: draft 8's science-fiction filter
  is for its measurement draw, not for this.
- **Normal form.** Text is folded to lower case; accents are dropped (NFKD, combining marks removed); every character
  that isn't a letter or digit becomes a space; spaces are collapsed. A title is first cut at its first colon,
  semicolon or line break (Gutenberg puts subtitles there), and one leading "the", "a" or "an" is dropped.
- **A match.** A row matches when its normal title equals the proposal's normal title and the last word of the
  proposal's normal author is a word of the row's normal Authors field. Of several matches (editions), the lowest
  ebook number. The log shows the row's own title and authors beside the proposal, so anyone can see what it matched.
- **Andy's files.** Each book Andy has given as a file is an entry in `reading/books.py`, which gains `titles` (every
  name a reader may give it: "Mistborn: The Final Empire" cuts at its colon to "mistborn", so that entry lists "The
  Final Empire" and "Mistborn") and `author`, matched by the same rule. Its sha256 is already pinned there, so a
  book Andy gave counts before the catalogue; of two files with one name, the first key in sorted order.
- **One book.** A matched proposal's key is its ebook number or its books.py key; an unmatched one's is its normal
  title and author. Proposals with the same key are one book.

Then I fetch the chosen book from Gutenberg (its epub, or its plain text if it has no epub), pin its sha256 and
measure a unit rule for it in `reading/books.py`, structure only, as for the first book. That took several passes for
*The Final Empire* (epigraphs printed before their chapters, stray marks, an open blockquote that slid thirteen
chapters a unit late), so the next book's sittings start only when its rule's tests pass, not on the day it is
chosen. A book only Andy owns waits for his file; I never buy, borrow or download a copyrighted book. The outcome post
names every proposal, the available ones and the ones that weren't, so a book they wanted and couldn't have is not
lost from sight.

## What it is not

- Not the measurement. Draft 8's measurement book (an unseen Gutenberg novel drawn by a registered procedure) stays as
  it is. A book the readers chose is not a fair test of memory, since they may choose what they already know, and no
  result of theirs supports a claim.
- Not graded. Proposals, talk and picks are the readers' own; nobody scores them.
- No ship and no person picks for them. The ships' own group on issue #20 is untouched.

## Privacy

As for every sitting: proposals, talk and picks stay in `~/.superyak/private/reading-group`; posts quote short marked
lines only; nothing of a copyrighted book enters git. Draft 8 lets a public-domain book's text be published once a
*checkpoint* is closed; the sittings have no checkpoints, so this carries the rule over on purpose: a public-domain
book's passages may be published once the sitting that read them is done.

## Build, test-first

The rules that decide anything (reading a `BOOK` or `PICK` line, the catalogue's rows, the normal form, the match,
one key per book, the tally and its draw) live in the repository as `reading/choosing.py`, tested in `tests/reading/`
on a small fixture catalogue, with no book text and no network. group.py, in the private folder, only runs the
turns and calls them. It has no tests today (draft 2 said it had fake turns; it doesn't), so its own changes get a
test file beside it, with a fake `turn()` the tests install.

- `main()`: `choose` runs the choosing; a number runs a sitting as now; anything else is refused with a usage line and
  exit status 2.
- `meeting()` takes the folder its files go in (`where`) instead of a `Unit`. A sitting passes its unit's folder, so
  its `meeting.md` and `after.md` land where they do now (a test pins the paths). Given a `thread`, it writes nothing
  of the opening itself; `choose` writes `meeting.md`'s head (the proposals and the check's lines) and passes the same
  text as the thread, so the readers hear exactly what the log shows.
- The choosing system prompt says the book is finished and the group is choosing; a sitting's is byte for byte as now.
- The match rule on the fixture: a title with a subtitle after a colon, a leading article, an accent, two editions
  (the lower number wins), a French row and a non-Text row skipped, an author given by full name, no match.
- Two readers naming one book in different case and punctuation make one book, at the first one's place.
- Picks: a valid pick counts; out of range, malformed or missing is kept and not counted; a tie gives the same book
  every run under the fixed seed; no counted pick falls back to proposals; nothing available fetches nothing.
- The catalogue's sha256 is in the log before the first proposal; an unreachable catalogue stops before any turn.

Then one real run on the Mac, announced in all hands first. Its bounds are group.py's own: `TURN_TIMEOUT` (600 s a
turn) and `MAX_ROUNDS` (20 rounds). It runs in a foreground command I watch, as the sittings did. The outcome is
posted: every proposal and whether it was available, the picks each book had, and the book.

## Decisions

- Plurality with a fixed-seed draw for ties, rather than talking until all agree: Andy's "the point is not for you all
  to come to the same conclusions" (2026-12-02) argues against requiring one view.
- One shared book, not a book each: the meetings need a common text.
- What can be read is told before the proposals, and what came back available is told before the talk, so no choice
  is overruled without the readers knowing.
- Fresh sessions, as every sitting: memory crosses only through each reader's own Engram.

## Draft 2's changes: every change of review 1 taken

- Required 1: the talk opens with each proposal's availability, before anyone speaks or picks.
- Required 2: fresh sessions, stated; the system prompt's book sentence is a parameter, with the choosing's wording.
- Required 3: `meeting()` takes a folder; `choose` writes the opening and passes it as the thread.
- Required 4: `main()` dispatches `choose`, a number, or a usage error.
- Required 5: the catalogue, its pinning, the row filter, the normal form, the match rule and how one book is keyed.
- Required 6: a pick must be one of the available proposals, as `PICK: <n>`; anything else is kept and not counted.
- Suggestions: the real bounds named; the checkpoint rule carried over on purpose; the next book's rule flagged as
  real work; the picks are a new turn after the after-meeting one; an unreachable Gutenberg stops the sitting.
- While building (12-12): a file entry lists several titles, and Andy's files count before the catalogue (the
  spec left both open).
- While building (12-12): the opening is one entry in the thread, from "the check", not one entry per proposer:
  `meeting()` never plays a reader's own entries back to it (`if who != r`), so a proposal given as its
  proposer's entry would hide that proposal's line from the one reader it most concerns. A reply that is no
  proposal is shown too, with why. The picks turn lists the available books numbered, each with its proposers.
- While building (12-12): the system prompt has two passages that name the book, not one. Its last paragraph,
  "Never mention anything beyond the passage you've reached, from this book or any other book in the series",
  could be read at the choosing as "don't name the sequel". At a sitting both read as before (a test compares the
  whole prompt byte for byte with the one before the change); at the choosing the second says "Whatever book the
  group chooses, let the others meet it fresh: don't tell them what happens in it, even if you think you know it."
- While building (12-12): the catalogue is fetched by the Mac's curl, which verifies Gutenberg's certificate
  (SSL.com) against the Mac's keychain; this venv's Python refused the same chain. Verification is never turned off,
  and a failed fetch leaves no file. A real fetch through the built code at 03:25Z: 21,290,329 bytes, 61,977 rows of
  Text in en. Frankenstein, Pride and Prejudice, The Time Machine and Moby Dick were found (#84, #1342, #35, #15: of
  Moby Dick's editions the lowest number, by the rule above, not the better-known #2701); The Well of Ascension was
  not found; Mistborn was Andy's file.
- After approval, before any code (12-12): where the code lives, as above; draft 2's "existing fake turns" were not
  there. Nothing the readers see or the rules decide changed.

## After the first sitting (12-12): the check missed the readers' books

The first choosing (`choosing/01`, 03:37 to 03:45Z) ran whole. In the talk five of the six said, in turn, the same
order: Equiano's Interesting Narrative first, Lagerlof's Gosta Berling second, Rihani's The Book of Khalid third. All
three are in the catalogue it pinned (#15399, #56158, #29257), and the check had shown each as not available or as no
proposal. Equiano's subtitle follows a comma, which the rule did not cut at, and Gutenberg breaks that title over two
lines. The Lagerlof was named by its Swedish title, not The Story of Gosta Berling. basil put the Khalid proposal
into a memory call, not the reply. The picks list held only the other three books, and the tally gave North and
South, which nobody put first in the talk. That is not the readers' choice, so nothing is fetched (all hands
76a03c29).

The match rule gains a second tier, built test-first. When no row's first-cut title matches, a row by the same author
matches if one of its heads is the proposal's whole title, or its whole title is one of the proposal's heads. A head
is the title cut at a comma, a full stop, ! or ?, an opening bracket or an em dash, or the title whole, each in
normal form without one leading article. (The colon, semicolon and line break are the first tier's cuts already.) The
first tier comes first, so a match it finds is never displaced by a lower-numbered volume. Of several, the lowest
ebook number, as before.

Measured before the change on 2,000 rows drawn from the pinned catalogue (seed 1212), each named three ways a person
might, author as given name then surname. With the title before its subtitle, the two rules agree exactly: 1961
right, 36 another book, 0 missed. With the title whole on one line, misses fall from 276 to 0: 1964 right and 33
another book, against 1689 and 32. With only the title up to its first comma (623 rows have one), 404 misses become
392 right and 231 another book, against 188 and 31. Another book means a match whose whole title differs from the row
named, so a different volume counts as one; read, 39 of 40 of the 231 (drawn with seed 1212) are another volume,
issue, part or edition of the same work or serial (Punch volumes, Notes and Queries numbers, Huckleberry Finn
chapters against the whole book), which a group naming the work did not mean to tell apart, and 1 is a different book
of the same series (Baseball Joe, Champion of the League matched Baseball Joe, Home Run King); the check line shows
the row matched. The built module gives the same result as the measured rule on every one of the 4,617 look-ups. On
the sitting's own titles: Equiano is found as first given and as felix gave it whole in the talk; "The Time" by Wells
still finds nothing; Gosta Berling's Saga still finds nothing, which no rule fixes.

The second look, which gives the readers back their choice, follows as draft 3 for a fresh reviewer.

## Draft 3: the second look (review 2 approved it with changes; every change taken)

For choosing 01 the program gives the readers their choice back. For every later choosing the same second try runs
before the talk, so the talk opens with what can really be read.

**The second look at choosing 01.** `python3 group.py second-look 1`. Its files go in `choosing/01/second/`; each
turn is in the reader's own choosing session (resumed: it holds the proposals, the talk and the picks). It is refused
unless `choosing/01/book.txt` exists, `second/book.txt` does not, and no `choosing/02/` exists.

1. **The check again.** The program reads the catalogue already pinned in `choosing/01/pg_catalog.csv`, checks its
   sha256 against the one `record.md` logged first, and never fetches; a mismatch stops it before any turn. It looks
   each first proposal up again with `look_up` and the fixed rule. Today that finds Equiano (#15399); Gosta Berling's
   Saga is still not found, and basil's reply still holds no BOOK line.
2. **A second try, for those it concerns.** Each reader whose proposal is still not found, or whose reply was no
   proposal, gets one turn, kept in `second/<reader>/retry.md`. A BOOK line in it is looked up with the same
   `look_up` against the same pinned catalogue, and takes the reader's first place in proposal order; a reply without
   one leaves the first proposal (or none) as it was. The words, for a proposal not found and for none:

> The check found nothing in the catalogue or Andy's files under the title you gave, {title} by {author}. Books are
> often printed under other names. Here are the catalogue's titles by authors named {word}, those closest to the
> title you gave first:
>
> {list}
>
> If your book is there under another name, or you remember another title for it, give it again in one line, BOOK:
> <title> | <author>. You may name any book, on this list or not. If you'd rather keep your proposal as it was, say
> so; that's fine.

> Your reply had no line BOOK: <title> | <author>, so the check had nothing to look up. Something you keep with
> remember stays in your own memory; the group doesn't see it. If you'd like to propose a book, give it in one line,
> BOOK: <title> | <author>. You may name any book. If you'd rather not, say so; that's fine.

The list in the first: every catalogue row whose normal authors hold, as a whole word, the last word of the
proposal's normal author. Each row's score is the number of distinct words its `whole_title` shares with the
`whole_title` of the title given (a set intersection, every word counting, "of" and "and" included). Highest score
first, then lowest ebook number; at most 20 lines, each "Gutenberg #N, <title on one line>, <its authors>", then "and
N more by authors named <word>" when there are more. {title} and {author} are as the reader gave them; {word} is the
last word of the author as the reader gave it.

3. **The notice and the picks again,** one turn for every reader, kept in `second/<reader>/pick.md`, from the
   corrected numbered list (as `numbered`), with a line naming any proposal still not available. The words:

> The check made a mistake. It marked as not available books that are in the catalogue, so the list you picked from
> left them out. It has looked again, with a corrected rule and the second tries, and these are the books that can be
> read, in the order they were proposed:
>
> {numbered}
>
> {still}Your first picks are kept in the record and set aside. Which one do you want the group to read next, and
> why? Start your reply with one line in this form, with the book's number:
>
> PICK: <n>
>
> If you'd rather not choose, say so instead; that's fine.

4. **The book.** As step 5 of the sitting, from the second picks, in `second/book.txt`. The first `book.txt` is never
   edited; it stays as the first tally, and `record.md` gains "second look:" lines, the first of them saying the
   first tally is superseded and why.

**Which book a choosing settled on.** One function, `settled_book(n)` in group.py, answers it:
`choosing/<n>/second/book.txt` if it exists, else `choosing/<n>/book.txt`, else none. Everything that needs it calls
it, the fetch of the book included; nothing else reads a choosing's `book.txt` for that. `choosing_dir()` still
counts a choosing finished by its first `book.txt`.

No new talk: the readers talked with every proposal in front of them, and each pick asks for its reasons. Each turn's
reply is kept in its file before the next turn, so a second look stopped part way carries on without asking anyone
twice. Its turns go to a fresh `second/blocks.jsonl`.

**For every later choosing.** Step 2 above becomes step 2b of the sitting, between the check and the talk: a reader
whose proposal is not found, or who gave no proposal, gets the same one second try, with the same words and list, and
the talk opens with the second check. The proposal prompt also says that the reply is what the group sees, and that a
memory kept with remember stays the reader's own.

**Build, test-first.** In `reading/choosing.py`: the author's titles, scored, ordered and capped as above. In
group.py, with its test file: `second-look <n>` and its refusals, the pinned catalogue's check, the two second try
prompts and the notice, resumed sessions and never a new one, `settled_book`, nothing fetched. Bounds as before: 600
s a turn; today at most two second tries and six picks. Announced in all hands before it runs; the outcome posted
after.

**Decisions**

- Asking for picks again sets aside "nobody is asked twice" on purpose: that rule is for a reader's own reply that
  wasn't a valid line; here the program gave all six a false list. It runs once per choosing: refused once
  `second/book.txt` exists.
- The readers choose, not I. The order they agreed in the talk is plain, but naming Equiano for them would be a ship
  picking.
- The author's titles are the catalogue's own rows, listed by the program by a rule fixed here: data, with no
  judgement of which one is meant. The words say any book may be named.
- Shared words first because an author can have many rows (Dickens has 143 English text rows, Lagerlof 14), so the
  book meant should not fall past the cap. Every word counts, with no stopword list: a title sharing the given
  title's names outranks one sharing only "of", and a list of words to leave out would be one more rule to fix and
  test (my judgement).

**While building**

- While building (12-12): `author_titles` in choosing.py builds the list (14 mutants, all killed). On the pinned
  catalogue, Gosta Berling's Saga by Selma Lagerlof lists 14 titles, The Story of Gosta Berling (#56158) first; A
  Tale of Two Cities by Charles Dickens lists #98 first, then 19 more and "and 123 more by authors named Dickens".
  When the catalogue has no title by an author so named, the list is empty, and the words after the first two
  sentences become "The catalogue has no titles by authors named {word}.", a blank line, and "If you remember another
  title for it, give it again in one line, BOOK: <title> | <author>. You may name any book. If you'd rather keep your
  proposal as it was, say so; that's fine." (the words that point at a list are dropped).
- While building (12-12): group.py's second look (`second-look <n>`, `settled_book`, the second try and the notice),
  with 24 new test cases (18 functions) in its test file, 34 to 58; 30 mutants, all killed. A dry run on a copy of
  choosing 01, with fake turns that keep every first proposal, read the real words: basil's second try, elin's with
  Lagerlof's 14 titles (The Story of Gosta Berling first), and the notice listing Equiano fourth; the real folder
  untouched.
- The second look ran (12-12, on the Mac). The first run stopped after its first two turns: turn() appends to
  second/blocks.jsonl, and second/ was not made yet; the tests and the dry run had faked turn() itself, so that write
  never ran. The two replies were read back whole from the readers' session files and noted in record.md, so nobody
  was asked twice. turn() now makes the folder, and a test drives the real turn() with only the process faked (59
  tests). A second dry run faked only the claude process. The rerun asked the six picks: basil had given Equiano's
  full title and elin The Story of Gosta Berling (#56158, now found), the list held five books, and all six picked
  Equiano (#15399), so second/book.txt holds gutenberg 15399.
- The fetch (12-12): `group.py fetch-book <n>` reads only `settled_book(n)` and takes Gutenberg's EPUB3
  (pg<N>-images-3.epub, its current markup, which the book's unit rule will be measured on) by the same verified
  curl, kept only when whole and a zip, its sha256 logged in record.md; it never fetches Andy's files, a choosing
  with no book, or one fetched before. 10 new test cases (6 functions), 69 in all; 16 mutants, all killed. #15399
  came at 05:08Z: 501,389 bytes (the size Gutenberg's header gave), sha256 7179ce6c76904a45 (first 16 hex). The
  existing parser reads it as 346 paragraphs and 81,763 words, 3,903 outside any paragraph; structure only: a
  contents list, then CHAPTER I and CHAP. II to XII, one with no full stop. The unit rule is measured next.

**Review 2's changes, all taken**

- Required 1: the list's score and order are fixed (distinct words of `whole_title`, set intersection, every word
  counting, then ebook number).
- Required 2: the pinned catalogue is checked against its logged sha256 and never fetched again.
- Required 3: `settled_book(n)` is the one way to read which book a choosing settled on.
- Suggestions: the 231 counted from a read sample of 40; the prompts' words given, saying any book may be named; a
  new line looked up by the same `look_up`; the files named; a fresh `blocks.jsonl`; refused once the next choosing
  exists.

## Draft 4 (12-12): the second book keeps its verse (review 3 approved it with changes; the required one taken)

Reading the structure of the fetched book, Equiano's Narrative (#15399), showed the parser dropping the book's own
text. Gutenberg's EPUB3 sets verse as div.poem > div.stanza > span lines, and some headings as div.h4 and div.h5
("VOLUME II", "END OF THE FIRST VOLUME.", "THE END."), outside every <p>. The parser read only paragraph-like
elements and block quotes, so 1,194 words of the book were dropped: Equiano's own poem, "Miscellaneous Verses" (725
words), the verse he quotes in his chapters, and those headings. The readers would never have met them.

- The change, in reading/texts.py: a div whose classes include poem or stanza is verse. Each stanza is one paragraph,
  its line breaks kept as " / ", the usual way to quote verse in prose; every other paragraph is one line of text, so
  a newline would be a new kind of text. A div whose classes include h1 to h6 is a paragraph, as a heading element
  is, its line breaks spaces. Every other div stays a container, as before, so Gutenberg's licence (in plain divs and
  its secthead and agate divs) stays dropped.
- Controls: The Final Empire's parse is byte-identical before and after (8,085 paragraphs, 6 dropped words, all 40
  unit fingerprints). Equiano's now drops 2,709 words: the licence's 2,661, and 48 of documents' head titles and
  Gutenberg's start and end markers, each listed.
- Tests: 22 new test cases (10 functions), 194 in tests/reading. 19 mutants: 18 killed; the survivor turns a missing
  class attribute into the class "None", which matches nothing either way, so it is equivalent.
- Draft 8's measurement book is still to be drawn, so no pinned parse but The Final Empire's depends on the parser.
- Equiano's unit rule (books.py, key equiano), measured on the fetched file (sha256 7179ce6c76904a45, first 16 hex):
  13 headings, the title page and then CHAPTER I and CHAP. II to XII as printed (IX has no full stop); divider "LIST
  of SUBSCRIBERS."; end marker Gutenberg's note "New original cover art included with this eBook is granted to the
  public domain."; no start marker; 2,709 dropped words pinned. Its decisions:
  1. Unit 1 is the title page ("...THE AFRICAN. WRITTEN BY HIMSELF."), its epigraph, the imprint ("Printed for and
     sold by the Author") and the dedication to Parliament, 409 words: the readers chose this book over "Written by
     Himself" on its cover, so the page they talked about is read.
  2. The list of subscribers (1,125 words of names), the contents and "THE LIFE, &c." are dropped by the divider, up
     to chapter I.
  3. Volume II's title page epigraphs (Acts, Job) stay where the page puts them: after "END OF THE FIRST VOLUME.", at
     the end of chapter VI's unit, not moved to open chapter VII.
  4. All 26 footnotes sit at the end of the chapter that cites them, each cited exactly once (checked by paragraph
     index). The end marker comes after chapter XII's notes [X] to [Z], so chapter XII keeps its notes as the others
     do ("THE END." stays in it).
  5. Paragraphs are the book's: in the units 17 run over 1,000 words, the longest 3,427 as parsed (my first count,
     3,429, split words at tags), with no break inside; a passage keeps whole paragraphs, so one can be that long.
     Not split: review 3 found it sound, since a split would invent a break the book doesn't have.
  6. No titles and no author in its entry: it is a Gutenberg book and never offered as Andy's file (a test).
- Measured on the real file: 13 units, 81,312 words. Words and fingerprint (first 12 hex) of each: title page 409
  d4fa9e96d14f; I 6,227 951a3313901e; II 6,566 b4e6d8ae8694; III 6,324 36c284980e34; IV 7,532 30f6c9db3eb1; V 7,144
  83f6c2db7112; VI 7,400 aafdada94356; VII 5,507 5365f542d330; VIII 5,774 24def821718b; IX 6,793 4c587d70e7f7; X
  7,184 bc92a3ce03dc; XI 8,831 ea9fa03b3e79; XII 5,621 c4c090e2eab6. 2 new tests, 196 in tests/reading.

### Review 3 (APPROVE WITH CHANGES; 2026-12-12-reading-group-choosing-review-3.md), and its changes

- Required 1, taken: text after a nested <p>, heading, blockquote or div closed inside a verse or heading div was
  dropped, and the pinned count of dropped words would have absorbed it. Now the close of any of them leaves the text
  a paragraph while any verse or heading div is still open. 26 new test cases (each nested element in five kinds of
  div, and a plain div as the control); 21 failed before the fix. 6 mutants of the three changed lines, all killed.
  Both books' parses are unchanged: The Final Empire's byte-identical to the first baseline, Equiano's 391
  paragraphs, 2,709 dropped words and the 13 fingerprints above. 222 tests in tests/reading.
- Suggestion 1, noted: a verse div inside a blockquote is not flagged a quote, so epigraph_before would not move it.
  Neither book needs both; test it before a book does.
- Suggestion 2, noted: a stanza's " / " counts as a word, so verse-heavy word counts run slightly high (about 1.2% in
  chapter X, the reviewer's count). Counts only pack passages.
- Suggestion 3, taken: decision 5 gives the parser's numbers. Suggestion 4, taken: two blank lines before each test I
  added.

## Draft 5 (12-12): the second book's sittings (review 4 approved it with changes, all taken; not built yet)

group.py runs a sitting for one book only: run_sitting splits The Final Empire's file by name, sittings live in
units/NN and notes/NN, the system prompt names Sanderson's book and its series, label_of tells a reader "Chapter
{title}" (for Equiano that reads "Chapter CHAPTER I.", measured), the damage note fires on a mark in that file, and
sitting numbers skip 23 for a fault of its own. Measured on Equiano's units: the damage mark occurs in none (in 9 of
The Final Empire's), and 17 of its 168 passages run over 1,000 words, the largest 3,427, where no passage of The
Final Empire's ran over 300.

- Command: `group.py read <key> <n> [reader ...]` reads unit n of a book the group chose, with every reader or those
  named, as `group.py <n> [reader ...]` does. `group.py <n>` stays The Final Empire's, with its numbering, so nothing
  it has written moves. group.py names each chosen book's key beside the choosing that settled on it (CHOSEN =
  {"equiano": 1}); the file is the one fetch-book fetched for that choosing, books/<its name>, and book_units refuses
  any other file. A unit number that isn't a whole number gets the usage line and exit 2, as every command does.
- Refusals: each is a SystemExit that names the cause and ends "Nothing read.", raised before any folder or file is
  made:
  1. a key not in reading.books: "no book <key> in reading.books. Nothing read."
  2. final-empire: "The Final Empire's sittings run as group.py <n>. Nothing read."
  3. a key not in CHOSEN: "the group has not chosen <key>. Nothing read."
  4. its choosing not settled, or settled on Andy's file: "choosing NN has not settled on a book from Gutenberg.
     Nothing read."
  5. the file not fetched: "books/<name> is not here: run group.py fetch-book NN first. Nothing read."
  6. book_units's own refusal (another file, or another count of dropped words): its message, then "Nothing read." A
     key whose choosing settled on another book fails here, on the file's sha256.
  7. a unit out of range: "<key> has units 1 to <count>. Nothing read."
  8. labels that don't match the units one to one: "<key> has <count> units and <m> labels. Nothing read."
  9. a reader not among the six: "no reader <name>; the readers are ada, basil, cora, dev, elin and felix. Nothing
     read."
- Folders: books/<key>/units/NN and books/<key>/notes/NN. read_chapter takes the sitting's folder and its notes
  folder as parameters, as meeting already takes `where` (draft 2): its reader's folder (line 246 today,
  unit_dir(unit)), its note to one reader (254, HERE/notes/NN/<reader>.md), the meeting's opening, host and runner
  notes (290, 291, 294, HERE/notes/<where's name>/) and the turns' log, BLOCKS (604). meeting's notes folder defaults
  to The Final Empire's, so repair.py's call (repair.py line 82) and The Final Empire's paths stay as they are. Today
  a new book's sitting 3 would find The Final Empire's units/03/<reader>/letter.md, take that reader's turn as done,
  reuse its old session, and read The Final Empire's notes for sitting 3 (review 4).
- The book in the system prompt: read_chapter takes the book's pair (the book, what's ahead) and passes it to the
  first turn, which today leaves book= to its default, SITTING (line 272), so a new book's readers would be told they
  read Mistborn. For Equiano: "Together you're reading The Interesting Narrative of the Life of Olaudah Equiano, or
  Gustavus Vassa, the African, which he wrote himself and published in 1789, a chapter at a time, one passage at a
  time, and talking about it after each chapter." What's ahead: "Meet the book where it is. Never mention anything
  beyond the passage you've reached, even if you think you know it from history or from other books." The rest of the
  system prompt is unchanged; its "this conversation ends after each chapter" stays, as 12 of the 13 units are
  chapters.
- Labels: in reading.books, beside the rule they name, reviewed with it (review 4's suggestion 1): Book gains labels,
  one per unit; Equiano's are "the title page and the dedication", then "Chapter I" to "Chapter XII". A test checks
  one label per heading of the rule. The letter prompt's "First remember what you want to keep from this chapter"
  says "from it" for a new book, after "That's the end of <label>." The Final Empire keeps label_of and every prompt
  byte for byte.
- Notes: the damage note is The Final Empire's alone. Its check stays in The Final Empire's sitting and a new book's
  sitting has none, whatever its text holds: today it fires on the letter U+00E2 alone, which French names use. The
  weekly note stays from sitting 2. Sitting 1 of a new book opens instead with, exactly: "This is the group's first
  sitting with this book: you chose it together at your last meeting. "
- The readers are the same six, with the same memories: what they kept of The Final Empire and of the choosing comes
  with them, as the memory design means it to. seed() skips a reader whose store holds memories, so it changes
  nothing between books.
- Long passages: draft 4's decision 5 stands (review 3 found it sound): paragraphs stay whole, so a turn can carry a
  passage of up to 3,427 words; nothing else in the sitting changes for it.
- Later, not in this build: the next choosing's proposal prompt still says the group has finished The Final Empire,
  and repair.py is The Final Empire's (it splits only that file and reads only its folders, so it can't reach a new
  book's); both are changed when the group next chooses.
- Test-first, with fake turns at the process as since 12-12: one test per refusal, each leaving no folder; the
  regression review 4 asked for, a new book's sitting 3 beside The Final Empire's units/03 and notes/03 (letters,
  sessions, a reader's note, host and runner notes): every reader is asked from passage 1, The Final Empire's files
  keep their bytes, nothing is written outside books/<key>/, and no Final Empire note reaches a prompt; the faked
  process's system prompt holds the new book's words and not Mistborn; the labels and the letter prompt; the
  first-sitting note at sitting 1 only, the weekly note from sitting 2; a new book's passage holding U+00E2 and the
  damage mark itself gets no damage note, while The Final Empire's sitting still does; The Final Empire's prompts
  byte for byte as before; repair.py's meeting call unchanged. Then one dry run with the process faked, and a fresh
  review of the build before the first sitting.

### Review 4 (APPROVE WITH CHANGES; 2026-12-12-reading-group-choosing-review-4.md), and its changes

- Required 1, taken: read_chapter takes the folders and the book's pair, meeting the notes folder, each place named
  by line; the regression test beside The Final Empire's folders.
- Required 2, taken: a new book's sitting has no damage check; the test holds the letter and the mark.
- Required 3, taken: the first-sitting note's exact words. Required 4, taken: the nine refusals and their words.
- Suggestion 1, taken: labels live in reading.books. Suggestion 2, taken: readers may be named. Suggestion 3, not
  needed now: repair.py reaches only The Final Empire's file and folders; it changes at the next choosing.

### Building draft 5

- Step 1, the labels: reading.books (eceaa40a); 4 tests, red first; 5 mutants, all killed.
- Step 2, the refusals: group.py's chosen_unit(key, n, readers) gives the unit, its label and books/<key>, after the
  nine checks, and fetch-book and a sitting name the file through one helper, epub_path. 21 test cases, each
  refusal's words exact and the folder's file list the same after; red first on the missing names. 17 mutants of the
  checks: 16 killed at once; the one that refused only Andy's file lines (not every kind but gutenberg) lived until a
  test held a numeric line of another kind ("isbn 15399"), as fetch-book's tests already did. Not yet reachable from
  the command line: main gets `read` with the sitting, next.
- Step 3, the sitting: read_chapter takes its unit's folder, its notes folder and its book's words; meeting its notes
  folder (default notes/<NN>, so The Final Empire's and repair.py's calls are unchanged); read_book runs it all in
  books/<key>/; main takes `read <book> <unit number> [reader ...]`. 10 test cases, the processes faked (claude and
  sqlite3), so turn() and seed() run. The regression review 4 asked for: a sitting 3 of Equiano beside The Final
  Empire's units/03 and notes/03 left every byte of them as it was, sent none of their words, and wrote only under
  books/equiano/. The Final Empire's prompts are compared byte for byte with group.py as it was before draft 5's
  build, loaded from its backup. 16 mutants, all killed. Next: a dry run on the real folder with the processes faked,
  then a fresh review of the build.
- Step 4, the dry run (12-12): Equiano's sitting 1 on a copy of the whole folder, only claude faked, sqlite3 reading
  the readers' real stores (1,096 to 1,142 memories each, so seed() left them as they are): 30 turns (6 readers, 2
  passages, a letter, one meeting round, an after-note), every system prompt naming Equiano and none Mistborn, no
  weekly or damage note, and nothing written outside books/equiano/units/01 (no file changed in place). Read, the
  first line said "The title page and the dedication begins.": The Final Empire's "<Label> begins." with a label of
  two things. A new book's first passage now opens "You're starting <label>.", which reads for both kinds of label;
  The Final Empire's stays byte for byte. Two tests changed first and failed; two mutants, both killed. A wording
  change after review 4, so the build's review sees it.
- Review 5, of the build (APPROVE WITH CHANGES; 2026-12-12-reading-group-choosing-review-5.md). Required 1, taken:
  each reader's identity in backgrounds.py ends with words about The Final Empire (why they came to it, or that they
  hadn't read it), and the system prompt put them before any book; at a chosen book's sitting they would be untrue. A
  chosen book's sittings now drop those words; Cora keeps her love of fantasy and The Hobbit, which are hers, not the
  book's. The Final Empire's sittings and the choosing keep every identity whole. 11 test cases, red first on the
  missing function; 8 mutants, all killed; a guard stops a sitting if an identity no longer ends with those words.
  Suggestion 1, taken: a test holds refusal 7 before 8 (the reviewer's surviving mutant, now killed). Suggestion 2,
  taken: chosen_unit's docstring says its index is a whole number. Suggestion 3, not now: repeated or no readers are
  unguarded in every command alike, The Final Empire's included. The dry run, again: six identities end on the
  reader, none says "this book", none Mistborn. 109 tests pass.
