# Verdict: APPROVE WITH CHANGES

## Required changes

1. **The plan's reason for keeping CHOOSING's old phrase is false; the real reason is an unmentioned test.**
   Decision 2 and "What changes" point 2 (design.md:28-31, 40-42) keep the first choosing (book tuple CHOOSING)
   on "after each chapter," saying "it was true for them" (SITTING and CHOOSING, design.md:42). But the Fault
   section lists, with no exception named, "the choosings, where no chapter is read at all" (design.md:15) as
   an untrue case, and Decision 1 separately claims "with each sitting" "is true for a chapter, a part and a
   choosing alike" (design.md:39), again naming no exception for the first choosing. CHOOSING reads no chapter,
   exactly like CHOOSING_2 to CHOOSING_4; nothing in the spec gives it a different status. By the spec's own
   stated rule, the new line is still false at every choosing's prompt, including the first, after the build —
   contradicting the review question the spec itself answers only partly: "true for every case it covers."
   I traced the real reason CHOOSING is kept on the old phrase: `test_only_the_two_book_passages_differ`
   (test_group.py:49-56) asserts the whole system prompt is byte-identical between SITTING and CHOOSING outside
   their two named passages. In a scratch copy, I added the `{ends}` field twice. First exactly as the spec's
   rule (`book in (SITTING, CHOOSING)`): all 141 tests passed. Second, giving CHOOSING "with each sitting," per
   the Fault section's own words (`ends = "after each chapter" if book is SITTING else "with each sitting"`):
   `test_only_the_two_book_passages_differ` failed (and only that test), with this diff:
   `- ends with each sitting` / `+ ends after each chapter`. So the plan's stated rationale ("it was true for
   them") is false; the actual reason is a test the spec never names or weighs against.
   Fix: either (a) change `test_only_the_two_book_passages_differ` to let the two `ends` values differ and give
   CHOOSING "with each sitting" too, closing the fault everywhere the spec itself says it exists; or (b) keep
   the current plan, but rewrite Decision 2 to say plainly that the first choosing's line stays false because
   fixing it would touch that test, and let a reviewer weigh that trade-off honestly rather than being told the
   old line "was true" for CHOOSING when the spec's own Fault section says the opposite.

## Optional suggestions

1. Decision 1's examples — FIRST ("This is the group's first sitting with this book") and WEEK ("It has been
   a week since the group last met...") — never reach a choosing's own first turn: `propose()` sends only
   `choosing_words()`'s first line plus `PROPOSE_REST` (group.py:524-535), never FIRST or WEEK. At a choosing, a
   reader meets the word "sitting" only through the SYSTEM template's own "one sitting to the next" clause.
   The decision's conclusion still holds on that clause alone, but citing FIRST and WEEK overstates what a
   choosing's reader actually sees; worth trimming to the part that truly reaches a choosing.
2. If required change 1(a) is taken, add CHOOSING to the red-test list for the new line, and add a short note
   to `test_only_the_two_book_passages_differ` recording that its scope had to move with this change, so a
   future reader does not have to rediscover the coupling by surprise, the way this review did.

## What I checked, and how

Read the spec, review 4, group.py, test_group.py, backgrounds.py, and dryrun-hod1-ada.txt. Copied the folder to
a scratch directory outside it (deleted after this review), pointed group.py's `sys.path.insert` at the copy,
and ran `/usr/bin/python3 -m pytest` (pytest 8.4.2, the only local interpreter with it installed): 141 passed,
matching review 4's count. No reader, model, or network call was made.

Traced every book tuple that reaches `system_prompt`: via `turn()`'s `first=True` path, from `read_chapter`
(default SITTING, or `book=READING[key]` from `read_book`) and from `propose` (`book=words[0]` from
`choosing_words`, i.e. CHOOSING, CHOOSING_2, CHOOSING_3, CHOOSING_4). Nine tuples total — SITTING, CHOOSING,
CHOOSING_2-4, and the four READING values — matching the spec's own enumeration exactly. `pick()` and `retry()`
(used by `choose` and `second_look`) call `turn()` with `first=False`, so neither generates a new system
prompt and no other tuple is ever in play. Grepped backgrounds.py, repair.py, and reach_check.py for `SYSTEM`
or `system_prompt`: no hits anywhere outside group.py and test_group.py.

Confirmed `test_a_sittings_system_prompt_is_byte_for_byte_as_before` (test_group.py:30-35) pins only
`group.SITTING` against `group.py.bak-before-choose`'s literal text, never `group.CHOOSING`; confirmed
`test_only_the_two_book_passages_differ` (test_group.py:49-56) is the only test that compares SITTING's and
CHOOSING's full prompts against each other. The two patch experiments described above (the spec's own rule,
then the Fault section's literal rule) isolated this coupling concretely, not just by reading.

Checked Decision 4's arithmetic against review 4's own counts: the seven parts' word counts sum exactly to
each chapter's (parts 1+2+3 = Chapter I, 4+5 = Chapter II, 6+7 = Chapter III), so the four mid-chapter cuts
(paragraphs 40, 62, 103, 153) fall after parts 1, 2, 4, and 6. Of sittings 2 to 7, three (2, 4, 6) end
mid-chapter — matching the spec's claim exactly. Read dryrun-hod1-ada.txt: sitting 1's captured SYSTEM text
still reads "this conversation ends after each chapter" for Heart of Darkness, read by part — confirming the
Fault section's claim against the live captured artifact, not only against the source.

Checked the build plan's five pieces — red tests, the held pin, a source check that the field appears once,
mutants checked by AST, and a dry run of Heart of Darkness's sitting 2 — are all named, and none is missing,
apart from required change 1's effect on the red-test list (CHOOSING's place in it depends on which fix is
taken). Restored group.py to its original text before deleting the scratch directory.
