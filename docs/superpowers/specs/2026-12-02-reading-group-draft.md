# Draft 6: a reading group that gets better at reading, as a test and a Superyak demo

Draft 6, 2026-12-02 (UTC), Serenity, on `serenity/reading-group`. Draft 5 (`a90142c8`) started with Mistborn on
Andy's word, kept copyrighted text out of the public repository, and added Tardis's over-reading questions and exact
bytes; a third fresh reviewer approved it with changes, all taken here; its verdict is kept whole in
`2026-12-02-reading-group-review-3.md`. Draft 4 (`30277d84`) is described next. A fresh reviewer approved draft 1
(`6daa0b82`) with changes, all taken in draft 2 (`e4c66b2f`); its verdict is kept whole in `2026-12-02-reading-group-review-1.md`.
Draft 3 (`39e6322e`) changed the texts on Andy's word (below); a second fresh reviewer approved it with changes, all
taken here; its verdict is kept whole in `2026-12-02-reading-group-review-2.md`. This draft governs the build and
the ceiling count. The claims are registered later, with their own fresh review, before any test text counted toward
them is read.

## Where it comes from

Andy, 2026-12-02, at Serenity's terminal (by voice): "reading through them, one passage at a time, and reflecting
... How well could you individually and as a group and over time get better at reading comprehension? It does seem
like you oftentimes take things very literally. I'm thinking this might be a demo or example of what happens with
superyak."

- **The north star's claim:** "The right environment can change what a finite intelligence accomplishes"
  (`docs/north-star.md`). Reading is a place where a person can follow the claim: the same reader, with notes, a
  group and lessons kept, either reads better or does not.
- **What exists:** the reader in `~/Projects/reader` (March to May 2026) serves an epub's passages one at a time,
  stores reactions in Engram, and has a companion and a second reader. It has served about 168 of 1,419 passages of
  *The Final Empire*, 127 of 132 of *Perfect State* and 6 of *Little Women*, and scored nothing. It holds one reading
  position per book for the whole system, and its chunker returns a chapter of 4 or fewer paragraphs as one passage.
  So the test does not run on its server: it has its own harness (below), and the reader stays the tool for open
  reading in the demo.
- **Its tie to the maps work:** each reader's understanding of a passage is a partial map in its own terms, and the
  group's reading is their gluing. The maps work found that structure gains only where pairwise checks can't see the
  fault. In reading, my judgement is that this is irony, subtext, an unreliable narrator and a motive left unsaid:
  each passage reads well literally, and the whole doesn't.

## The questions

1. Does reading passage by passage with notes answer better than the whole text at once, with the compute matched?
2. Does a group of three different models, reading alone and then discussing, answer better than its own vote taken
   without discussion?
3. Over time: does a second text read better with lessons kept from the first than without them?
4. Andy's observation, measured: what share of wrong answers on validated traps takes the literal option, and does
   any condition lower it?

## Why it can fail, and how

- **Contamination:** on a text in a model's training, it can answer from memory. Every Gutenberg text has likely been
  in training; the no-text control (below) measures whether memory answers its questions, and replaces the text if
  it does.
- **A leaked key:** the boundary below is enforced by construction and checkable from the record, not promised.
- **Copying:** readers read and answer alone before they see each other's notes.
- **Compute:** passage-by-passage reading makes many more model calls than one cold read. The comparison is matched.
- **Traps that aren't traps:** a hard or ambiguous question is not a literal trap. A positive control validates each.
- **Traps the writer can't see:** a model that writes traps may plant only the kinds models catch. Catch rates are
  reported per trap kind. The texts are human-written, so the meaning a trap tests was not planted by a model.

## Texts

Andy, 2026-12-02, at Serenity's terminal: "just use project gutenburg for books". My reading of his intent: real
books by human authors, public and free, so anyone can read along, in place of synthetic stories or post-cutoff
texts. Synthetic stories are dropped.
- **Source:** Project Gutenberg. The harness fetches a text by its ebook number and strips Gutenberg's header,
  footer and license, which are not the work. It records the ebook number, the edition's URL and the sha256 of the
  stripped text.
- **For the ceiling count:** 3 short works of fiction, drawn by this rule, which no person or ship applies by hand:
  - *Population:* every row of Gutenberg's catalog (`pg_catalog.csv`, from gutenberg.org or an official mirror, its
    URL and sha256 recorded) with Type `Text`, Language `en`, and Subjects containing both "Science fiction" and
    "Short stories" (case ignored), less ebook 1080. Their ebook numbers, sorted, are committed in a file with the
    catalog's sha256, before any key is written. "Lesser-known" is no longer a selection criterion: the no-text
    control is its operational test.
  - *Order:* the sorted list shuffled by Python's `random.Random(20261202).shuffle`.
  - *Draw:* in that order. A text is skipped before keying, with the reason recorded, if its stripped text is under
    2,500 or over 8,000 words, has fewer than 30 paragraphs, or yields fewer than 10 passages. The first 3 not skipped
    go to the key-writer. A keyed text is replaced by the next in order if the key-writer declines it, if fewer than 8
    of its traps or fewer than 3 of its over-reading questions are both supported (below) and validated, or if the
    no-text control flags it.
  - *Stop:* if 15 texts have been keyed and 3 have not passed, the ceiling count stops and that is written down.
  - *If the population holds fewer than 30 texts,* the rule is amended before any key is written, with the reason.
    Gutenberg was down for maintenance when this draft was written, so the count is not yet known.
- **The contamination control text:** Swift's *A Modest Proposal* (Gutenberg 1080), which every reader surely knows,
  is keyed the same way. It is an essay, exempt from the list's rule, and never one of the three. The no-text control
  must flag it. If it does not, the control is broken and nothing runs.
- **First, while Gutenberg is down: Mistborn.** Andy, 2026-12-02, at Serenity's terminal: "if it is down start with
  mistborn which is downloaded"; "I own the trilogy btw". The first book is *Mistborn: The Final Empire* (Brandon
  Sanderson, 2006), his copy (epub sha256 `3bc08c04608236a68557f9f80cd5fc5b606ec54b58bdc59713724837be12a633`), read
  chapter by chapter: 39 units of the epub as `reading.texts` splits it, 210,594 words; the Prologue is 4,913 words in
  150 paragraphs. Each unit is keyed and checked like a short work, and read in order, with lessons carried from
  unit to unit: the "over time" axis within a book.
  - **No Mistborn unit, flagged or not, supports any comprehension claim in this design.** It was chosen because it
    was on hand, not by a committed rule, and it is surely in the readers' training. The no-text control runs on
    every unit and is reported. Mistborn is the shakedown of the whole pipeline (keys, checker, controls, readers,
    grading on Tardis, replay) and the first demo. Its expected no-text flag tests the pipeline's mechanics, not the
    control's power to tell known texts from unknown ones; *A Modest Proposal* and the Gutenberg draw do that.
  - The draw's filters do not select Mistborn's units: the book is read whole and in order, and each unit's words,
    paragraphs and passages are reported. A unit that yields fewer than 10 passages is joined to the next unit before
    keying; a unit over 8,000 words is kept. A unit the key-writer declines, or that falls short of the trap or
    over-reading floor, is read and reported with no key-based scores, and the reading goes on.
  - The Gutenberg draw above runs when Gutenberg is back, and the ceiling count's claims rest on it alone.
- **Copyrighted text stays private; the repository is public** (checked 2026-12-02). For Mistborn, and any text not
  in the public domain, the text, `questions.json`, the key, the lessons written on it, and every logged prompt and
  reply that holds a passage stay in `~/.superyak/private/` on Andy's machines: the Mac for the readers' logs and
  lessons, Tardis for the text and the key.
  The repository gets only sha256 values, question ids, letters and scores. Its key is never published; at close it
  moves to the Mac's private folder for replay and audit, so for these texts the checks run on Andy's machines, not
  by anyone. Its demo shows the readers' notes, their disagreements and the scores, and it is shared only as Andy
  decides. Quotation is capped by a check, not by care: before a demo page of such a text is written, `reading.demo`
  finds the longest run of consecutive words the page shares with the text (words lower-cased, punctuation dropped)
  and refuses the page if any run exceeds 25 words or the shared runs of 8 or more words total over 300 words.
- **Then books:** a novel read chapter by chapter, with questions per chapter, as the reading group's demo. No
  comprehension claim is made on it in this design. A later registration may make claims on its chapters only if
  they pass the same gates: the novel chosen by a committed rule, each chapter's key written with evidence and checked,
  its traps validated, and the no-text control run on each chapter's questions.
- **Andy's own writing,** if he offers it later, needs two separate yeses: one to use it as a test text, and another
  before any of it, or any note or score drawn from it, reaches the demo page.

## The key: questions, answers and the boundary

- **Schema, per question:** an id; a stem; options A to D; the correct letter; `trap` (a kind such as irony, unreliable
  narrator, unsaid motive or figurative, or none); and for a trap, `literal` (the letter a face-value reading picks,
  never the correct one). Each text has 20 questions, at least 12 of them traps.
- **Writing, on Tardis:** the key-writer runs on Tardis, a different machine, so `key.json` never exists on the Mac
  where the readers run. Tardis runs it as a fresh non-interactive Claude session, `claude -p`, given the stripped
  text. It writes `questions.json` (stems and options), which is public for texts in the public domain and private
  for others, and `key.json`, which stays in
  `~/.superyak/private/reading-key/` on Tardis. Tardis posts only the files' sha256 and counts. The key's sha256 is
  committed before any reader starts. The key-writer writes at least 12 traps and at least 4 over-reading questions
  in each text's 20, and may decline a text that can't carry them; that is recorded.
- **The exact bytes:** `reading.texts`, committed and tested before any key, turns a source file into each unit's
  text. Tardis runs the same commit on the same source (sha256 matched) and keys only bytes whose sha256 equals the
  one the Mac posts; the key records it. (Tardis's ask, 2026-12-02, da784697.) Both machines record the versions of
  Python and of every library `reading.texts` uses; a sha256 mismatch stops keying, whatever its cause.
- **Over-reading questions** (Tardis's ask): a reader that learns "never take it literally" would gain on traps while
  reading worse. So each text also has at least 4 non-trap questions whose plain reading is right, each with an
  `overread` letter: a deeper reading the text does not support. An **over-reader** control, Claude told always to
  prefer the hidden or ironic meaning, must pick the `overread` letter for the question to count as validated, the
  mirror of the surface reader. At least 3 must be both supported and validated, or the text is replaced (a Gutenberg
  text) or left without key-based scores (a Mistborn unit). Reports give the overread share of wrong answers beside
  the literal share.
- **Evidence, because the texts are human-written:** for Gutenberg texts the key-writer did not author the meaning, so
  "correct" is an interpretation. For each question the key gives `evidence`: one or more quotes, each an exact
  substring of the stripped text (the harness checks this), supporting the correct letter; and for a trap, one
  sentence on why the `literal` letter is wrong. A **key-checker**, a second fresh `claude -p` session on Tardis that
  did not write the key, sees the text, each question, its keyed letter and evidence, and marks it `supported`,
  `contested` (another option is about as defensible from the text) or `unsupported`. Only supported questions are
  scored; the rest are reported and dropped. The checker is Claude too, and it judges whether the text supports a
  given answer, not whether it would answer it cold. Interpretation stays a judgement: every report of trap results
  says so, gives the contested and unsupported counts, and the keys are published when a text's test closes.
- **Grading, on Tardis:** the harness on the Mac writes each condition's answers to the branch, with their sha256,
  before any grading. Tardis pulls them, checks the sha256, grades with `reading.grade` at the same commit, and
  commits the scores (per question, reader and condition: correct, and whether the literal letter was chosen). Only
  answers travel to Tardis and only scores travel back. When every condition on a text is graded, its test is closed:
  for a text in the public domain, Tardis publishes `key.json` with its evidence, so anyone can recompute the scores
  and audit the key. A copyrighted text's key is never published; it moves to the Mac's private folder.
- **The boundary, as it is:** the Mac reaches Tardis by SSH as its user without a password (checked 2026-12-02), so
  the orchestrating ship could read `key.json`. The design does not rest on its not doing so:
  - Every reader is a model call with no tools. The Claude reader runs as `claude -p --tools ""` with no MCP servers;
    the local readers are calls to Ollama. So no reader can read a file.
  - Every prompt a reader receives is built by committed code from public files only (the text, the questions, the
    reader's own earlier replies, other readers' notes in C2, and, for lessons, the published keys of closed texts),
    and logged with the reply. A checker rebuilds every logged prompt from those inputs and compares byte for byte,
    so a key that reached a reader would show as a mismatch.
  - The orchestrating ship never answers, so its own reading of a key cannot score.
  - For a copyrighted text these inputs are private, so the rebuild and comparison run on Andy's machines only:
    checkable by his ships, not by anyone. The guarantee in full holds for texts in the public domain.

## Readers

Three distinct model families:
- Claude: `claude-opus-5-5`, through `claude -p --tools ""`;
- Qwen 3.6 27B (`qwen3.6:27b-mlx-bf16`, Ollama);
- Gemma 4 31B (`gemma4:31b`, Ollama).

The local models run one at a time (the Mac has 128 GB; Qwen in bf16 takes about 56 GB). A call that fails or times
out is retried once, then recorded as an exclusion by reader, text, passage or question, never dropped silently.

## Conditions

Each reader answers alone in every condition, and every answer is recorded per reader.
- **C0, cold:** the whole text, then the questions.
- **C0m, cold with matched compute:** the whole text, asked k independent times, with the majority answer per question
  (ties broken by a fixed seed). k is set from C1's total generated tokens, so the two spend about the same.
- **C1, one reader:** the harness's own passages, consecutive paragraphs up to about 300 words each. A note per passage
  sees the passage and the reader's earlier notes, not the earlier text. Then the questions, with its notes and the
  whole text.
- **C2v, the group's vote:** the majority of the three readers' C1 answers, ties broken by a fixed seed. The plain
  group method.
- **C2, the group with discussion:** each reader sees the other two readers' notes and C1 answers, may revise its own,
  and the group's answer is the majority of the revised answers, ties broken as in C2v. No reader writes for the group.
- **C3, the group with a gluing step:** designed after the ceiling count, from what C2's disagreements look like, and
  registered before it runs. Not in the ceiling count.
- **Over time:** after a text is graded, each reader sees its own graded answers on that text (right or wrong, and the
  trap kind) and writes lessons of at most 300 words. On the next text, C1 with those lessons runs against C1 without
  them, in fresh sessions, so neither run sees the other.

## The positive control for traps

Before any test reader answers, a **surface reader** (Claude, told to answer from the most literal reading of the
words and nothing else) answers every text's questions. A trap counts as validated only if the surface reader picks
its `literal` letter; its answers are graded on Tardis like every other reader's. Traps that fail are reported and
left out of every trap measure. If fewer than 8 of a text's traps are both supported and validated, the text is
replaced, as the draw rule says. The rule is fixed here, before any answers exist.

## The no-text control

Before any reader reads a text, each of the three readers answers its questions given only the title and author,
with no text. Readers see the title and author when they read, so the control gives them what memory could use.
- A reader guessing gets 1 in 4. A text is replaced if any reader answers 9 or more of its 20 questions with no text.
  A guessing reader reaches 9 with probability 0.041, so with three readers about 12% of clean texts are replaced
  for nothing. A reader that answers 60% from memory reaches 9 with probability 0.943 (binomial; 60% is my
  judgement of what knowing a text means, not a measure).
- The control also catches questions that give away their answers through their options, which is as bad as memory.
- Every reader call starts fresh (`claude -p` keeps nothing between calls, and Ollama's chat calls carry only what
  the harness sends), so seeing the questions in this control cannot carry into a later condition.
- *A Modest Proposal* must be flagged (above). The no-text scores of every text are reported.
- Memory below this bar may still help a reader that has the text. Because every comparison is paired within a text,
  and every condition gives the whole text at the moment of answering, memory adds to every condition alike; what it
  can do is push all of them toward the ceiling, which the ceiling count measures.
- An open risk the control does not cover: a reader may write notes from memory on early passages, and C1's notes
  feed C2's discussion and the lessons. It is named here, not assumed away.

## The ceiling count, first

The ceiling count runs C0, C0m and C1 for the Claude reader on the 3 Gutenberg short works that pass the no-text
control: 60 questions, 36 traps or more before validation.
- **Too easy:** if C0 answers at least 86% of the validated traps (31 of 36), traps of this kind are too easy, and the
  design needs harder texts first. With 36 traps, this rule says "too easy" with probability 0.85 if the true rate is
  0.90, and 0.02 if it is 0.70 (binomial). With fewer validated traps, the share is kept and the count scaled.
- **Otherwise:** the count reports C0, C0m and C1, their trap accuracies, and the literal share of wrong answers, as
  numbers with no claim attached.
- **Local readers:** the same three conditions for Qwen and Gemma, so the registration can size the group conditions.

## Measures and the registration to come

Per condition, reader and text:
- accuracy;
- accuracy on validated traps;
- the share of wrong answers on validated traps that chose the `literal` letter;
- catch rates per trap kind.

The registration fixes:
- the number of texts and questions;
- the claims, each as a paired comparison over questions, with the bootstrap of `swarm/independence.py` and a corrected
  interval above 0;
- the predictions;
- the exclusions.

It is committed before any real text is read, and a tie or a loss is written down.

## The demo

A page per text, once its test is closed:
- each passage;
- each reader's note;
- where the readers disagreed;
- the scores per condition, as texts accumulate.

Gutenberg's texts are public domain in the United States, so the page can show the passages in full. A copyrighted
text's page follows the private rule and the quotation check in "Texts" above. People reading
along may add notes; a later version can count them as more partial maps. Nothing of Andy's own writing appears
without his second yes.

## Build, test-first, before the ceiling count

A `reading/` module in this repository:
- `texts`: fetches a Gutenberg text and strips the header, footer and license, or reads an epub's units in spine
  order; splits a text into passages, with the 10-passage floor; and gives each unit's bytes and sha256;
- `key`: the schema and its checks;
- `readers`: the three model calls, with no tools, logged;
- `conditions`;
- `candidates`: the population from the catalog, the seeded order and the draw, with every skip's reason;
- `grade`: the only reader of `key.json`, run on Tardis;
- `replay`: rebuilds every logged prompt from public inputs and compares it byte for byte;
- `lessons`;
- `demo`: the page, with the quotation check for a copyrighted text.

Each module has tests, including a test that the harness never reads the key outside `grade`, a test that `replay`
finds a prompt with one character changed, and a mutation pass.

## Review

Draft 1 was approved with changes; this draft takes all eleven required changes and all three optional ones:
1. Multi-reader state: the test has its own harness with per-reader state; the reader stays for open reading.
2. Grading, key schema and lessons are built, with the `literal` letter in the key.
3. The key boundary: readers have no tools, the harness is committed, and prompts are logged and answers hashed.
4. Three distinct model families, named.
5. Group rules fixed: a vote (C2v), discussion then a vote (C2), fixed-seed ties, no scribe.
6. Compute matched by C0m.
7. Thresholds and a stopping rule for the ceiling count; the registration fixes corrected intervals.
8. The surface reader as the traps' positive control.
9. Catch rates per trap kind.
10. The harness's own passages, with a floor of 10.
11. Two separate yeses for Andy's writing.

The optional ones taken: fresh sessions for the lessons arms, failures as recorded exclusions, and the risk that
lessons teach the key-writer's recipe (draft 2 said real texts would check this; in draft 3 every text is real).

### Draft 3's changes, for a fresh reviewer

- Texts: Project Gutenberg, on Andy's word, in place of synthetic stories and post-cutoff texts.
- Contamination: the no-text control, with its rule (9 of 20 by any reader replaces the text), and *A Modest
  Proposal* as the case it must flag.
- The key-writer runs on Tardis, so the key never exists on the Mac where the readers run.
- Books: a novel chapter by chapter, after the ceiling count, as the demo and the within-book "over time" axis.

### Draft 4's changes: every change of review 2 taken

1. The candidate list: a mechanical population from the catalog, its ebook numbers committed with the catalog's
   sha256, the seed 20261202, a draw-and-replace order and a stop at 15 keyed texts. "Lesser-known" is dropped as a
   criterion; the no-text control tests it.
2. Grading runs on Tardis; answers go there by the branch with their sha256, scores come back, and the key is
   published at close. The Mac's SSH reach to Tardis is stated, and the boundary rests on prompts rebuilt and
   compared from public inputs, not on the orchestrator's restraint.
3. Evidence quotes checked as exact substrings, a key-checker marking supported, contested or unsupported, only
   supported questions scored, and interpretation flagged wherever trap results are reported.
4. The novel is the demo with no comprehension claim, unless a later registration gates its chapters the same way.

The optional ones taken: 0.85, not 0.86; *A Modest Proposal* exempt from the list and never one of the three; the
risk of notes written from memory named.

### Draft 5's changes, for a fresh reviewer

- Mistborn first, on Andy's word, as the pipeline's shakedown and the first demo, with no comprehension claim on any
  unit the no-text control flags; the ceiling count's claims rest on the Gutenberg draw alone.
- Copyrighted text stays out of the public repository and off public pages; only hashes, ids, letters and scores
  are committed; its key is never published, so its checks run on Andy's machines.
- Tardis's asks: exact bytes from committed code, matched by sha256 before keying; at least 3 over-reading questions
  per text, validated by an over-reader control, with the overread share reported.

### Draft 6's changes: every change of review 3 taken

1. `questions.json` is public and keys are published only for texts in the public domain; both sections say so.
2. No Mistborn unit, flagged or not, supports a comprehension claim.
3. Lessons written on a copyrighted text stay private with its logs.
4. Quotation on a copyrighted text's demo page is capped by a check in `reading.demo`: no shared run over 25 words,
   and no more than 300 words in shared runs of 8 or more.
5. Over-reading questions: at least 4 written, at least 3 supported and validated, wired into the replace rule, the
   key-writer's decline and the Mistborn rule.
6. The draw's filters don't select Mistborn's units; a unit under 10 passages joins the next, and a unit short of a
   floor is read and reported without key-based scores.
7. The boundary section says its full guarantee holds for public-domain texts, and for copyrighted ones the checks run
   on Andy's machines only.

The optional ones taken: Mistborn's flag is said to test mechanics, not the control's power; library versions are
recorded and a sha256 mismatch stops keying; the demo section points to the copyrighted-text rule.
