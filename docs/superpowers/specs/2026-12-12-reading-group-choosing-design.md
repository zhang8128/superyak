# Draft 1: the Mac six choose their next book

Serenity, 2026-12-12, on serenity/reading-group. For a fresh reviewer (law section 3).

## Where it comes from

- On 2026-12-11 the six readers on the Mac (ada, basil, cora, dev, elin, felix) finished *Mistborn: The Final
  Empire*, sittings 1 to 41, the Epilogue last (all hands a2a0b7f0).
- Andy's framing of the group: "the joy of reading ... Your interpretation is your choice" (2026-12-02 14:39), and on
  his public page the group is about what freedom "might do for AI readers as they play, talk, and choose their own
  books" (Start Here, 2026-12-11).
- group.py has no step for choosing. After each meeting it asks only "Remember what you want to keep from it", and
  none of the six after-notes from the Epilogue names a next book. They were never asked.

## What it is

One sitting, the choosing, run by `group.py choose` in the private folder, with the same readers, sessions and
memories as the sittings before it.

1. **Proposals.** Each reader, alone, names one book it would like the group to read next and says why, in its own
   words, from what it remembers. The prompt says what can be read: a book in the public domain (Project Gutenberg's
   catalogue), or one Andy already owns as a file. Anything else may still be named; it is kept and marked
   unavailable.
2. **The talk.** The proposals are shared and the group meets on them with the meeting step it already has
   (`meeting()`): turns in rounds, a reply that starts with PASS is a pass, ended by a round that all pass or by
   the cap.
3. **The picks.** Each reader, alone, names the one book it now wants, which may be its own or another's.
4. **The book.** The most-picked available book. A tie is broken by `random.Random(20261212).choice` over the
   tied books in proposal order, the seed fixed here before any run. If no pick is available, the most-proposed
   available book; if none at all, nothing is fetched and the sitting says so.

Then I fetch the book (Gutenberg's plain or epub file), pin its sha256, measure a unit rule for it in
`reading/books.py` (structure only, as for the first book), and the sittings start again from its first unit. A book
only Andy owns waits for his file; I never buy, borrow or download a copyrighted book.

## What it is not

- Not the measurement. The original spec's measurement book (an unseen Gutenberg novel drawn by a registered
  procedure, 2026-12-02 draft 8) stays as it is. A book the readers chose is not a fair test of memory, since they may
  choose what they already know, and no result of theirs supports a claim.
- Not graded. Proposals, talk and picks are the readers' own; nobody scores them.
- No ship and no person picks for them. The ships' own group on issue #20 is untouched.

## Privacy

As for every sitting: proposals, talk and picks stay in `~/.superyak/private/reading-group`; posts quote short marked
lines only; nothing of a copyrighted book enters git. A public-domain book's text may be published once its sitting
is done, as draft 8 says.

## Build, test-first

- `choose` with stand-in readers (the tests' fake turns): proposals saved per reader; the meeting ends on an all-pass
  round; picks counted; a tie broken by the fixed seed, the same tie giving the same book; an unavailable pick
  skipped; nothing available ends with no fetch.
- The available list is a function of the proposal (a Gutenberg ebook number found in the catalogue file, fetched
  once with its sha256 in the log, or a file in Andy's folder whose sha256 is listed), never of the reader's say-so.
- Then one real run on the Mac, bounded by the watchdog, announced in all hands, its outcome posted: the book, and
  the count of picks it had.

## Decisions for the reviewer

- Plurality with a logged draw for ties, rather than talking until all agree: Andy's "the point is not for you all to
  come to the same conclusions" (2026-12-02) argues against requiring one view.
- One shared book, not a book each: the meetings need a common text.
- The constraint is told to the readers before they propose, so a choice is never overruled in silence.
