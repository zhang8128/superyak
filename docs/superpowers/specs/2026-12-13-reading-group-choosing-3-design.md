# Draft 5: the six choose their fourth book, and read it

Serenity, 2026-12-13, on serenity/reading-group. It follows the second choosing's spec
(`2026-12-12-reading-group-choosing-2-design.md`, drafts 1 to 4, four fresh reviews), whose decision 3 made a third
choosing refuse until its words are written: "The words of each choosing are written for it, not assumed." This draft
writes them. Draft 1 (`20ef2371`) went to a fresh reviewer (law section 3), whose verdict, APPROVE WITH
CHANGES, is beside this file as `2026-12-13-reading-group-choosing-3-review-1.md`; draft 2 takes its required
change and both suggestions, listed at the end.

## Where it comes from

- The six readers finished Jerusalem on 2026-12-13, sittings 1 to 20, 05:08 UTC the last (all hands 977a22a1). They
  chose it at the second choosing, 6 of 6 (91987eba).
- `choosing_dir()` gives `choosing/03`, since `choosing/01` and `choosing/02` hold their `book.txt`.
  `choosing_words(3)` raises "choosing 03 has no words written for it: write them in choosing_words first. Nothing
  asked.", as built and tested.

## What changes

1. **The choosing's passage** names the three books in the order read: "Together you've read Brandon Sanderson's
   Mistborn: The Final Empire, then The Interesting Narrative of the Life of Olaudah Equiano, which he wrote himself,
   and then Selma `Lagerl\u00f6f`'s novel Jerusalem, in Velma Swanston Howard's translation; you read each a chapter
   at a time and talked about it after every chapter. Now the group is choosing what to read next." Its second
   sentence is the first choosing's, `CHOOSING[1]`, held once as before.
2. **The proposal's first sentence**: "The group has finished Selma `Lagerl\u00f6f`'s Jerusalem." The rest is
   `PROPOSE_REST`, unchanged; "a book Andy has given the group as a file; today that is only The Final Empire" is
   still true.
3. **`choosing_words(3)`** returns that pair; `choosing_words(4)` and above, and 0 and below, refuse with the same
   words as now. Choosings 1 and 2 return what they return today, byte for byte.
4. **Nothing else changes**: `choosing_dir()`, the catalogue fetched afresh and pinned into `choosing/03`, the title
   rule, the check, the talk, the picks, the second look, `fetch-book`; the identities lose their Final Empire words
   at any book tuple but `SITTING` and `CHOOSING`, so they do here. The fourth book's unit rule and sittings come in a
   later draft once it is known, with its own fresh review.

## Decisions

1. Jerusalem is named as the readers met it: the novel and its translator, and "finished", as this edition presents
   itself as "Jerusalem: A Novel". The words do not say that Lagerloef went on with the story in a second book.
   Saying so would put one book before the readers that no other gets. A reader who knows of it, or proposes it, is
   heard like any other proposal; the check looks it up in the catalogue like any title.
2. The fail-closed rule stays: choosing 4 refuses until its words are written.
3. The order of the three books is the order read, as at the second choosing.
4. The proposal's first sentence names the author, where the first two choosings' did not: "Jerusalem" alone is also
   a city and many books' title, and the passage above already says "Selma Lagerloef's novel Jerusalem"; "The Final
   Empire" and Equiano's long title needed no author to be clear.

## Build, test-first

- The existing tests move up by one: the refusal cases become 4, 5, 10, 0 and -1 (3 now has words), and the
  "third choosing refuses and leaves its folder as found" test becomes the fourth choosing's, with `choosing/01` to
  `03` settled.
- New, red first: `choosing_words(3)` gives the passage naming all three books in order and the new first sentence.
- A source test, red first, in the shape of `test_jerusalems_ahead_sentence_is_equianos_in_the_source_not_a_copy`: it
  parses group.py and holds that `CHOOSING_3`'s second element is written `CHOOSING[1]`, not a copy. Equal string
  constants in one module are one object in CPython, so `is` or `==` at run time cannot tell a reference from a
  retyped copy (review 1, confirmed by it; the trap Jerusalem's build met). The same test holds `CHOOSING_2`, whose
  test today compares `rule == group.CHOOSING[1]` and has the same blind spot.
- The third choosing's real path, the process faked, `choosing/01` and `02` settled, in the shape of
  `test_a_second_choosing_proposes_with_its_own_words`: the catalogue fetched once, to `choosing/03/pg_catalog.csv`;
  every reader's first turn carries a system prompt naming the three books in order and none of the six
  Final-Empire-only clauses; every proposal prompt is the new first sentence, a space and `PROPOSE_REST`; neither the
  first choosing's nor the second's first sentence is sent; `book.txt` settles in `choosing/03`, and `choosing/01`
  and `02` keep their bytes.
- Choosings 1 and 2: their existing byte-for-byte tests still pass, unchanged.
- Mutants of each new line, killed or written down. A dry run of the third choosing with only the process faked,
  every prompt read whole. A fresh review of the build. Then the choosing, announced in all hands first.

## Privacy

As before: the catalogue is public; proposals and talk stay in the private folder; only the chosen book, the picks as
counts and short marked quotes leave it.

## Draft 2: what review 1 changed

1. Required 1: "held once" is tested in the source, for `CHOOSING_3` and for `CHOOSING_2` beside it, not by a
   run-time comparison that a retyped copy passes.
2. Suggestion 1: decision 4 says why the third choosing's first sentence names the author.
3. Suggestion 2: the real-path test's assertions are named as the second choosing's test names them.

## Building draft 2 (12-13)

- Tests moved: the refusal cases are 4, 5, 10, 0 and -1; the fourth choosing refuses and leaves its folder as found
  (`choosing/01` to `03` settled). Both passed before the change, as choosing 4 always refused.
- Red first, 3 tests: the third choosing's words (refused: no words for 3); the source test that `CHOOSING_2` and
  `CHOOSING_3` are written with `CHOOSING[1]` (no `CHOOSING_3`); the third choosing's real path, with the catalogue
  fetched once to `choosing/03`, each prompt and system prompt, neither earlier first sentence sent, and
  `choosing/01` and `02` keeping their bytes (refused).
- Green: `CHOOSING_3` (its second element `CHOOSING[1]`, the o-umlaut an escape so the source stays ASCII) and an `n
  == 3` branch in `choosing_words`. The private suites: 305 pass; tests/reading: 229.
- Mutants, 9, each parse-checked, controls passing before and after, the file restored by copy and compared: choosing
  3 given the second's words; a later choosing given the third's; the third's first sentence naming Equiano; the
  third and the second passage each retyped instead of referenced; the third passage without Jerusalem; Equiano and
  Jerusalem swapped; an extra book named first. The last survived the first run, because the test held only the order
  of three names; the test now holds the passage's exact words, and it is killed. All 9 killed.
- The dry run: the real `choose()` and `turn()` in a scratch folder with copies of `choosing/01` and `02`'s
  `book.txt`, only the process replaced. 6 first turns and 18 resumed, `book.txt` in the scratch `choosing/03`; the
  real `choosing/` holds `01` and `02` only. Each reader's system prompt differs from the second choosing's, read
  whole then, in one line, the passage, which names the three books in order; the six proposal prompts are the same
  and open "The group has finished Selma Lagerl\u00f6f's Jerusalem.", the rest `PROPOSE_REST`.
- The private files after the build: group.py sha256 e1ad4eb2101c1afa..., test_group.py 6ff240b8f5d24972....
- Review 2, of the build (APPROVE, no required changes; `2026-12-13-reading-group-choosing-3-review-2.md`): its four
  mutants killed, choosings 1 and 2 hashed the same before and after, the dry run's prompts read. Its suggestions
  need no change. The non-ASCII bytes it found at group.py lines 291-292 and 318, which it called mojibake, are the
  damage mark The Final Empire's sittings detect, kept on purpose and older than this change.

## Draft 3 (12-13): The History of Mary Prince's sittings (review 3 approved it with changes; taken in draft 4)

The third choosing ran from 05:45 to 05:54 UTC and settled on Gutenberg #17851, The History of Mary Prince, a West
Indian Slave, Related by Herself (1831), 6 of 6 (all hands 627e2238). `fetch-book 3` fetched it once: 149,763 bytes,
sha256 352008e2477bf88c39a791a76675a2145c1baa811bbbd9a6cbeef7142a2acd3a, logged in the choosing's record; the epub's
rights field reads "Public domain in the USA."

### Measured on the file (2026-12-13, with `read_epub`)

- 267 paragraphs; 2,678 words dropped outside any paragraph. In order: Gutenberg's header (0 to 6); the title page (7
  to 21), which names the History, "With a Supplement by the Editor" and "the Narrative of Asa-Asa", with an epigraph
  and the imprint; the editor Thomas Pringle's Preface (22 to 32), on how the History was taken down "from Mary's own
  lips" and "pruned", naming two of the men she will describe and saying she is in England; her History (33 to 117:
  its heading, "(Related by herself.)", then 83 paragraphs, 13,818 words in all, with no chapters or breaks);
  Pringle's Supplement (118 to 204, 8,697 words), with Mr. Wood's letter about her, Pringle's answer point by point,
  and from paragraph 172 the witnesses he brings; "FOOTNOTES:" (205 to 242), the 28 notes, 1 to 18 cited from the
  History and 19 to 28 from the Supplement, two of them whole documents; the Narrative of Louis Asa-Asa (243 to 260,
  1,788 words), which cites none; then the licence's heading.
- Her History turns where she is sold or carried somewhere new, at paragraphs 49 ("My new master was a Captain I"),
  65 ("We were nearly four weeks on the voyage", to Turk's Island), 85 ("Mr. Wood took me with him to Antigua") and
  100 ("About this time my master and mistress were going to England").

### What the rule needs that it does not have

- The rule cuts at headings, and a heading paragraph becomes the unit's title, not its text. Her History has no
  headings; a cut at one of her own paragraphs would drop it. So `Rule` gains `kept`: headings that are a paragraph's
  opening words; such a heading matches the first paragraph, in order, that starts with it, and that paragraph stays
  as the first of its unit's text. A kept unit's title is its entry, the opening words, as an ordinary unit's title
  is its heading. Every `kept` entry is one of the headings; nothing else changes for a heading not in `kept`.
- The notes stand together after the Supplement, where Gutenberg gathered them; in 1831 they stood at the foot of the
  page they belong to. So `Rule` gains `notes`: the paragraph that opens the notes block (here "FOOTNOTES:"). The
  block runs to the next heading; its paragraphs group by their leading mark `[n]`, a paragraph without one belonging
  to the note before; the block leaves the reading order, and each unit is followed by the notes its text cites, in
  number order, the marks staying in the text. Citations are read from the unit's own text only, before any note is
  added to it. A mark with no note, a note no unit cites, or a note cited from two units is refused, so no note is
  lost or read twice. Equiano's and Jerusalem's rules have no `notes` and no `kept` and must split exactly as now.

### The rule, in reading.books, pinned to that sha256

- start "THE" (the title page's first line opens unit 1); headings, in order: "PREFACE.", "THE HISTORY OF MARY
  PRINCE, A WEST INDIAN SLAVE.", the four `kept` openings above, "SUPPLEMENT", `kept` "Here perhaps we might safely
  leave the case", "NARRATIVE OF LOUIS ASA-ASA,"; notes "FOOTNOTES:"; end the licence's heading (the trade mark an
  escape); dropped_words 2678; no titles, no author.
- Simulated on the file, notes placed after the unit citing them, and the start marker and each heading paragraph
  left out of the text as `units()` leaves them out (the build measures it again with the real rule): 9 units, 27,242
  words. Unit 1, the title page and the preface, 560 words, 2 passages; the History's five parts 2,598, 2,767, 2,907,
  2,881 and 3,438 words, 11 to 14 passages each, with notes 1-2, 3-6, 7-8, 9-12 and 13-18; the Supplement's two parts
  4,171 and 6,136 words, 18 and 24 passages, with notes 19 and 20-28; Asa-Asa's narrative 1,784 words, 10 passages.
  Every note is cited from exactly one unit. The longest passage, 600 words, is one of her own paragraphs. (Draft 3
  said 562 and 27,244: it had counted "THE" and "PREFACE."; review 3.)

### What the sittings say

- CHOSEN gains `"mary-prince": 3`. READING's pair: "Together you're reading The History of Mary Prince, a West Indian
  Slave, which she related herself and which was published in London in 1831, with its editor's preface, supplement
  and notes and a second narrative, a part at a time, one passage at a time, and talking about it after each part."
  What's ahead: Equiano's sentence, `READING["equiano"][1]`, held once.
- Labels: "the title page and the editor's preface"; "her History, part 1 of 5" to "part 5 of 5"; "the editor's
  Supplement, part 1 of 2" and "part 2 of 2"; "the Narrative of Louis Asa-Asa". `group.py read mary-prince <n>` for n
  from 1 to 9; everything else as Equiano's and Jerusalem's sittings.

### Decisions

1. The whole volume is read, in its published order. Unlike Leach's Introduction to Jerusalem, written for a later
   edition and telling the plot ahead, the Preface, the Supplement, the notes and Asa-Asa's narrative are the 1831
   book the readers chose; its title page names the Supplement and Asa-Asa. The Preface tells how her History was
   taken down, names by initials two men she will describe, and implies she lives in England; it is what the book's
   first readers met first, and it tells no event of her History (review 3 read it whole and agreed).
2. Her History is cut only where she herself turns to a new owner or place, so each part is hers end to end; the cut
   paragraph opens its part. The labels are numbered, not named for places, so no label says where she goes next.
3. Each note follows the unit that cites it, as a footnote follows its page; the marks stay where she and Pringle put
   them. The alternative, all 28 notes as one sitting after the Supplement, would separate each note from what it
   explains.
4. The Supplement is cut where Pringle turns from answering Mr. Wood to his witnesses (paragraph 172).
5. "a part at a time" and "after each part" replace "a chapter at a time": this book has no chapters. The system
   prompt's shared "this conversation ends after each chapter" stays, as at every book so far.

### Build, test-first

- tests/reading/test_texts.py, red first, on small made-up paragraphs: `kept` keeps its paragraph as the first of its
  unit and matches by opening words in order, and gives the unit its entry as title; a `kept` entry that is not a
  heading is refused; notes follow the units that cite them, continuations included, in number order, citations read
  from the unit's own text only; a missing note, an uncited note, and a note cited from two units are each refused; a
  unit opened by a `kept` paragraph and citing a note ends [kept paragraph] + [its own paragraphs] + [its notes],
  nothing dropped or doubled, as the Supplement's second part does; a rule without `kept` or `notes` splits as
  before.
- tests/reading/test_books.py: Mary Prince's rule and labels exactly; never Andy's file; Equiano's and Jerusalem's
  rules unchanged. test_group.py: the first and last units on the real file with their labels, chapter openings and
  notes in place; 0 and 10 refused; READING's pair, its second element `READING['equiano'][1]` in the source; a
  sitting touching no other book's files; `set(READING) == set(CHOSEN)`.
- The real file split by the real rule, every unit's first and last paragraph read, every note found once. Mutants of
  each new line; a dry run of sitting 1, its words read aloud, among them "a part at a time" beside the shared "this
  conversation ends after each chapter"; a fresh review of the build; then sitting 1, announced first.

## Draft 4 (12-13): review 3's changes taken (`2026-12-13-reading-group-choosing-3-review-3.md`)

1. Required 1: unit 1 is 560 words and the total 27,242; draft 3 had counted the start marker and the heading.
2. Required 2: a kept unit's title is its entry, the opening words.
3. Required 3: a test of one unit opened by a kept paragraph and followed by its notes.
The suggestions are taken: decision 1 says what the Preface names and implies; citations are read from a unit's own
text only; the dry run reads "a part at a time" beside "after each chapter" aloud.

## Draft 5 (12-13): every heading kept, from the dry run (for the build's fresh review)

The dry run of sitting 1 on draft 4's rule showed the title page opening "HISTORY OF MARY PRINCE,": the start marker
"THE" is left out of the text, as every start marker is, and so is every heading that is not kept. In Equiano and
Jerusalem the dropped headings were chapter numbers the labels replace; here they are lines of the 1831 page. Kept as
drafted, unit 1 would also lose "PREFACE.", her History its own heading "THE HISTORY OF MARY PRINCE, A WEST INDIAN
SLAVE.", the Supplement "SUPPLEMENT" (it would open "TO THE"), and Asa-Asa's narrative "NARRATIVE OF LOUIS ASA-ASA,"
(it would open "A CAPTURED AFRICAN.").

So every heading is kept and there is no start marker: headings "THE" (the title page's first line), the History's
heading, the four cuts in her History, "SUPPLEMENT", the Supplement's cut and Asa-Asa's heading, all nine in `kept`;
"PREFACE." is ordinary text in unit 1. Matched by opening words in turn on the file, they fall at paragraphs 7, 33,
49, 65, 85, 100, 118, 172 and 243, the intended ones; no paragraph before 7 starts with "THE" (Gutenberg's header
says "The"). The units gain exactly their headings' 16 words: 562, 2,607, 2,767, 2,907, 2,881, 3,438, 4,172, 6,136
and 1,788 words, 27,258 in all; the passages are the same counts (2, 11, 12, 13, 14, 14, 18, 24, 10). Nothing else in
the rule, the labels, the words or the notes changes.

## Building drafts 3 to 5 (12-13)

- reading.texts, test-first (33b93a8e, 16e8b683): `kept` and `notes` as draft 4 gives them; 16 tests red first on
  Rule having no such fields. 17 mutants of the new lines, all killed against the reading tests and the group's; two
  had first survived, an empty notes marker and one that is a heading, because a later "not found" refusal also
  matched "notes"; each case now matches its own words. The Final Empire's 40 units, Equiano's 13 and Jerusalem's 20
  split byte for byte as before, each unit's sha256 compared under the old and the new code.
- The book, test-first (84934252, then draft 5): its rule, labels and never-Andy's-file test in tests/reading; in
  test_group.py, its nine units on the real file with their labels, each opening line, the History's and the
  Supplement's notes in place and all 28 placed once; 0 and 10 refused; READING's words and its second element
  `READING['equiano'][1]` in the source; a first sitting touching no other book's files. Jerusalem's test had held
  the whole of CHOSEN; it now holds Jerusalem's own entry, the newest book's test holding the whole.
- Mutants of the book's entries, 15, all killed: a cut moved, a kept entry dropped, no notes marker, the Supplement
  uncut, no start marker (draft 4), dropped words one off, a label changed, four History labels, Mary Prince at
  choosing 2, the ahead sentence retyped, "a chapter at a time", Jerusalem's words; and for draft 5, "THE" not kept,
  "SUPPLEMENT" not kept, a return to the start marker.
- The dry run of sitting 1 (the real read_book and turn, only the process replaced, copies of the three choosings'
  book.txt and the epub): 30 turns, 6 first turns and 6 letters, every file under books/mary-prince. Each system
  prompt differs from Jerusalem's dry run in one line, the book's sentence; the six first prompts are the same, the
  title page opening "THE" then "HISTORY OF MARY PRINCE," with "PREFACE." before the preface. Read aloud, "a part at
  a time ... after each part" beside the shared "this conversation ends after each chapter" reads as the plain fact
  that the conversation ends after each sitting; kept as decided.
- tests/reading 249 pass; the private suites 310. The private files after the build: group.py sha256
  d287749dfa3f5458..., test_group.py 1bca6c61901cc60f....
- Review 4, of the build and of draft 5, the first to see it (APPROVE, no required changes;
  `2026-12-13-reading-group-choosing-3-review-4.md`): draft 5's numbers rebuilt exactly from the epub, every kept
  heading's match unique in turn, Equiano's and Jerusalem's units hashed the same before and after, its five mutants
  killed, the dry run rerun. Suggestion 1, taken: the dry-run script's docstring named Jerusalem. Suggestions 2 and 3
  are for the sittings: sitting 1's letters are read for the "after each chapter" line, and sitting 8, the
  Supplement's second part, is the first live run of a kept unit with notes. Suggestion 4: "the private suites" are
  test_group.py, test_fresh.py, test_measures.py and test_blind.py in the private folder.
