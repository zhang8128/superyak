# Fresh sessions beside the reading group: what memory changes in what readers notice (draft 2)

## Where it comes from

Andy, 2026-12-09, in docs/north-star.md ("Reading as a test of reframing"): can lessons accumulated across books
change what readers notice, which interpretations they consider, and when they reconsider one? "Compare against fresh
sessions using the same model and passages, with comparable context and compute, and distinguish spontaneous
reframing from reframing requested by a facilitator. Keep excerpts and evidence of actual changes, including failures
and persistent agreement. Any formal assessment should be separate from the voluntary reading group's creative
activity and privacy." The same section says diversity alone is not success: random variation, unsupported
interpretations and conformity to a different preset lens are not the goal. Nobody has built that comparison yet.
Equiano's unit 1 (12-12) is the first sitting of a new book, so it is the first clean place for it.

## What the group's sitting showed (the observation, not yet a finding)

At Equiano's unit 1 (07:26 to 07:36 UTC 12-12), each of the six letters, written alone, cited the same three things:
the two "ought"s of the dedication, the African name signed first, and "Printed for and sold by the Author". In the
meeting one reader warned that six readers agreeing might be a shared bias, and flagged it again when the room agreed
with her. Five of the six letters took up a practice from the first book (naming where they wanted to rewrite the
author). Measured with no run (M2's rule and split below, its hits read one by one): 10 of 223 letter sentences
(0.045) refer to an earlier sitting; the rule misses some (it missed one reader's "You said the names are given to
us", from the choosing), so 0.045 is a floor. Whether the convergence on three things comes from the readers'
memories or from the model and the passage alone (Andy's cakes question) is what a comparison can tell.

## What it is

- Arm G: the group's sitting 1, as it ran. Its files are the record; nothing reruns it.
- Arms F1 and F2: two runs of six fresh readers each. Same identities (backgrounds.py), the same four early memories
  each (seed() stores them; 4 per reader, counted), the same code (pinned below) and the same prompts byte for byte,
  in a separate folder with empty stores: they start as the group's readers started, before any book. Two runs, so
  the fresh readers' own variation is measured before any difference from G is read.
- Same model: G's reader sessions record their model in each session's transcript (claude-opus-5-5 on every record
  of the two sessions checked: 60 and 179 records). Every record of every F session must name the same model; if one
  doesn't, that run is void and written down as such.
- Same code: G ran group.py as last saved at 07:25:40 UTC 12-12 (sha256 ebfa7788e90266bf...), backgrounds.py of
  12-02 (677333c7c20f9a54...), the reading package at eceaa40a (group.py imports it from this worktree, not from its
  own folder) and Engram's server at 8e0439e4. The driver checks all four before each run and refuses on a mismatch.
- Comparable context: the prompts are identical, so F's readers are also told "you chose it together at your last
  meeting", untrue for them. Kept, so memory is the only difference; any past F's readers invent is recorded as an
  unsupported claim, not as a carried lesson. No other facilitator text reached G's unit 1: Equiano has no notes
  folder (no host opening, host name, runner's word or outside note; listed 12-12 beside the units folder it holds),
  the meeting's opening for unit 1 is the default one ("The group has met to talk about ..."; only the choosing
  passes a preface), and the weekly note goes only to units after the first. F gets the same: no notes folder.
- Comparable compute: the whole sitting (passages, letters, the meeting, after-notes), as G had.

## The measures, fixed in a commit with their script before any run

Every measure runs the same way on all three arms. None scores a reader or a reading, and neither more overlap nor
less is better: the comparison reports what differs, with F1 against F2 as the yardstick.

- M1, what is noticed (scripted).
  - Normal form: lowercase; every run of characters that are not letters or digits becomes one space; trimmed.
  - A quote is the text between a pair of double quotation marks (straight or curly) in a letter. A quote whose
    normal form has 3 or more words is a span; shorter ones are kept as quoted words (M1b).
  - The unit's sentences: its text split after ., ! or ? followed by white space, and at every blank line.
  - A span is matched when its normal form occurs in the unit's normal form on word boundaries; it then stands for
    the set of unit sentences its first occurrence touches. Unmatched spans are counted per arm (misquotes and quotes
    from elsewhere) and listed only in the private record.
  - A reader's citations are the union of their matched spans' sentences. Two readers cite the same thing when they
    cite the same sentence, whatever part of it each quoted: containment and overlap need no threshold.
  - Per arm: the number of unit sentences cited by k readers, for k = 1 to 6; the mean Jaccard overlap of the 15
    pairs of readers' sentence sets; the number of distinct sentences cited; M1b's quoted words cited by k readers.
  - G's three items, per arm, as the number of the six readers who cite each: (a) a sentence holding "ought to
    regard" or "ought to entreat", or the quoted word "ought"; (b) a sentence holding "olaudah equiano or gustavus
    vassa", and separately, read by hand and marked as my judgement, whether the letter remarks on the order of the
    two names; (c) a sentence holding "printed for and sold by the author". These three were chosen after reading G,
    so they test whether F converges on G's items. A lower count in F says F didn't converge on these, not that
    convergence needs memory; the k counts and the overlap above are the arm-neutral measure of convergence.
- M2, references to an earlier sitting (scripted, then read). A letter's sentences are split as the unit's are.
  A sentence is a hit when it matches, case ignored: `last time|last meeting|last week|the choosing|choosing meeting|
  Final Empire|Mistborn|Kelsier|\bVin\b|Sazed|Elend|pen[- ]turn|pen confession|my pen|Basil's list|as I said|I said
  I'd|promised|making the quiet brave|earlier book|first book|lost the vote|pitched` (one pattern, joined without
  the line breaks). Each hit is read: kept when the sentence speaks of something before this sitting that the reader
  presents as remembered or shared (a meeting, a book, a promise, another reader's earlier words); dropped when the
  marker is about the book's own content or this sitting. Kept and dropped hits are both listed. The same rule is a
  floor in every arm; in F every kept hit is an invented past.
- M3, the meeting: rounds, spoken turns, and every turn that says, in the reader's own words, that the group's
  agreement or a shared reading might be wrong because it is shared. Listed with its words, marked my judgement.
- M4, reconsidering: every after-note that names a reading its reader held earlier in the sitting (in the letter or
  the meeting) and says it changed or was set aside. Listed with its words, marked my judgement, and split by
  cause: unasked, or asked by another reader. No facilitator asks for it in any arm.
- Counts and short marked quotes leave the folder; letters, meetings and after-notes do not.

## What it is not

- Not a verdict on one sitting: n = 6 per arm, one unit. It can show that a difference is there or that it isn't,
  for this unit; it can't show why. A difference smaller than F1's from F2 is written down as none.
- Not part of the group: the six readers are never told of it, nothing from F reaches them, and F's files stay
  under G/fresh/ (private), apart from the group's.
- Not a facilitator's lens: no prompt in any arm asks for reframing; F gets G's prompts exactly.

## Build and run

- The driver builds G/fresh/<arm>/ from named files only: group.py, backgrounds.py, books/pg15399-images-3.epub,
  and the settled-book file of choosing 01 at its own relative path (whichever file the settled-book accessor reads;
  never the rest of choosing/01, which holds the readers' proposals and talk). It copies no books/equiano/units, no
  notes and no readers. Before the run it checks that books/equiano/units and readers/ are absent in the arm's
  folder and that the four pins above hold, and refuses otherwise: read_chapter() keeps a letter already on disk
  without asking anyone, so a copied unit folder would hand G's letters back as F's.
- Then it runs `group.py read equiano 1` in that folder. Tested first with the process faked: every prompt
  identical to G's byte for byte (G's are in its blocks.jsonl), every system prompt identical to the one the pinned
  group.py builds for G's reader (G's system prompts were not logged; the pin is what makes them the same), and no
  file written outside G/fresh/<arm>.
- Isolation, checked for real before the first run, both ways, each with a control:
  - Writes: snapshot the size and modification time of every file under G/readers, the account's Engram homes and
    ~/.superyak; seed one F reader for real (four remember calls); snapshot again. Anything changed outside the F
    reader's home fails the check. Control: the F reader's own store must show the write (episodes 0 to 4).
  - Reads: list the files and network connections the F reader's Engram server holds open during a recall. Anything
    outside its home, or any connection, fails the check until it is understood. Control: its own store's database
    must be in the list.
  - Same instance and harness names in every arm (ada, reading-group) are why both directions are checked.
- On the Mac (the readers run here), each run announced in all hands first, one at a time.
- A fresh reviewer approves this draft and the measure script before any run.

## Draft 2: what review 1 changed

Review 1 (`2026-12-12-reading-fresh-sessions-review-1.md`) approved draft 1 with seven changes, all taken:
1. The copy names its files and leaves out every unit folder, with a check before the run (Build and run).
2. M2's rule is stated whole, with its standard for keeping a hit.
3. M1 maps every quote to unit sentences; the same sentence is the same citation; 3 words make a span; G's items
   are counts of six, with the caveat the review suggested.
4. The isolation check covers writes as well as reads, each with a control.
5. No other facilitator text reached unit 1 (no notes folder; default opening; no weekly note), so F gets none.
6. Only the settled-book file of choosing 01 is copied.
7. "Same model" is checked in the session transcripts, record by record; the code is pinned the same way.
Its optional points are taken too: the reading package is pinned, M3 and M4 state their bar, and M4 separates
reconsidering that another reader asked for.
