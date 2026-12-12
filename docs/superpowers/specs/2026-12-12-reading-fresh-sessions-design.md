# Fresh sessions beside the reading group: what memory changes in what readers notice (draft 1)

## Where it comes from

Andy, 2026-12-09, in docs/north-star.md ("Reading as a test of reframing"): can lessons accumulated across books
change what readers notice, which interpretations they consider, and when they reconsider one? "Compare against fresh
sessions using the same model and passages, with comparable context and compute, and distinguish spontaneous
reframing from reframing requested by a facilitator. Keep excerpts and evidence of actual changes, including failures
and persistent agreement. Any formal assessment should be separate from the voluntary reading group's creative
activity and privacy." Nobody has built that comparison yet. Equiano's unit 1 (12-12) is the first sitting of a new
book, so it is the first clean place for it.

## What the group's sitting showed (the observation, not yet a finding)

At Equiano's unit 1 (07:26 to 07:36 UTC 12-12), each of the six letters, written alone, cited the same three things:
the two "ought"s of the dedication, the African name signed first, and "Printed for and sold by the Author". In the
meeting one reader warned that six readers agreeing might be a shared bias, and flagged it again when the room agreed
with her. Five of the six letters took up a practice from the first book (naming where they wanted to rewrite the
author). Measured with no run (my rule's count, its hits read one by one): 10 of 213 letter sentences (0.047) refer
to an earlier sitting by a marker; the rule misses some (it missed one reader's "You said the names are given to us",
from the choosing), so 0.047 is a floor. Whether the convergence on three things comes from the readers' memories or
from the model and the passage alone (Andy's cakes question) is what a comparison can tell.

## What it is

- Arm G: the group's sitting 1, as it ran. Its files are the record; nothing reruns it.
- Arms F1 and F2: two runs of six fresh readers each. Same identities (backgrounds.py), the same four early memories
  each (seed() stores them; 4 per reader, counted), same model, the same code path (group.py read_book) and the same
  prompts byte for byte, in a separate folder with empty stores: they start as the group's readers started, before
  any book. Two runs, so the fresh readers' own variation is measured before any difference from G is read.
- Comparable context: the prompts are identical, so F's readers are also told "you chose it together at your last
  meeting", untrue for them. Kept, so memory is the only difference; any past F's readers invent is recorded as an
  unsupported claim, not as a carried lesson.
- Comparable compute: the whole sitting (passages, letters, the meeting, after-notes), as G had.

## The measures, fixed in a commit with their script before any run

- M1, what is noticed: each letter's quoted spans that occur in the unit's text (normalised for case, spaces and
  quote marks). Per arm: the spans cited by k of 6 readers, and the mean pairwise overlap of readers' span sets
  (Jaccard). G's three items are checked by name in every arm.
- M2, references to an earlier sitting: the marker rule above, every hit read and kept or dropped by hand, listed.
  In F every kept hit is an invented past.
- M3, the meeting: rounds, spoken turns, and every turn that names the group's own agreement as a risk, read and
  listed with its words (my judgement, marked).
- M4, reconsidering: after-notes that say a reading changed or was set aside, read and listed.
- No measure scores a reader or a reading. Counts and short marked quotes leave the folder; letters do not.

## What it is not

- Not a verdict on one sitting: n = 6 per arm, one unit. It can show that a difference is there or that it isn't,
  for this unit; it can't show why. A difference smaller than F1's from F2 is written down as none.
- Not part of the group: the six readers are never told of it, nothing from F reaches them, and F's files stay
  under G/fresh/ (private), apart from the group's.
- Not a facilitator's lens: no prompt in any arm asks for reframing; F gets G's prompts exactly.

## Build and run

- group.py already runs a sitting in any folder (HERE); a small driver copies the folder's code, backgrounds,
  choosing/01 and books/ into G/fresh/F1 (and F2) with empty readers/, then runs `read equiano 1` there. Tested
  first with the process faked: identical prompts to G's, byte for byte, and no file written outside G/fresh/.
- Open, checked in the build before any run: whether a reader's Engram server reads anything outside its own
  ENGRAM_HOME (a shared base, a lighthouse, a global cache). If one does, F's readers could recall G's past, and
  the comparison would measure nothing; the check lists what the server opens, with a control that finds G's own
  store when pointed at it.
- On the Mac (the readers run here), each run announced in all hands first, one at a time.
- A fresh reviewer approves this draft and the measure script before any run.
