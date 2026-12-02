# Review of draft 3 (`39e6322e`) of the reading group design

A fresh reviewer agent, started on the Mac on 2026-12-02 for draft 3 alone, took no part in writing it or in review
1. It worked read-only, opened no key and no private folder, and ran only binomial arithmetic. Its verdict, whole, as
it returned it:

---

# Verdict: APPROVE WITH CHANGES

Draft 3's core move — real Gutenberg texts plus a no-text contamination control plus a known-contaminated positive control plus moving the key-writer to Tardis — is the right response to "just use project gutenburg for books," and each piece is basically sound in isolation. But several of the new mechanisms are specified only at the level of intent, not yet at the level a reviewer could hold the eventual build to. None of these is a fundamental flaw; all are closeable before the ceiling count runs.

## Required changes

1. **The candidate list's rule isn't committable yet.** "Lesser-known works... drawn by a fixed seed from the list" names a sampling *principle*, not a fixed population: no enumerated list, no seed value, no deterministic draw/replacement order, no operational test for "lesser-known." As written, whoever assembles the actual list later could pick titles with informal knowledge of how they'd fare under the no-text control, which reintroduces exactly the researcher degree of freedom the control exists to foreclose. Fix: commit an enumerated list (ebook numbers), the seed, and a deterministic draw-and-replace rule before the key-writer touches any of them.

2. **The Tardis boundary is real progress but incomplete.** Moving key-writing off the Mac turns "the ship won't open it" from a promise into "the file doesn't physically exist here," for the *writing* step — genuine fix of review 1's required change 3. But the draft never says where `grade` runs. If grading happens on the Mac, key.json (or its content) has to travel there, which erases the whole point. Fix: state that grading runs on Tardis (or wherever the key lives), specify how hashed/committed answers reach it and how only scores return, and say whether the orchestrating ship holds any credential (SSH, shared mount) reaching Tardis's private directory — if it does, "never opens key.json" is back to a social rule, just relocated.

3. **Human-written texts change what "validated" can mean, and the draft doesn't say so.** For synthetic stories the key-writer was the author, so the correct answer was true by construction. For Gutenberg texts the key-writer is now making an after-the-fact literary-interpretation call. The surface-reader positive control checks only that a literal answer exists and differs from the keyed one — it does not check that the keyed answer is the *right* reading of an independently-authored text, and devices like "unreliable narrator" or "unsaid motive" are often genuinely contested even among expert human readers. The 12-of-20/8-validated quantity bar is probably still reachable in real short fiction (plausible, untested), but quantity was never the risk here — correctness of "correct" is. Fix: require the key-writer to cite textual evidence for the correct answer (auditable by a reviewer against the real work without exposing it to readers), or explicitly flag this as an unverified assumption wherever trap results are reported.

4. **The novel's status is now ambiguous.** Draft 2 said known books read for the demo carry "no comprehension claim." Draft 3 drops that line and instead says the novel's chapters "give the 'over time' axis within one book as well as across books" — in both the body text and the changelog — which reads as feeding registered claims, not just the public demo. Nothing says the novel's chapters go through the same no-text control, positive-control validation, and pre-committed-candidate discipline as the short works. Fix: state explicitly whether chapters are gated the same way before any chapter's answers count toward a claim, or restore the earlier disclaimer if they genuinely don't.

## Optional suggestions

1. The ceiling-count "too easy" rule states P(≥31 of 36 traps | true rate 0.90) = 0.86; the exact binomial sum is 0.8546, which rounds to 0.85. (Inherited unchanged from draft 2; doesn't change the conclusion.)
2. *A Modest Proposal* is a satirical essay, not fiction. Fine as a standalone contamination check, but say explicitly that it's exempt from the fiction-only candidate list's eligibility rules, so nobody later wonders if it's meant to be one of the three ceiling-count texts.
3. The no-text control tests cold MCQ-answering from title/author, not note-writing quality. Since C1's notes feed the C2 discussion and the lessons mechanism, a reader could write memory-inflated notes on an early passage, before the control would have caught anything. This is likely second-order, since every condition supplies the full text again at the actual answering moment (confirmed by re-reading C1: "the questions, with its notes **and the whole text**"), but it's worth naming as an open risk rather than assuming the no-text control covers it.

## What I checked, and how

Read draft 3 in full, the `e4c66b2f..39e6322e` diff isolating its actual changes, and review 1's verdict in full for continuity (draft 3 claims to carry forward all eleven required and three optional changes; the diff confirms the unrelated sections are untouched). Computed every stated probability myself with exact binomial sums (python3, no approximation), not by trusting the draft's arithmetic:
- guessing reader, P(X≥9 | n=20, p=.25) = 0.0409 — draft says 0.041, correct;
- three independent readers, 1-(1-0.0409)³ = 0.118 — draft says "about 12%", correct;
- a reader at 60% from memory, P(X≥9 | n=20, p=.6) = 0.9435 — draft says 0.943, correct;
- ceiling-count rule, P(X≥31 | n=36, p=.9) = 0.8546 and P(X≥31 | n=36, p=.7) = 0.0216 — draft says 0.86 and 0.02; the second is right, the first is off by about 0.005 (see optional suggestion 1).

I traced the "memory affects paired comparisons only through the ceiling" claim by re-reading each condition's answering step and confirmed every condition (C0, C0m, C1, and the derived C2v/C2) supplies the complete original text at the moment the graded MCQs are answered — the claim holds on the design as written, conditional on the eventual harness actually doing this.

I did not run any code beyond the arithmetic above, open any key or `~/.superyak/private`, or inspect the (not-yet-built) `reading/` module, Tardis's actual account setup, or `swarm/independence.py`. **Untested:** whether "60% from memory" is a realistic contamination level for any real Gutenberg candidate; whether 12-of-20 traps are actually findable in lesser-known 1950s/60s magazine fiction; whether Tardis's real SSH/account configuration in fact isolates `key.json` from the orchestrating ship, which required change 2 depends on.
