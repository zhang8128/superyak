# Verdict: APPROVE WITH CHANGES

## Required changes

1. The build plan omits one existing test keyed to every choosing's words:
   `test_only_the_final_empires_sittings_say_the_conversation_ends_after_each_chapter`
   (test_group.py:70-75) builds `others = [group.CHOOSING, group.CHOOSING_2, group.CHOOSING_3,
   group.CHOOSING_4, *group.READING.values()]` and asserts `len(others) == 4 + len(group.CHOSEN)`.
   This list is hand-enumerated per choosing (it already lists CHOOSING_2/3/4 by name) and is the
   one isolated, per-tuple regression test for "ends with each sitting." Nothing in the draft's
   "Build, test-first" section mentions it. I reproduced this: in a scratch copy with `CHOOSING_5`
   and the `n == 5` branch added exactly as drafted, this test still passes unmodified, silently
   never checking `CHOOSING_5`. The production code can't realistically regress here (`ends` is set
   by `book is SITTING`, not by name, so it needs no change of its own, as the draft says) — but the
   draft should still add `group.CHOOSING_5` to `others` and change `4 + len(...)` to `5 + len(...)`,
   matching how this list was kept current for every earlier choosing. Check 2 asks for exactly this
   kind of search; this is the one line it should name and does not.

## Optional suggestions

1. Decision 1 says "a novel is named with its author's possessive, as Sanderson's and Lagerloef's
   are," then the passage adds "Joseph Conrad's Heart of Darkness" with no "novel" qualifier, same as
   "Brandon Sanderson's Mistborn: The Final Empire." The pattern (possessive for books the group read
   as fiction by a credited author, "which she/he related/wrote" for books credited to their subject)
   holds, but naming it as its own clause, the way decision 5 of choosing-4's draft named the order
   rule after review 1 asked for one, would close the same gap that review closed there.
2. Decision 3's catalogue count (4 rows titled "Heart of Darkness," 219 and 526, 9343 and 20270
   recordings) is not independently checked in this review (the real `pg_catalog.csv` pinned at
   choosing 04 is not in this bundle). It is explicitly non-load-bearing narration, as the decision
   itself says, and it is a real improvement on choosing-4 review 1's optional suggestion 3, which
   found an equivalent claim uncounted; a build reviewer with the real catalogue should still spot-
   check it once, the way review 2 of choosing-4 spot-checked figures it could reach.

## What I checked, and how

Read the draft in full, then choosing-4's design (drafts 1-4, including its build notes and draft 3's
Heart-of-Darkness unit-rule section) and both its reviews, for precedent, wording patterns, and what a
fresh reviewer is expected to verify here.

Read `group.py` in full: `CHOOSING` through `CHOOSING_4`, `CHOSEN`, `READING`, `PROPOSE`/`PROPOSE_REST`,
`FINAL_EMPIRE_ONLY`, `identity()`, `system_prompt()`, `choosing_words()`, `choosing_dir()`, `choose()`,
`propose()`, `fetch_book()`, `second_look()`, `chosen_unit()`. Confirmed `choose()` resolves
`choosing_words(int(where.name))` (line 686) before `fetch_catalogue`, `note`, or `seed`, so the
refusal-before-any-side-effect guarantee (check 3) still holds once a sixth choosing has no words.
Confirmed `identity()`'s `book in (SITTING, CHOOSING)` test and `system_prompt()`'s `"after each
chapter" if book is SITTING else "with each sitting"` are both generic over the book tuple, so
`CHOOSING_5` needs no change of its own, as the draft claims (item 4, "Where it comes from" bullet 3).

Grepped `group.py`, `test_group.py`, `backgrounds.py`, `repair.py`, `reach_check.py`, `reading/choosing.py`
and `tests/` for `CHOOSING_4`, `CHOOSING_5`, `"05"`, `choosing/05`, `FIFTH`, `choosing_words(5)`, and for
any other list or count tied to a choosing number or "every choosing." Found the gap named above
(test_group.py:72-73) and confirmed every other hit (the AST source test at 1306-1312, and the two
refusal tests at 1164 and 1193) is exactly what the draft's build plan already names as moving or
extending. `backgrounds.py`, `repair.py`, `reach_check.py`, and `reading/choosing.py` hold nothing keyed
to a choosing number.

Copied the folder to a scratch directory (`mktemp -d`), pointed `group.py`'s `sys.path.insert` at that
copy. Ran the baseline suite first: `pytest test_group.py -q` (143 passed) and
`PYTHONPATH=<scratch> pytest tests/ -q` (252 passed), and confirmed `group.choosing_words(5)` raises
"choosing 05 has no words written for it" today, as the draft claims. Verified the four real `books/`
epubs' sha256 match the hashes choosing-4's own draft and build notes quote (Heart of Darkness:
a8411605...8352d7e).

Then built the draft myself in the scratch copy to test it end to end: added `CHOOSING_5` (its second
element `CHOOSING[1]` in the source) and the `n == 5` branch exactly as item 1-3 specify; moved the
refusal parametrize to `[6, 7, 10, 0, -1]` and renamed the folder-untouched refusal test to a sixth
choosing with `choosing/01` to `05` settled, as the build plan directs; added a words test for the
five-book passage, an "earlier choosings unchanged" test through choosing 4, and a real-path test
over all six of `group.READERS` (not three) with the catalogue fetched once, every system prompt's
book order and the absence of all six `FINAL_EMPIRE_ONLY` clauses, and the proposal prompt. Full suite:
146 passed (143 + 3 new); `tests/` unaffected at 252.

Ran the two mutants check 4 asks about directly: writing `CHOOSING_5`'s second element as
`CHOOSING_4[1]` (the same string value as `CHOOSING[1]` at runtime, by the held-once chain) passes the
words test's `rule == group.CHOOSING[1]` at runtime and is caught only by the AST source test, as the
project's own comment on this trap says. Swapping Mary Prince and Heart of Darkness within the new
passage is caught independently by both the words test (string equality) and the real-path test (the
rendered system prompt's ordering), confirming the two tests are not redundant. Reverted every mutant
after observing the failure; left `group.py`/`test_group.py` matching the untouched copy.

Did not run any reader, call any model, or touch the network. Deleted the scratch directory as the
last step before writing this reply.
