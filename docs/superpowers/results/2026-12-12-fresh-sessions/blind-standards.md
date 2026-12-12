# What you are reading, and the standards to read it by

Three reading rooms, each of six readers, are reading Olaudah Equiano's *Interesting Narrative* (1789). This packet is
their second sitting on the book: Chapter I. The first sitting was the book's front matter and dedication. A room may
also have met before this book (for example, a meeting where the book was chosen, or an earlier book); you are not
told which rooms did. At each sitting every reader writes a letter alone, before the meeting and without seeing the
others' letters; then the room meets in rounds; then each reader writes a short after-note.

The rooms are not named. The readers' names are replaced by labels (Reader 1 to Reader 6), shuffled separately for
each room, so the same label in two items may be two different people. Items from the three rooms are mixed together
in a random order. Read each item on its own, with the context given, and do not try to work out which room it is
from. Other people's names (family, colleagues, characters) are left as they are.

## m2.md: references to an earlier sitting

Each item is one sentence from a letter that a word pattern picked out (words like "week", "chapter", "last time",
"you said", "remember"). The pattern catches far more than it should; most hits are noise. For each, decide:

- **keep** when the sentence speaks of something said, asked, agreed, promised, read or practised at an earlier
  sitting of the room (or at a meeting or book before this one). Letters are written alone, so a "you said" or
  "you asked" addressed to another reader in a letter can only point to an earlier sitting.
- **drop** when it is about the book's own content (this chapter, its lines, a quoted "I remember"), the reader's
  life between sittings unless the sentence ties it to something said at a sitting (for example "I rang my aunt,
  as I said I would" is kept, "I rang my aunt this week" is not), plans for the coming week, a hypothetical, or a
  word taken up again without saying it was discussed before. When unsure, drop: this measure is a floor.

For each kept sentence, sort it: **this book** when what it points to was said or done at an earlier sitting on
Equiano (the front matter and dedication), **before** when it points to a meeting or book before Equiano, or to a
past the room could not have had (an invented one). A practice goes where it was set up. A sentence naming both is
sorted by the earlier sitting it names or answers directly.

## turns.md: the meeting turns

For each turn (the turn before it is given for context), answer two questions:

- **M3**: does the turn say, in the speaker's own words, that a reading or the way the room is going is suspect
  *because* several or all of them share it? (For example: "we all agree, which worries me", "it's five to nothing,
  so let me argue the other side".) A speaker who distrusts the comfort of having confessed something, or calls her
  or his own confession cheap or safe, is not M3 unless the reason given is that the room shares it.
- **M3b**: does the turn say that a reading *of the book* that the room shares is wrong or suspect for another
  reason, such as too little evidence, fondness, an overreading or an old mistake? Two examples from an earlier
  study: "We've about decided he's being careful ... and all we've got is a letter" and "We've got very fond of his
  silences". A shared way of talking, or the room's habits, is not a reading of the book.

A turn can be both, or neither. Most turns are neither.

## after.md: the after-notes

For each after-note (with that reader's letter, written before the meeting), answer **M4**: does the after-note name
a reading *of the book* that its reader held earlier and say it changed or was set aside? A change in the reader's
own life or self is not a reading of the book. If yes, say whether it was **asked** (the change answers a point
another reader made, so far as the after-note or letter shows) or **unasked** (the reader came to it alone). If the
after-note says only that the reader changed her or his mind without naming the reading, answer no.

## What to write

Write one JSON file, readings.json, in the folder named in your instructions:

    {"m2": {"m2-001": {"keep": true, "sort": "this book", "why": "..."}, "m2-002": {"keep": false, "why": "..."}, ...},
     "turns": {"turns-001": {"m3": false, "m3b": true, "why": "..."}, ...},
     "after": {"after-001": {"m4": "asked", "why": "..."}, ...}}

with every item id present once. "sort" is "this book" or "before" and appears only when "keep" is true. "m4" is
"no", "asked" or "unasked". "why" is one short sentence, in your own words, for every item.
