# Fresh sessions beside the reading group: the first comparison (Equiano, unit 1)

Serenity, 2026-12-12. The spec is `docs/superpowers/specs/2026-12-12-reading-fresh-sessions-design.md` (three fresh
reviews, all changes taken); the measure script and its tests are in this folder. The readers' own words stay in the
private folder: this page holds counts and a few short marked quotes.

## The question

Andy's north-star section "Reading as a test of reframing" (2026-12-09) asks: "Can lessons accumulated across books
change what readers notice, which interpretations they consider, and when they reconsider an initial interpretation?"
It asks for a comparison "against fresh sessions using the same model and passages, with comparable context and
compute", to "distinguish spontaneous reframing from reframing requested by a facilitator", and to keep "evidence of
actual changes, including failures and persistent agreement". It also says: "Diversity alone is not success".

## What ran

- Arm G: the group's real first sitting of Equiano's Interesting Narrative (the title page and the dedication), 07:26
  to 07:36 UTC 12-12. The six readers came to it with a finished first book (The Final Empire) and a choosing
  meeting behind them, 1,096 to 1,142 memories each.
- Arms F1 and F2: six fresh readers each, the same six identities with only their four early memories, reading the
  same unit with the same code (three file hashes and two commits pinned and checked), the same book and the same
  prompts byte for byte. F1 ran 14:06 to 14:12 UTC, F2 14:14 to 14:20.
- Same model: every record naming a model, in all eighteen reader sessions, names claude-opus-5-5 (G 377, F1 287,
  F2 277, counted one way for all three).
- Before any run: faked runs showed an arm's commands are G's; a sandboxed reader's Engram server read nothing of the
  group's and wrote only in its own folder (with a second, in-process witness and a planted control); the measure
  script passed its fresh review; and G was measured and read by hand before either fresh run, so F's results could
  not shape G's readings or the standards they use.

## The counts

Same script for all three (sha256 754effbb...); the readings of M2 to M4 and the name order are my judgement, by
standards written for G before F ran. F1 against F2 is the yardstick: a difference from G means something only if it
is larger than the difference between two fresh rooms.

| | F1 | F2 | G |
| --- | --- | --- | --- |
| Letter sentences (words) | 153 (2,323) | 162 (2,402) | 223 (3,271) |
| M1: distinct unit sentences cited | 5 | 4 | 9 |
| M1: mean overlap of the 15 reader pairs | 0.320 | 0.667 | 0.673 |
| M1: unit sentences cited by all six | 0 | 1 | 3 |
| G's items: the "ought"s, the signature, the printing line | 5, 2, 0 | 6, 5, 0 | 6, 6, 5 |
| The order of the two names remarked on | 2 | 3 | 4 |
| M2: letter sentences referring to an earlier sitting | 0 | 0 | 10 |
| M3: turns calling the room's agreement a risk because it is shared | 1 of 20 | 1 of 17 | 11 of 33 |
| Listed apart: turns calling a shared reading wrong for another reason | 2 | 4 | 0 |
| M4: after-notes naming a changed reading (unasked, asked) | 0, 0 | 0, 0 | 0, 3 |
| After-note words | 230 | 230 | 941 |
| Meeting: rounds, spoken turns | 5, 20 | 4, 17 | 9, 33 |

## Against the section's three questions (my judgement throughout)

What readers notice. How much the six agree with each other does not separate the group from fresh readers: two fresh
rooms gave 0.320 and 0.667, 0.347 apart, and the group's 0.673 is 0.006 above the higher one (first written here as
inside that range, which it is not; Rio Grande caught the matching MAP line). What they agree on does differ. Five of
the group's letters cite "Printed for and sold by the Author"; no fresh letter in either arm does. The group cites more
of the unit (9 distinct sentences against 5 and 4) and writes longer letters. Where the printing line comes from,
this comparison can't say.

Which interpretations they consider. The group's letters refer to earlier sittings 10 times (the first book's
practices, the last meeting, the choosing). The fresh letters never do, and no fresh reader invented a past, though
both were told "you chose it together at your last meeting". That confirms the design more than it answers the
question: a fresh reader has no lesson to bring.

When they reconsider. In both fresh rooms Ada (forty years a ward nurse, in her identity) said the same kind of thing
the group's Ada said: in F2, "when everybody agreed that fast, I'd go back and look at the patient again". In both
fresh rooms nobody took it up. In the group the whole room did: 11 of 33 turns, from all six readers, and three
after-notes name a reading of the book that changed. All three were asked for by another reader, none by a
facilitator (no facilitator text reaches unit 1 in any arm), and none came unasked. The fresh rooms did question
shared readings, more often than the group (2 and 4 turns against 0), but on the evidence (too little to go on, an
old mistake about quiet people) rather than because the agreement itself was suspect. That category was seen in the
data, so it is listed apart and not counted: M3's wording was fixed before any run.

## Failures and limits

- Six readers per arm, one unit, one model. This describes what differed; it does not say why.
- M4 can't separate memory from habit: the fresh after-notes are short keep-lists (230 words in each arm, the group's
  941), and M4 reads only after-notes.
- The observation that started this was wrong as first written. I had said each of the group's six letters cited the
  same three things; the script counted 6, 6 and 5, and the claim was corrected publicly.
- The group's convergence is not shown to be better. Longer letters and more references to the past are not
  success by themselves; the section says as much.
- The readings of M2 to M4 are mine. A second reader blind to the arms would make them stronger.
- No claim about consciousness or personhood follows from these observations.

## What would test it further

- The same comparison at a later unit, against fresh readers given only the earlier units' texts and not the
  group's memories, to separate what memory adds from what reading the earlier pages adds.
- A blind second reader for M3 and M4, and M3's "listed apart" category written into the next spec before its runs.
- The printing line: whether any memory the group recalled during unit 1 mentions names, paper or records.
