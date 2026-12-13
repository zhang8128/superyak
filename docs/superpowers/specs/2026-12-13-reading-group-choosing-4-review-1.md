# Verdict: APPROVE

## Required changes

None. I looked for the retyped-copy trap, missed tests, and any risk to choosings 1-3, and found none.

## Optional suggestions

1. Add an explicit "order" decision, as choosing-3's design had (its decision 3: "The order of the three
   books is the order read"). Draft 1's item 1 states the order but the Decisions list has none; a reader
   checking this draft against its own precedent, the way review 1 of choosing-3 checked it against
   choosing-2, would look for one. Low stakes: the order (Final Empire, Equiano, Jerusalem, Mary Prince)
   already matches `CHOSEN` and is unambiguous.
2. The build-plan bullet for the new words test says it "gives exactly the passage above and the new first
   sentence" but does not name the `rule` element. Every precedent test of this shape
   (`test_the_second_choosings_words_name_both_books_in_order`, `..._third...`, test_group.py:1128-1134,
   1263-1270) also asserts `rule == group.CHOOSING[1]`. Naming it would match those precedents' own bar
   (review 1's required-change 2 on choosing-3: name the assertions, not leave them implied).
3. Decision 3 calls "The History of Mary Prince" a title that "names no other book." That claim is not
   load-bearing (the proposal's first sentence is narration, never looked up against the catalogue — only
   a reader's own `BOOK:` line is), but if it is meant as a factual claim, it was not checked against
   Project Gutenberg's own catalogue the way decision-driving title claims elsewhere in this project get
   checked. One line on why it's fine either way would close the gap this format wants closed.

## What I checked, and how

Read draft 1 of the choosing-4 spec in full, then the choosing-3 spec (drafts 1-5) and its review 1 in
full, for precedent and for what already went wrong once (review 1's required change on CHOOSING_3's
"held once").

Read `group.py`'s `CHOOSING`, `CHOOSING_2`, `CHOOSING_3`, `CHOSEN`, `READING`, `PROPOSE`/`PROPOSE_REST`,
`FINAL_EMPIRE_ONLY`, `identity()`, `system_prompt()`, `choosing_words()`, `propose()`, `choose()`,
`choosing_dir()`, `settled_book()`, `second_look()`, `fetch_book()`, `chosen_unit()` and `main()` in full.
Confirmed: `choose()` resolves `choosing_words(int(where.name))` before the catalogue fetch, `note()`, or
`seed()` (line 670), so the refusal-before-any-side-effect guarantee carries over to a fourth choosing
unchanged; `identity()`'s `book in (SITTING, CHOOSING)` check already strips the Final-Empire words for
any other book tuple, `CHOOSING_4` included; `propose()`/`choose()` are generic over the `words` tuple and
over `n`, so item 4's "nothing else changes" claim holds; `second_look()`/`fetch_book()`/`settled_book()`/
`chosen_unit()` key everything by `n` or by the book's own key, generically. Nothing in the draft touches
`CHOOSING`, `CHOOSING_2`, `CHOOSING_3`, `PROPOSE`, or the `n == 1`/`2`/`3` branches of `choosing_words`;
the only change is an additive `n == 4` branch and a new `CHOOSING_4` constant.

Grepped `group.py`, `test_group.py`, `backgrounds.py`, `repair.py`, `reading/choosing.py` and `tests/` for
`CHOOSING_4`, `"04"`, `choosing/04`, `FOURTH`, and `choosing_words(4)`, to find every line or test already
keyed to a fourth choosing. Found only `test_a_fourth_choosing_refuses_and_leaves_the_folder_as_it_found_it`
(test_group.py:1166) and the `[4, 5, 10, 0, -1]` parametrize of `test_a_later_choosing_has_no_words_and_
refuses` (test_group.py:1138) — exactly the two the draft says move up. `backgrounds.py`, `repair.py` and
`reading/choosing.py` hold nothing keyed to a choosing number. No other choosing-number-specific line found.

Read `test_group.py`'s choosing-3 tests in full: `test_the_third_choosings_words_name_the_three_books_in_
order` (1263), `test_the_later_choosings_second_sentence_is_the_firsts_in_the_source_not_a_copy` (1277,
already an AST read of `CHOOSING_2` and `CHOOSING_3` against `CHOOSING[1]`, not a runtime comparison), and
`test_a_third_choosing_proposes_with_its_own_words` (1286). Confirmed the draft's build plan proposes
extending the existing AST source test to include `CHOOSING_4`, so it does not repeat the mistake review 1
of choosing-3 required a fix for (a runtime `is`/`==` check that a retyped-but-equal copy would pass); I
confirmed independently that equal string literals in one module intern to the same object in CPython, so
only a source read catches a retyped copy.

Checked the proposed `CHOOSING_4` passage's joining words against `CHOOSING_2` and `CHOOSING_3`'s actual
source text (group.py:121-129): the established pattern for N items is "A, then B, then C, ..., and then
N" with "and" only before the last item; the draft's text follows this exactly, moving "and then" from
before Jerusalem (as in `CHOOSING_3`, where it was last) to before Mary Prince (now last), and changing
"after every chapter" to "after each one" since Mary Prince's sittings use "part," not "chapter"
(`READING["mary-prince"]`, group.py:107-110). Checked decision 2's description of the title page against
the choosing-3 design's own measurement of it (draft 3: title page content, paragraphs 7-21) and against
`reading/books.py`'s comment on the book (line 84) and its `labels`/`titles`/`author` fields (no title or
author listed, matching the draft's "named by its title... not listed one by one").

Checked `CHOSEN` and `READING` are untouched by this draft (confirmed: no `CHOSEN["..."] = 4` or new
`READING[...]` entry anywhere in the draft, consistent with "the fifth book's unit rule and sittings come
in a later draft once it is known" — matching how choosing-3's own draft 1 also left `CHOSEN`/`READING`
for later drafts, once Mary Prince was actually settled on).

Did not run any reader, call any model, or touch the network, and made no scratch copy: the draft proposes
an unbuilt change, so no test run against it was possible or needed. No files were created or left behind.
