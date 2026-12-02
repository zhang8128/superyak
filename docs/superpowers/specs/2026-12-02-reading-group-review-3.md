# Review of draft 5 (`a90142c8`) of the reading group design

A fresh reviewer agent, started on the Mac on 2026-12-02 for draft 5 alone, took no part in writing it or in reviews
1 and 2. It worked read-only, opened no book, key or private folder, and ran no code. Its verdict, whole, as it
returned it:

---

# Verdict: APPROVE WITH CHANGES

Draft 5's three moves — starting with Mistborn as a shakedown, moving copyrighted material into private folders, and adding Tardis's exact-bytes and over-reading checks — are each the right response to what prompted them. But the draft added these pieces without going back to re-qualify older sections that state the opposite of what the new copyright carve-out requires, and it left several new mechanisms without a stated failure path. None of this is a fundamental flaw in the design; all of it is closeable text.

## Required changes

1. **Two older sections still say copyrighted material is public, contradicting the new carve-out.** "Writing, on Tardis" still states unconditionally that `questions.json` "is public," and "Grading, on Tardis" still states unconditionally that "Tardis publishes `key.json`... so anyone can recompute the scores" — both directly contradict "For Mistborn, and any text not in the public domain... `questions.json`, the key... stay in `~/.superyak/private/`... Its key is never published." A builder reading either section in isolation would commit copyrighted-adjacent material. Fix: qualify both with "for texts in the public domain."

2. **Whether unflagged Mistborn units carry a comprehension claim is unresolved.** "a flagged unit's scores carry no comprehension claim" reads as implying unflagged units' scores *do* count, but that conflicts with "the ceiling count's claims rest on the Gutenberg draw alone" and with "Then books"'s gate that a novel's chapters earn claims only when "chosen by a committed rule" — which Mistborn explicitly wasn't (it was picked because Gutenberg was down). This isn't academic: a long novel's chapters will plausibly vary in how hard the no-text control hits them, so some units will pass unflagged. State plainly that no Mistborn unit, flagged or not, supports any comprehension claim in this design.

3. **The copyright/privacy rule doesn't name lessons.** Lessons are written from a reader's own graded answers and trap kind, are themselves a logged model call, and are carried forward into later prompts — exactly the kind of content likely to quote or closely paraphrase the triggering passage. The private-folder rule lists "the text, `questions.json`, the key, and every logged prompt and reply that holds a passage" but never says lessons text for copyrighted units gets the same treatment.

4. **"Quotations kept short... never passages in full" has no enforcement mechanism.** Every other leak point in this draft is closed by something checkable (sha256 match, exact-substring evidence, byte-for-byte replay) rather than a promise. This one is still a promise — the exact standard the Boundary section says the design rejects ("enforced by construction and checkable from the record, not promised"). Say what mechanically caps or truncates quotes before anything reaches a demo page.

5. **The over-reading requirement isn't wired into the replacement/decline rule.** The draw-and-replace rule ("fewer than 8 of its traps are both supported and validated, or if the no-text control flags it") and the key-writer's decline criterion ("can't carry 12 traps") don't mention the new "at least 3... overread" requirement, and there's no stated floor for how many must be *validated* (only "at least 3" as written). Say what happens when a text can't produce 3 validated over-reading questions.

6. **It's unclear whether the length/paragraph/passage-floor filters apply to Mistborn's units.** The Draw rule skips a candidate under 2,500 or over 8,000 words, under 30 paragraphs, or under 10 passages, and replaces it with the next candidate in a shuffled pool. "Each unit is keyed and checked like a short work" doesn't say whether this filter applies to Mistborn's 39 fixed, sequential chapters — and there is no replacement pool for a chapter that fails it. State whether these filters apply to Mistborn, and if so, what happens to a failing unit.

7. **The Boundary section's strong claim doesn't carry over to copyrighted texts, and nothing says so there.** "built... from public files only... checkable from the record, not promised" is false for Mistborn, where the text and `questions.json` are private — the copyright paragraph already admits the checks then "run on Andy's machines, not by anyone," but that admission sits in a different section. Add a line at the Boundary section itself noting the guarantee degrades for copyrighted texts.

## Optional suggestions

1. Framing: calling Mistborn's expected no-text flag "a second case the control should flag" is accurate but low-value as validation — the outcome is near-certain, so it tests the pipeline's mechanics, not the control's discriminating power. Worth saying so explicitly.
2. The exact-bytes match assumes Mac and Tardis produce byte-identical output from the same commit; this depends on identical library versions on both machines for `reading.texts`'s dependencies, which isn't stated (untested here).
3. Cross-reference the copyrighted-text demo override from within the general "The demo" section, so an implementer building that section doesn't miss it.

## What I checked, and how

Read the full draft, the `30277d84..a90142c8` diff (confirming draft 5 touched only the intro, the Texts section, the Key/boundary section, and the changelog — the no-text control, ceiling count, conditions, and measures sections are untouched), and review 2's verdict in full. Re-read every carried-forward probability claim against review 2's exact-binomial corrections (0.85 not 0.86, 0.0409, ~12%, 0.9435) and confirmed by diff that those sections weren't touched, so they still hold as review 2 verified them. Traced every place "the text," `questions.json`, and `key.json` are mentioned to find the two direct contradictions in required change 1. Did not open `~/.superyak/private`, any book, or run any code; did not verify the stated Mistborn word/paragraph counts (39 units, 210,594 words, the Prologue's 4,913/150) against the actual file — these are **untested**, taken as asserted. Did not check Tardis's actual account/SSH configuration beyond what the draft states. Did not check whether `reading.texts`, `reading.grade`, or `swarm/independence.py` exist yet — the Build section reads as not-yet-built, consistent with a design spec.
