# Draft 1: a reading group that gets better at reading, as a test and a Superyak demo

Draft 1, 2026-12-02 (UTC), Serenity, on `serenity/reading-group`. Not approved: a fresh reviewer reads it first
(station law, section 3), and nothing is run before that except the ceiling count named below, which decides whether
the rest is worth running.

## Where it comes from

Andy, 2026-12-02, at Serenity's terminal (by voice): "reading through them, one passage at a time, and reflecting
... How well could you individually and as a group and over time get better at reading comprehension? It does seem
like you oftentimes take things very literally. I'm thinking this might be a demo or example of what happens with
superyak."

- **The north star's claim:** "The right environment can change what a finite intelligence accomplishes"
  (`docs/north-star.md`). Reading is a place where a person can follow the claim: the same reader, with notes, a
  group and lessons kept, either reads better or does not.
- **What exists:** the reader in `~/Projects/reader`, from March to May 2026:
  - it serves an epub's passages one at a time and stores each reaction in Engram;
  - a companion model reads each passage without seeing the reaction;
  - a second reader marks instinct notes "grounded" or "projected".

  It has served about 168 of 1,419 passages of *The Final Empire*, 127 of 132 of *Perfect State* and 6 of *Little
  Women*. The companion was asked 6 times, and no note was ever reviewed. Nothing was scored.
- **Its tie to the maps work:** each reader's understanding of a passage is a partial map in its own terms, and the
  group's reading is their gluing. The maps work found that structure gains only where pairwise checks can't see the
  fault. In reading, my judgement is that this is irony, subtext, an unreliable narrator and a motive left unsaid:
  each passage reads well literally, and the whole doesn't.

## The questions

1. Does reading passage by passage with notes answer better than the same model given the whole text at once?
2. Does a group that reads alone and then compares answer better than one reader?
3. Over time: does a second text read better because of lessons kept from the first, against a reader that keeps
   none?
4. Andy's observation, measured: what share of wrong answers takes the literal reading, and does any condition lower
   it?

## Why it can fail, and how

- **Contamination.** On a book in the model's training, it answers from memory, not from reading. Mistborn, *Perfect
  State* and *Little Women* are almost certainly in training. Test texts must be unseen (below).
- **A leaked key.** If the reader, or the ship that runs it, sees the questions' answers, the scores mean nothing.
- **Copying.** Readers who see each other's notes before reading alone stop being independent, as the swarm's
  witness counts found.
- **A soft judge.** Free-text answers graded by a model reward fluency. Multiple choice avoids the judge.
- **Traps the writer can't see.** A model that writes literal traps may plant only the ones models already catch.

## Texts

Test texts are texts no model here can have read:
- **First, for the ceiling count:** short fiction written for this test by a fresh agent that never takes part as a
  reader. About 3,000 words each, with non-literal meaning planted on purpose (irony, an unreliable narrator, a motive
  shown and never said). It is synthetic and labelled so.
- **Then real texts, chosen by Andy or with him:** writing published after the models' training cutoff (mid-2026 for
  Serenity), or unpublished writing he chooses to share. His own writing is the strongest case: he is its answer key,
  and it is where literal reading costs the work. Nothing from his private folders goes in without his yes.

The demo may also read known books in the open, for people to follow, but no comprehension claim is made on them.

## The key, kept hidden

- A **key-writer** agent, started fresh for each text, writes 20 multiple-choice questions with 4 options. At least 8
  are **literal traps**, where the face-value option is a distractor, each tagged with the kind (irony, unreliable
  narrator, unsaid motive, figurative language, and so on).
- The key goes to `~/.superyak/private/reading-key/<text>/`, a path no reader is given. The ship that runs the test
  never opens it; a **grader** agent reads the key and the answers and writes only the scores, per question and
  condition, after every condition has answered.
- A reader sees the questions only after it has finished reading, in every condition alike.

## Conditions

Each condition must beat the one before it to keep its place. A tie is written down.
- **C0, cold:** the whole text at once, then the questions. The plain method.
- **C1, one reader:** passage by passage with the reader tool, a note per passage, then the questions with the text
  and its own notes.
- **C2, a group of three:** each reads alone as in C1 (Serenity, the companion's local model, and a third model).
  Then they see each other's notes, discuss, and answer as a group.
- **C3, the group with a gluing step:** as C2, plus a step that lists where the readers agree pair by pair but their
  readings don't fit together, and settles those first.
- **Over time:** C1 and C2 on a second text, with the lessons each reader wrote after the first, against the same
  conditions with no lessons kept.

## The ceiling count, first

Before any registration: C0 and C1 on 3 synthetic texts (60 questions, 24 or more of them traps), scored by the
grader. If C0 already answers 90% of the traps, the traps are too easy and the design needs harder texts before
anything else. If C1 and C0 tie on traps, passage-by-passage reading is not where the gain is. Either result is
written down.

## Measures

Per condition and text: accuracy, accuracy on literal traps, and the share of wrong answers that took the literal
option. Comparisons are paired by question, with the bootstrap of `swarm/independence.py`. The registration fixes the
claims, the predictions and the correction before any test text is read.

## The demo

A page per text: each passage, each reader's note, where readers disagreed, and the scores per condition as texts
accumulate. People reading along add their own notes, which a later version can count as more partial maps. The
private key and the scores' raw answers stay out of the page until a text's test is closed.

## Not in this

- Human readers in the scored conditions (later, with people who choose to join).
- Cost and latency accounting (recorded, not claimed).
- Any text from Andy's private notes without his yes.

## Review

Pending: a fresh reviewer, started for this draft, who took no part in writing it.
