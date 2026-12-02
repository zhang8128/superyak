# Review of draft 7 (`8bfe74cf`) of the reading group design

A fresh reviewer agent, started on the Mac on 2026-12-02 for draft 7 alone, took no part in writing it or in reviews
1 to 3. It worked read-only, read Engram's code without running it, opened no book, key or private folder, and ran no
code. Its verdict, whole, as it returned it:

---


# Verdict: APPROVE WITH CHANGES

Draft 7's pivot — dropping the tool-less-reader design that silently switched Engram off, and replacing six drafts' group/C0-C3 apparatus with a clean M0-M5 memory-arm design — is the right response to "remember this is a test of the memory system." The shared-reading-pass idea (M0-M3) is a sound way to isolate memory-at-answer-time from everything else, and the carried-forward machinery (evidence quotes, key-checker, surface/over-reader controls, no-text control, private-folder and quotation rules) is intact and consistent with draft 6. But several things the draft asserts are either not true as written, not specified precisely enough to build against, or dropped from draft 6 without comment, and at least one structural problem (far questions at the first checkpoint) would silently distort the first thing the shakedown reports.

## Required changes

1. **Every arm, including M0, is given the current unit's full text at question time.** The draft states this plainly ("with the current unit's text, the question, and the arm's memory"). Since near questions (answer in unit k) are answerable from that text alone, no arm's memory contributes anything on near items — near accuracy cannot discriminate memory methods. State this explicitly and report near accuracy as a reading-floor sanity check, not as a distance-sensitivity measure, or a reader of the shakedown's numbers will misread flat near-accuracy as "memory doesn't matter."

2. **"Far" is unavailable at the first checkpoint.** At the checkpoint after unit 3 (k=3), far is "k-4 or earlier" = unit −1 or earlier, which does not exist; middle (k-1 to k-3 = units 2,1,0) also has only two real units (1,2) to draw from, not three. The stated 6/7/7 split, hedged only by "where the book allows," doesn't say what it resolves to here. Say explicitly what checkpoint 1's achievable distribution actually is (effectively 6 near / up to 7 middle from 2 units / 0 far), and that the primary far-question contrast for Mistborn only gets support from checkpoints 2 and 3 — and scope the same expectation for the eventual Gutenberg novel's first checkpoint.

3. **M3's "only the ranking differs" claim is not enforced against two Engram defaults.** Reading `recall()` in `server.py`: `uninvited` defaults to 3 (random distant memories, tagged `"uninvited": True`, appended to the ranked list — not "best first"), and `max_results` defaults to 20 (a hard cap below the token budget B if notes are short). Neither is mentioned in the draft. Unless the harness explicitly passes `uninvited=0` and a `max_results` sized to B, M3's candidate list is neither purely ranked nor guaranteed to reach B, undermining "same notes, same budget, only ranking differs." Specify the exact `recall()` call (uninvited=0, max_results set from B, layer/lane) and test it.

4. **The retrieval query text for M2/M3 is unspecified.** "Ranked/recalled against the question" doesn't say whether the query is the bare stem or stem+options. If the correct option's own wording is in the query, BM25/Engram retrieval could be aided by keyword echo from the answer itself — a different, easier task than real use, inflating both retrieval arms' numbers in a way a results reader would misread as genuine comprehension-aware retrieval. State exactly what text is used as the query.

5. **The key/reader machine boundary is unresolved and in tension.** Every reader runs "through `claude -p` on Tardis," while the key's placement is still pending Andy's word ("he has been asked at the Pi's terminal"). If the key lands on Tardis too, draft 6's isolation argument (key-writer on a machine no reader runs on) is gone, and this draft's "no key exists on a reader's machine" line doesn't say how that holds if Tardis ends up holding both. State plainly that the key cannot sit on Tardis once Tardis runs every reader, or specify the isolation mechanism if it must.

6. **Draft 6's exact-bytes cross-machine check is dropped without comment.** Draft 6 required the unit-text producer and the key-writer to match `reading.texts` output by sha256 before any key is written, with library versions recorded and a mismatch stopping keying — one of Tardis's own settled asks. Draft 7's "Where the keys live" section doesn't restate it, though reading and key-writing may again run on different machines once Andy answers. Carry it forward or say explicitly why it's superseded.

7. **M5-vs-M1 isn't actually a same-budget comparison, but it's listed as a "primary contrast" under a primary question framed as "at the same memory budget."** M5's tool-driven remember/recall usage is uncapped. The draft's own M5 description ("tests the product as shipped, not one stage of it") already concedes this — make it explicit that M5-vs-M1 answers a different (product-level) question than the literal same-budget claim, so it isn't read as confirming or refuting that claim.

8. **The per-checkpoint trap/over-reading minimums are materially lower than drafts 1-6's settled per-text minimums** (≥6/20 traps and ≥3/20 over-reading here, versus ≥12/20 traps and ≥4 written/≥3 validated before) — a real change, not something that simply "holds." Say so and justify the lower density under the new distance-stratified structure, or raise it.

## Optional suggestions

1. Separate, in text, the no-text control's purpose (contamination screening — does the model already know this book) from M0's purpose (the in-design floor — how much does any memory add over none); they look similar but answer different questions.
2. State how a Gutenberg novel's chapters get mechanically split from plain text (`reading.texts` already does this for Mistborn's epub spine; the plain-text case isn't described).
3. `remember()` refuses content under 10 characters and runs a permissions gate (`_keep_decision`) that can silently reject a store; add a round-trip test (count of notes written equals count stored), not just "recall returns only the run's own ids."
4. State what the harness reports for a checkpoint with no eligible prior notes (checkpoint 1 for M2/M3), so an empty-memory arm isn't scored indistinguishably from a populated one.

## What I checked, and how

Read draft 7 in full; read draft 6 (`git show 31d288cc:...`) and all three prior reviews in full to confirm what was "settled" and compare it against draft 7's carryforwards (items 5, 6, 8 above are gaps found this way). Read `engram/server.py` (`recall()`, `remember()`, `attach_neighbors`/`attach_default`), `config.py` (`ENGRAM_HOME`/`DB_PATH` resolution), `neighbors.py`, and `lighthouse_receiver_config.py` to confirm, in code: a fresh `ENGRAM_HOME` has no `.engram/instances/<name>/lighthouse-receiver.toml`, so crossing is off by default with no extra flag needed (confirmed); `remember()` stores a `uuid4()` as `episode_id`, and `recall()` returns that same id as each result's `"id"`, so recall ids are checkable one-to-one against a run's own stored notes (confirmed). The near-question and far-at-checkpoint-1 findings are derived directly from the draft's own text and arithmetic, not from code.

**Untested:** whether the Gutenberg catalog, once reachable, actually yields enough "Science fiction, not Short stories, 30-100k word" candidates (Gutenberg was reported down); Tardis's actual sandboxing of `claude -p` (taken as asserted from room message `b14a8b01`); the not-yet-built `reading/` module's real behavior, since this is a design review and the harness doesn't exist yet. I did not open `~/.superyak/private`, any book, or any key, and ran no code.
