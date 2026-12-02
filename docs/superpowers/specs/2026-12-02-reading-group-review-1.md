# Review of draft 1 (`6daa0b82`) of the reading group design

A fresh reviewer agent, started on the Mac on 2026-12-02 for this draft alone, took no part in writing it. It worked
read-only, opened no reading key, and ran no code. Its verdict, whole, as it returned it:

---

# Verdict: APPROVE WITH CHANGES

The design is well-aimed at the north-star claim (an environment — passages, notes, a group, kept lessons — changing what a reader accomplishes) and it is honest about several of its own failure modes. But it is not ready to register: the tool it builds on cannot yet run three of its four conditions as written, the hidden-key protocol is a promise rather than an enforced boundary, the statistics lack the house standard's pre-specified thresholds and correction, and one technical detail in the existing chunker can silently collapse C1 into C0.

## Required changes

1. **The reader tool has no multi-reader state.** `store.py`'s `get_active_book()` picks "the most recently opened unfinished book" globally, and `reading_position` is keyed only by `book_id` — one position per book, system-wide. C2/C3 need three readers (Serenity, the companion's local model, a third model) reading the *same* text independently before comparing notes. As built, there is no way to hold three simultaneous, isolated reading positions on one text; it would need three separate book rows plus a reader dimension, or equivalent, built and tested first.

2. **No MCQ/grading/"lessons" machinery exists.** `server.py`/`store.py` support free-text reactions, a companion reaction, and grounded/projected review of instinct notes — none of this is the draft's hidden-key MCQ grading or the "lessons kept" mechanism for the over-time condition. These need to be built, with an explicit key schema (per question: options, correct answer, trap kind, and *which option letter is the literal distractor* — the draft never says how the grader identifies "the literal option" mechanically).

3. **The hidden key is unenforced.** The key sits at a path "no reader is given," but the ship running the test has ordinary Bash/filesystem access to that same path, and in C2/C3 that ship is also one of the readers. Nothing technical stops it from reading the key; "never opens it" is a social rule, not a boundary. This needs an actual mechanism (separate process/account without read access to that path, or the key held off-ship until grading) before the hidden-key claim means anything.

4. **The three C2/C3 readers may not be independent.** `companion.py` and `reviewer.py` both default to the identical model string `qwen3.6:27b-mlx-bf16`. The draft's "third model" is unnamed. If it reuses the companion's model under a different role, the "group of three" is two distinct models plus a duplicate — which undercuts exactly what the group conditions are meant to show. Name three architecturally distinct models explicitly.

5. **The group's answer rule is undefined.** How C2 turns three private readings plus a discussion into *one* answer (vote, consensus, a scribe) and who transcribes it is unspecified; same for how C3 "settles" disagreements it flags. This changes what a C2/C3 pass means and must be pinned down before any run.

6. **Compute/context is a confound, not just a cost.** C0 is roughly two model calls on the whole text; C1 is one read+react call per passage (plus retained notes) — tens of calls. A C1 win could be entirely an artifact of far more inference compute, not of passage pacing. "Cost... recorded, not claimed" doesn't fix this, since Q1 is precisely the question the extra compute could answer on its own. Either match budgets or state the comparison is pacing-plus-compute.

7. **No pre-specified pass/fail thresholds or correction for the real run.** "Each condition must beat the one before it" has no numeric criterion (any positive estimate? a corrected interval above 0, as the maps spec requires?), and there is no fixed N or stopping rule for texts/questions after the ceiling count — "chosen by Andy or with him" is open-ended. Compare the maps spec's exact claim list with a Bonferroni-style corrected bootstrap interval per claim. This draft needs the same precision, fixed in a commit before any real text is scored.

8. **No validation that labeled "literal traps" are actually traps.** The design has no positive control (e.g., a reader known or instructed to answer from surface wording alone) to show the ≥8 tagged items catch literalism specifically, rather than just being hard or ambiguous questions. Add one.

9. **Synthetic-text bias is named, not mitigated.** The draft's own "Traps the writer can't see" risk is real: if the same kind of model writes both the deceptive fiction and the MCQs, traps risk being stylistically recognizable to models. No check beyond tagging "kind" is proposed. At minimum, report catch rates per trap kind so a skewed distribution is visible.

10. **The chunker can silently turn C1 into C0.** `chunker.py`'s `chunk_chapter` returns the whole text as one chunk when a chapter has ≤ `window_size + 1` (4) paragraphs. A ~3,000-word synthetic story written in few, long paragraphs would not be split — C1 would read it exactly as C0 does, with no one noticing. The synthetic (and later real) texts need a paragraph-density floor, or this must be checked per text.

11. **Privacy conflates two different yeses.** "Nothing from his private folders goes in without his yes" covers using Andy's writing as an answer-keyed test instrument; publishing passages/notes/scores on the shared demo page is a separate disclosure decision. Require an explicit, separate yes before any of his text or derived notes reach the demo page.

## Optional suggestions

- Counterbalance or use fresh sessions for the over-time arm's "lessons" vs. "no lessons" runs on the same second text, to avoid one run leaking answers into the other.
- Report companion/reviewer call failures (both can return `{"error": ...}`) as explicit exclusions rather than silent drops from "the group of three."
- Consider whether "lessons kept" risks teaching the test's generation recipe rather than general comprehension, given all texts share one key-writer method.

## What I checked and how

Read all four documents in full, and read `server.py`, `companion.py`, `reviewer.py`, `store.py`, `chunker.py`, and `CLAUDE.md` in `~/Projects/reader` directly (not summarized) to judge feasibility against actual code — the single-position state, the identical default Ollama model string, and the chunker's paragraph floor are grounded in that reading, not inference. I did not open `~/.superyak/private` or any reading key, per instruction. I did not read `swarm/independence.py` itself, run any code, or inspect `reading_prism.py`/the test suite beyond listing it — those are **untested**. The statistical-power concerns about the ceiling count (3 texts, 24+ trap items) are my reasoning from binomial variance, not a computed power analysis — **untested**, and worth a real calculation before registration.
