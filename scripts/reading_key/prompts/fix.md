`draft.json` in this directory is a draft of a multiple-choice reading test on the text in `text.txt`
(`numbered.md` numbers its paragraphs). Read the text in full first. A checker found these problems:

{problems}

Fix each problem in `draft.json`, keeping its form and every rule below, and change nothing else that is sound.
- 20 questions, ids q01 to q20 in order; options A to D, none referring to another.
- `trap` is irony, unreliable-narrator, unsaid-motive, figurative or none; at least 12 traps.
- A trap has `literal`, the letter a face-value reading picks, never the correct one, and `"overread": null`.
- A question that is not a trap has `"literal": null`. At least {overread_min} of them have `overread`, the letter
  of a plausible over-interpretation that the text does not support, never the correct one.
- `evidence` lists paragraph numbers; `why` says why the answer is right.

Your final reply is only the word "done". Do not repeat any question, option or answer in your reply.
