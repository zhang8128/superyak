# Draft 3: a reading group that gets better at reading, as a test and a Superyak demo

Draft 3, 2026-12-02 (UTC), Serenity, on `serenity/reading-group`. A fresh reviewer approved draft 1 (`6daa0b82`)
with changes, all taken in draft 2 (`e4c66b2f`); its verdict is kept whole in `2026-12-02-reading-group-review-1.md`.
Draft 3 changes the texts on Andy's word (below) and goes to a fresh reviewer of its own. This draft governs the
build and the ceiling count. The claims are registered later, with their own fresh review, before any test text
counted toward them is read.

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
- **For the ceiling count:** 3 short works of fiction, 2,500 to 8,000 words, in at least 30 paragraphs. The harness
  refuses a text that yields fewer than 10 passages. They come from a candidate list committed before any key is
  written. The list's rule: lesser-known works, such as the 1950s and 1960s magazine fiction Gutenberg holds, drawn by
  a fixed seed from the list.
- **The contamination control text:** Swift's *A Modest Proposal* (Gutenberg 1080), which every reader surely knows,
  is keyed the same way. The no-text control must flag it. If it does not, the control is broken and nothing runs.
- **Then books:** a novel read chapter by chapter, with questions per chapter. The novel is the reading group's demo,
  and its chapters give the "over time" axis within one book as well as across books.
- **Andy's own writing,** if he offers it later, needs two separate yeses: one to use it as a test text, and another
  before any of it, or any note or score drawn from it, reaches the demo page.

## The key: questions, answers and the boundary

- **Schema, per question:** an id; a stem; options A to D; the correct letter; `trap` (a kind such as irony, unreliable
  narrator, unsaid motive or figurative, or none); and for a trap, `literal` (the letter a face-value reading picks,
  never the correct one). Each text has 20 questions, at least 12 of them traps.
- **Writing, on Tardis:** the key-writer runs on Tardis, a different machine, so `key.json` never exists on the Mac
  where the readers run. Tardis runs it as a fresh non-interactive Claude session, `claude -p`, given the stripped
  text. It writes `questions.json` (stems and options), which is public, and `key.json`, which stays in
  `~/.superyak/private/reading-key/` on Tardis. Tardis posts only the files' sha256 and counts. The key's sha256 is
  committed before any reader starts. The key-writer may decline a text that can't carry 12 traps; that is recorded.
- **The boundary:**
  - Every reader is a model call with no tools. The Claude reader runs as `claude -p --tools ""` with no MCP servers;
    the local readers are calls to Ollama. So no reader can read a file.
  - A reader receives exactly what the harness sends: passages, its own notes and, after reading, the questions. The
    harness is committed before any run, and it reads `key.json` only in its grading function.
  - Every prompt and reply is logged. Answers are hashed and the hash committed before grading.
  - So a leak would have to appear in the committed code or the logged prompts, where a reviewer can check for it.
- **The orchestrating ship never answers questions** and never opens `key.json`. The harness and the logs, not its
  word, are the check.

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
its `literal` letter. Traps that fail are reported and left out of every trap measure. If fewer than 8 of a text's
traps validate, the text is replaced. The rule is fixed here, before any answers exist.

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
  memory adds to every condition alike; what it can do is push all of them toward the ceiling, which the ceiling
  count measures.

## The ceiling count, first

The ceiling count runs C0, C0m and C1 for the Claude reader on the 3 Gutenberg short works that pass the no-text
control: 60 questions, 36 traps or more before validation.
- **Too easy:** if C0 answers at least 86% of the validated traps (31 of 36), traps of this kind are too easy, and the
  design needs harder texts first. With 36 traps, this rule says "too easy" with probability 0.86 if the true rate is
  0.90, and 0.02 if it is 0.70 (binomial).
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

Gutenberg's texts are public domain in the United States, so the page can show the passages in full. People reading
along may add notes; a later version can count them as more partial maps. Nothing of Andy's own writing appears
without his second yes.

## Build, test-first, before the ceiling count

A `reading/` module in this repository:
- `texts`: fetches a Gutenberg text, strips the header, footer and license, and splits it into passages, with the
  10-passage floor;
- `key`: the schema and its checks;
- `readers`: the three model calls, with no tools, logged;
- `conditions`;
- `grade`: the only reader of `key.json`;
- `lessons`.

Each module has tests, including a test that the harness never reads the key outside `grade`, and a mutation pass.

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
