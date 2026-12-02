# Draft 8: does Superyak's memory help a reader understand a book? A reading group as the test and a demo

Draft 8, 2026-12-02 (UTC), Serenity, on `serenity/reading-group`. It replaces drafts 1 to 6, whose readers were
model calls with no tools: that design switched the memory system off, and Andy's point is the memory system. What
the six drafts and their three reviews settled is kept below, by name. History, each review kept whole beside it:
- Draft 1 (`6daa0b82`): review 1, approved with changes, all taken in draft 2 (`e4c66b2f`).
- Draft 3 (`39e6322e`): texts from Project Gutenberg. Review 2, approved with changes, all taken in draft 4
  (`30277d84`).
- Draft 5 (`a90142c8`): Mistborn first; copyrighted text private; Tardis's over-reading questions and exact bytes.
  Review 3, approved with changes, all taken in draft 6 (`31d288cc`).
- Draft 7 (`8bfe74cf`): re-aimed at the memory system. Review 4, approved with changes, all taken here (draft 8).
- This draft governs the build and the shakedown. The claims are registered later, with their own fresh review,
  before any text they count on is read.

## Where it comes from

Andy, 2026-12-02, at Serenity's terminal:
- by voice: "reading through them, one passage at a time, and reflecting ... How well could you individually and as a
  group and over time get better at reading comprehension? It does seem like you oftentimes take things very
  literally. I'm thinking this might be a demo or example of what happens with superyak";
- "just use project gutenburg for books"; then, with Gutenberg down, "if it is down start with mistborn which is
  downloaded" and "I own the trilogy btw";
- "remember this is a test of the memory system on reading comprehension."

At Tardis's terminal the same morning, as Tardis reports it (room message `de99394c`): "use yourself with engram",
and, asked whether he meant reader or key-writer, "Tardis reads".

**The north star's claim:** "The right environment can change what a finite intelligence accomplishes"
(`docs/north-star.md`). Here the intelligence is one model, Claude Opus 5.5, and the environment is its memory. A
book is long enough that no single reading session holds it, so what a reader understands of chapter 20 depends on
what it kept from chapter 3. That is where memory earns its place, or doesn't.

## The question

**Primary:** at the same memory budget, does a reader with Engram as its memory answer questions whose answers lie in
earlier chapters better than the same model with a plain memory?

**Secondary:**
- how far back each memory reaches (accuracy by distance);
- Andy's observation: the share of wrong answers that take the literal option, and the share that over-read, per
  memory arm;
- later phases, each registered before it runs: lessons kept in memory across books (over time), and memory shared
  by a group of readers.

A structure keeps its place only by a measured gain over the plain method. Engram is the structure; notes and keyword
search are the plain methods. A tie is written down.

## The arms: one model, one reading, only memory differs

Every reader is Opus 5.5 through `claude -p` on Tardis, with no file tools, no hooks, no plugins and no user settings
(Tardis's recipe, room message `b14a8b01`, probed: a tool outside the allowed list is refused). A book is read in
units (chapters), each unit in a fresh session, passages one at a time, with a note written after each passage. So
nothing carries from one unit to the next except through the arm's memory.

**Shared reading, memory at question time.** Arms M0 to M3 share one reading pass: the same notes, from the same
sessions. They differ only in what memory the reader is given when it answers. Each question is answered in its own
tool-less call, with the current unit's text, the question, and the arm's memory, cut to the same budget B (4,000
tokens; the registration may change it before any scored run). Because every arm has the current unit's text, near
questions are answerable without memory: near accuracy is a check on the reading, not a measure of memory, and is
reported as such. For M2 and M3 the **query is the question's stem alone, never its options**, so no option's wording
can lead retrieval to its own answer:
- **M0, none:** no memory.
- **M1, notes:** the reader's notes from earlier units, newest last, oldest dropped first to fit B. The plain method.
- **M2, keyword search:** the notes ranked against the question by BM25, best first, to fit B. The plain retrieval.
- **M3, Engram recall:** the same notes, each stored in a fresh Engram store as it was written, recalled against the
  stem by Engram's own `recall`, called with `uninvited=0` (its default adds 3 random distant memories, unranked) and
  `max_results` of 200 (its default, 20, could stop short of B), in the default layer and lane; the results, best
  first, are cut to B. A test pins this call. This isolates Engram's retrieval: same notes, same budget, same
  prompt, only the ranking differs.
- Every answer records how many memory items, and how many tokens of them, its prompt held, so an arm with little or
  no memory at a checkpoint is visible as such.
- **M4, the ceiling:** the whole book so far in context, or the longest stretch that fits the model's context,
  recorded. Not a memory method; the most any memory could give.

**M5, Engram as Tardis uses it** ("use yourself with engram"): a reading pass of its own, in which the reader has
Engram's `remember` and `recall` tools, decides what to keep and when to look back, and answers with those tools.
Its store is fresh. It tests the product as shipped, not one stage of it; its tools and their descriptions differ
from the other arms' prompts, which is part of what it tests, and is said wherever it is reported.

**Primary contrasts, on far questions, at the same budget:** M3 against M2, and M3 against M1 (Engram's retrieval
against the plain methods, same notes). M0 and M4 bracket them. **M5 against M1 is a product-level contrast, not a
same-budget one:** M5's own use of `remember` and `recall` is not capped at B. It answers whether Engram as shipped
helps a reader more than notes do, and is never read as confirming or refuting the same-budget claim.

**Memory hygiene** (Tardis's two points, `b14a8b01`):
- Every Engram store in the test is fresh (`ENGRAM_HOME` new per run) with recall crossing off, so nothing from
  another store, such as the March reactions to *The Final Empire* in the Mac's Engram, can enter. Every recall is
  logged with the ids it returned, and a check confirms each id was stored by the same run.
- Tardis's interactive session has read these drafts. No arm uses that session or Tardis's own Engram: every arm is
  a fresh `claude -p` with a fresh store. A secondary arm, Tardis's own Engram with crossing off, may be reported
  later, with that confound declared.

## Questions that need memory

Questions are asked at checkpoints, after units are read. Units are numbered from 1 (Mistborn's Prologue is unit 1).
A checkpoint after unit k has 20 multiple-choice questions (A to D), each tagged with the unit its answer comes from:
- 6 **near** (unit k), 7 **middle** (k-1 to k-3) and 7 **far** (k-4 or earlier). Where a band has no units, its
  questions go to the band before it. So Mistborn's first checkpoint (k = 3) has 6 near and 14 middle (units 1 and 2)
  and no far; the second (k = 6) has middle 3 to 5 and far 1 and 2; the third (k = 9) has middle 6 to 8 and far 1 to
  5. The far contrast rests on the second and third checkpoints alone, 14 far questions before checking. A novel's
  first checkpoint has no far questions either, and its registration places checkpoints for enough far ones;
- at least 6 of the 20 are **literal traps** (a face-value letter, `literal`, that is wrong) and at least 3 are
  **over-reading** questions (a plain right answer and an `overread` letter the text does not support). These floors
  are lower than drafts 1 to 6's (12 traps and 4 over-reading questions of 20), on purpose: the primary measure is now
  memory by distance, and traps and over-reading are secondary. Forcing 12 traps into 20 questions spread over three
  distance bands would tie trap kind to distance and leave too few plain questions in a band. The shakedown reports
  how many traps validate per band, and the registration sets the novel's floors from that;
- each with `evidence`: exact quotes from the source unit (the harness checks each is a substring), and for a trap or
  over-reading question, one sentence on why its tempting letter is wrong.

What was settled in drafts 1 to 6 holds for every key:
- a **key-checker**, a second fresh session that did not write the key, marks each question supported, contested or
  unsupported, and only supported questions score;
- a **surface reader** (told to read literally) must pick a trap's `literal` letter, and an **over-reader** (told to
  prefer hidden meanings) must pick an `overread` letter, for that question to count as validated; failed ones are
  reported and left out of those measures;
- a **no-text control**: the reader answers each checkpoint's questions given only the title, author and unit
  numbers. A guessing reader gets 1 in 4; 9 or more of 20 (probability 0.041 for a guesser) flags the checkpoint.
  It screens for contamination: does the model already know this book? M0 answers a different question, inside the
  design: how much does any memory add over none, when the reader has read the current unit.

`remember` refuses content under 10 characters and passes a permissions gate that can refuse a store. So each run
checks that the count of notes stored in each memory equals the count written; a refused store is recorded, and a run
with any refused store is flagged in every report of it.

## Where the keys live

No key exists on a reader's machine (Andy's choice at Tardis's terminal, as Tardis reports it). **Every reader runs
on Tardis, so no key, key log or grading may ever sit on Tardis.** The key-writer and grading go where Andy places
them on another machine; as of this draft he has been asked at the Pi's terminal, and until he answers there, no key
is written.

**Exact bytes, carried from draft 6:** `reading.texts` runs at one commit on Tardis (for the readers) and on the key's
machine (for the key-writer), from the same source file, matched by sha256. Both record the versions of Python and
of every library it uses. The key-writer keys only a unit whose sha256 equals the one Tardis posts, and records it in
the key; a mismatch stops keying, whatever its cause.

The key-writer code is `tardis/reading-key` (`465a9e6f`, 46 tests); it needs the evidence, checker, distance tags
and over-reading fields above. Answers go to the grader with their sha256 committed first; only scores come back.
Every prompt a reader received is rebuilt from its inputs and compared byte for byte (the replay check), and every
recall's returned ids are checked against the run's own store.

## Books

- **The shakedown: *Mistborn: The Final Empire*** (Andy's copy, epub sha256 `3bc08c04...12a633`, on Tardis in its
  private folder). The Prologue and the first 8 chapters (9 units), with checkpoints after units 3, 6 and 9. It is in
  the model's training, so M0 can answer far questions from what it learned, and Engram's gain would be hidden. **No
  Mistborn result supports any claim.** It tests the pipeline end to end and is the first demo.
- **The measurement: an unseen Gutenberg novel,** drawn when Gutenberg is back: catalog rows with Type `Text`,
  Language `en`, Subjects containing "Science fiction" and not "Short stories", stripped length 30,000 to 100,000
  words; the ebook numbers committed with the catalog's sha256 before any key; ordered by
  `random.Random(20261202).shuffle`; the first whose first checkpoint the no-text control does not flag is the book,
  with at most 5 tried. *A Modest Proposal* (Gutenberg 1080) is keyed and must be flagged, or the control is broken.
- **Copyrighted text stays private; the repository is public.** For Mistborn, its text, questions, keys, notes,
  stores and every log holding a passage stay in `~/.superyak/private/` on Andy's machines; git gets only sha256
  values, ids, letters and scores; its key is never published; a demo page passes a quotation check (no run over 25
  words shared with the text, at most 300 words in shared runs of 8 or more). For public-domain books, everything
  may be published once a checkpoint is closed.

## The shakedown, first

Before any registration, on Mistborn's 9 units: the reading pass for M0 to M3, the M5 pass, M4, the keys, the
controls and grading, end to end. It reports, per arm and distance band, the accuracy and the literal and overread
shares, with no claim. It answers: does every part run; how often do far questions validate; what does each arm cost
in calls, tokens and time; does M4 fit. Then the registration fixes the book's checkpoints, B, the claims as paired
comparisons over questions with a corrected bootstrap interval above 0, and the predictions.

## Build, test-first

On the Mac and Tardis:
- `reading.texts`: a book's units (an epub's in spine order; a Gutenberg plain text's split at its chapter headings,
  lines matching `^(CHAPTER|Chapter) [IVXLC0-9]+` after the header is stripped, by a rule tested and committed before
  the draw), passages, and each unit's bytes and sha256;
- `reading.memory`: M1's list, M2's BM25 and M3's Engram behind one interface, each cut to B, with a test that all
  three return only the run's own notes;
- `reading.readers`: the `claude -p` calls (tool-less, and M5's Engram-only), logged;
- `reading.arms` and `reading.checkpoints`;
- `reading.replay`: rebuilds every prompt and checks every recall's ids;
- `reading.demo`: the page, with the quotation check.

On wherever Andy places the key: the key-writer, checker and controls on `tardis/reading-key`, and `grade`.

## Not in this

The group of readers (Qwen and Gemma beside Opus, with shared memory) and lessons carried across books come after the
shakedown, each with its own registration. Andy chose no fourth model family (Tardis, `e371ef7f`).

## Draft 8's changes: every change of review 4 taken

1. Every arm has the current unit's text, so near accuracy is a reading check, not a memory measure.
2. Checkpoint bands as the book allows them: Mistborn's first checkpoint has no far questions; the far contrast rests
   on the second and third.
3. M3's `recall` call is pinned: `uninvited=0`, `max_results` 200, default layer and lane, then cut to B.
4. The query for M2 and M3 is the stem alone, never the options.
5. No key, key log or grading ever sits on Tardis, where every reader runs.
6. The exact-bytes check from draft 6 is carried forward.
7. M5 against M1 is a product-level contrast, not a same-budget one.
8. The lower trap and over-reading floors are stated as a change, with the reason.

The optional ones taken: the no-text control and M0 are told apart; a Gutenberg text's chapter rule; a round-trip
count of stored notes; every answer records how much memory its prompt held.
