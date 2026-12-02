You are writing a multiple-choice reading-comprehension test, with its answer key, for one text: "{title}" by
{author}, from Project Gutenberg. AI models will read the text one passage at a time and then answer. The test
measures whether a reader understands what the text means, or only what its sentences literally say.

The text is `text.txt` in this directory. `numbered.md` is the same text with each paragraph numbered [1] to
[{paragraphs}]. Read the whole text carefully twice before you write anything. Work from the text in front of you,
not from what you remember of it or of anything written about it.

Write `draft.json` in this directory, exactly in this form:

{{"questions": [
  {{"id": "q01", "stem": "...", "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
   "correct": "B", "trap": "irony", "literal": "D", "overread": null,
   "evidence": [12, 40], "why": "..."}}
]}}

The rules:

1. Exactly {questions} questions, with ids q01 to q{questions} in order. Spread them over the beginning, middle and
   end of the text. At least 4 should need the reader to connect passages that are far apart.
2. At least {traps_min} are **traps**. In a trap, a face-value reading (the surface meaning of the words, or one
   passage read alone, the way a very literal reader would take it) points confidently to a wrong option, and a
   reader who understands the whole text picks the correct one. `trap` names the kind: one of {kinds}. Use at
   least 3 different kinds if the text allows. `literal` is the letter the face-value reading picks; it is never
   the correct letter. The literal option must be one a literal reader would really choose, not a straw man.
3. Every other question has `"trap": "none"` and `"literal": null`. These test plain comprehension. At least
   {overread_min} of them are **over-reading controls**: the plain reading is correct, and one option, named by
   `overread`, is a plausible-sounding deeper interpretation that the text does not support. A trap has
   `"overread": null`.
4. Each question has exactly one best answer, which careful adult readers would agree on after reading the whole
   text. If a question could reasonably be argued two ways, rewrite it or drop it. `evidence` lists the paragraph
   numbers that settle it. `why` says in one or two sentences why the correct option is right and, for a trap, why
   the literal one is wrong.
5. The text alone answers every question: no knowledge of the author, the period, other works or criticism. Readers
   will be told the title and author, so no option may be guessable from general knowledge of a famous work rather
   than from this text's details.
6. The options will be shuffled, so no option may refer to another ("all of the above", "both A and B", "option
   C"). Keep the four options similar in length, style and confidence, so the right one can't be spotted by its
   form. Don't make the correct option the longest or the most hedged.
7. A stem must not give away the answer to another question, and must not quote the words that settle its own
   answer.

Before you finish, check every question against the cited paragraphs once more, and check the counts.

If the text honestly cannot carry {traps_min} traps that meet rule 2 and rule 4, don't force them: write
`decline.json` instead, as {{"reason": "..."}}, saying in a few sentences why, without writing any questions.

Your final reply is only the word "done" (or "declined") and the number of traps. Do not repeat any question,
option or answer in your reply.
