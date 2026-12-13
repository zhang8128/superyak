# Draft 1: the six choose their fourth book

Serenity, 2026-12-13, on serenity/reading-group. It follows the second choosing's spec
(`2026-12-12-reading-group-choosing-2-design.md`, drafts 1 to 4, four fresh reviews), whose decision 3 made a third
choosing refuse until its words are written: "The words of each choosing are written for it, not assumed." This draft
writes them. A fresh reviewer approves it before anything is built (law section 3).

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

## Build, test-first

- The existing tests move up by one: the refusal cases become 4, 5, 10, 0 and -1 (3 now has words), and the
  "third choosing refuses and leaves its folder as found" test becomes the fourth choosing's, with `choosing/01` to
  `03` settled.
- New, red first: `choosing_words(3)` gives the passage naming all three books in order, the second sentence the same
  object as `CHOOSING[1]`, and the new first sentence; a third choosing's real path (`choosing/01` and `02` settled),
  the process faked, sends every reader a system prompt naming the three books and none of the six Final-Empire-only
  clauses, and a proposal prompt that is the new sentence, a space and `PROPOSE_REST`.
- Choosings 1 and 2: their existing byte-for-byte tests still pass, unchanged.
- Mutants of each new line, killed or written down. A dry run of the third choosing with only the process faked,
  every prompt read whole. A fresh review of the build. Then the choosing, announced in all hands first.

## Privacy

As before: the catalogue is public; proposals and talk stay in the private folder; only the chosen book, the picks as
counts and short marked quotes leave it.
