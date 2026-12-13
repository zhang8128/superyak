"""Each book's committed unit rule, pinned to the sha256 of the file it was measured on.

The rules hold structure only (headings, a divider, an end marker), never a book's text. A file whose sha256
differs is refused, so a different edition is never split by a rule measured on another."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from reading.texts import Rule, TextError, Unit, read_epub, units


@dataclass(frozen=True)
class Book:
    source_sha256: str
    rule: Rule
    dropped_words: int   # words outside any paragraph, measured: the same file and parser always drop the same
    titles: tuple[str, ...] = ()   # the names a reader may give it, for the choosing sitting's look-up
    author: str = ""
    labels: tuple[str, ...] = ()   # what a sitting calls each unit, one per heading; The Final Empire keeps its own


BOOKS: dict[str, Book] = {
    # Brandon Sanderson, Mistborn: The Final Empire (2006), Andy's copy. Measured 2026-12-02: one spine document;
    # a contents page lists the headings first; the reading begins at the half-title "MISTBORN", whose epigraph
    # precedes the Prologue; headings are bare paragraphs; parts have title pages; an appendix, "ARS ARCANUM",
    # follows the epilogue; each chapter's epigraph is printed before its number. Dropped: four stray "1"s and two
    # documents' head titles ("cover", "page-1"). Its text never enters this repository.
    "final-empire": Book(
        "3bc08c04608236a68557f9f80cd5fc5b606ec54b58bdc59713724837be12a633",
        Rule(headings=("PROLOGUE",) + tuple(str(n) for n in range(1, 39)) + ("EPILOGUE",),
             divider=r"PART [A-Z]+", end="ARS ARCANUM", start="MISTBORN", epigraph_before=True),
        dropped_words=6,
        # "Mistborn: The Final Empire" cuts at its colon to "mistborn", so both names are listed.
        titles=("The Final Empire", "Mistborn"),
        author="Brandon Sanderson",
    ),
    # Olaudah Equiano, The Interesting Narrative (1789), Gutenberg #15399's EPUB3, chosen by the readers on 2026-12-12.
    # Measured 2026-12-12: the reading begins at the title page ("WRITTEN BY HIMSELF"), its epigraph, imprint and the
    # dedication to Parliament (unit 1); the list of subscribers, the contents and "THE LIFE, &c." are dropped up to
    # chapter I, whose heading alone is spelt out; chapter IX's heading has no full stop; each chapter's footnotes
    # follow it; the volume II title page's epigraphs follow "END OF THE FIRST VOLUME." in chapter VI, as on the page;
    # the end is Gutenberg's note after chapter XII's footnotes. Dropped: Gutenberg's licence (2,661 words) and 48 of
    # head titles and its start and end markers. No titles or author: it is a Gutenberg book, never Andy's file.
    "equiano": Book(
        "7179ce6c76904a453e3db4a35755e2b1563c88b5febee47bf8de565772b31eb2",
        Rule(headings=("THE INTERESTING NARRATIVE OF THE LIFE OF OLAUDAH EQUIANO, OR GUSTAVUS VASSA, THE AFRICAN. "
                       "WRITTEN BY HIMSELF.", "CHAPTER I.")
             + tuple(f"CHAP. {n}." for n in ("II", "III", "IV", "V", "VI", "VII", "VIII")) + ("CHAP. IX",)
             + tuple(f"CHAP. {n}." for n in ("X", "XI", "XII")),
             divider=r"LIST of SUBSCRIBERS\.",
             end="New original cover art included with this eBook is granted to the public domain."),
        dropped_words=2709,
        labels=("the title page and the dedication",)
        + tuple(f"Chapter {n}" for n in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")),
    ),
    # Selma Lagerloef (so the edition spells her), Jerusalem (1901), Velma Swanston Howard's translation, Gutenberg
    # #15837's EPUB3, chosen by the readers on 2026-12-12 at their second choosing. Measured 2026-12-12: Gutenberg's
    # header, the title page, the contents and Henry Goddard Leach's Introduction come first and are dropped up to
    # chapter I (the Introduction tells the plot ahead: choosing-2 spec, draft 3, decision 1, and review 3); Book One's
    # title "THE INGMARSSONS" precedes chapters "I" to "IV"; Books Two and Three head each chapter by its title alone;
    # "BOOK TWO" and "BOOK THREE" stand alone before their first chapters; the end is the licence's heading after the
    # last chapter's last line. Dropped: 2,663 words outside any paragraph. Units: 20, 77,756 words. No titles or
    # author: it is a Gutenberg book, never Andy's file.
    "jerusalem": Book(
        "6cd55710d2c19bfff41e6eabe35c42247b4cba933db1c17b99aa4e6ef7583cc1",
        Rule(headings=("I", "II", "III", "IV", "AT THE SCHOOLMASTER'S", '"AND THEY SAW HEAVEN OPEN"',
                       "KARIN, DAUGHTER OF INGMAR", "IN ZION", "THE WILD HUNT", "HELLGUM", "THE NEW WAY",
                       'LOSS OF "L' + "'" + 'UNIVERS"', "HELLGUM'S LETTER", "THE BIG LOG", "THE INGMAR FARM",
                       "HOEK MATTS ERICSSON", "THE AUCTION", "GERTRUDE", "THE DEAN'S WIDOW",
                       "THE DEPARTURE OF THE PILGRIMS"),
             divider=r"BOOK (TWO|THREE)",
             end="THE FULL PROJECT GUTENBERG\u2122 LICENSE"),
        dropped_words=2663,
        labels=tuple(f"Book One: The Ingmarssons, chapter {n}" for n in ("I", "II", "III", "IV"))
        + tuple("Book Two: " + t for t in ("At the Schoolmaster's", '"And They Saw Heaven Open"',
                                           "Karin, Daughter of Ingmar", "In Zion", "The Wild Hunt", "Hellgum",
                                           "The New Way"))
        + tuple("Book Three: " + t for t in ('Loss of "L' + "'" + 'Univers"', "Hellgum's Letter", "The Big Log",
                                             "The Ingmar Farm", "Hoek Matts Ericsson", "The Auction", "Gertrude",
                                             "The Dean's Widow", "The Departure of the Pilgrims")),
    ),
    # Mary Prince, The History of Mary Prince, a West Indian Slave, Related by Herself (1831), with Thomas Pringle's
    # preface, supplement and notes and the narrative of Louis Asa-Asa; Gutenberg #17851's EPUB3, chosen by the readers
    # on 2026-12-13 at their third choosing. Measured 2026-12-13: the title page opens unit 1 with the preface; her
    # History has no chapters and is cut where she is sold or carried somewhere new; the Supplement is cut where
    # Pringle turns to his witnesses; the 28 notes, gathered under "FOOTNOTES:", follow the units that cite them.
    # Every heading is kept, the book's own line opening its unit (choosing-3 spec, drafts 3 to 5). Dropped: 2,678
    # words outside any paragraph. No titles or author: it is a Gutenberg book, never Andy's file.
    "mary-prince": Book(
        "352008e2477bf88c39a791a76675a2145c1baa811bbbd9a6cbeef7142a2acd3a",
        Rule(headings=("THE", "THE HISTORY OF MARY PRINCE, A WEST INDIAN SLAVE.", "My new master was a Captain I",
                       "We were nearly four weeks on the voyage", "Mr. Wood took me with him to Antigua",
                       "About this time my master and mistress were going to England", "SUPPLEMENT",
                       "Here perhaps we might safely leave the case", "NARRATIVE OF LOUIS ASA-ASA,"),
             kept=("THE", "THE HISTORY OF MARY PRINCE, A WEST INDIAN SLAVE.", "My new master was a Captain I",
                   "We were nearly four weeks on the voyage", "Mr. Wood took me with him to Antigua",
                   "About this time my master and mistress were going to England", "SUPPLEMENT",
                   "Here perhaps we might safely leave the case", "NARRATIVE OF LOUIS ASA-ASA,"),
             notes="FOOTNOTES:", end="THE FULL PROJECT GUTENBERG\u2122 LICENSE"),
        dropped_words=2678,
        labels=("the title page and the editor's preface",)
        + tuple(f"her History, part {n} of 5" for n in range(1, 6))
        + ("the editor's Supplement, part 1 of 2", "the editor's Supplement, part 2 of 2",
           "the Narrative of Louis Asa-Asa"),
    ),
    # Joseph Conrad, Heart of Darkness; Gutenberg #219's EPUB3, chosen by the readers on 2026-12-13 at their fourth
    # choosing. Measured 2026-12-13: three chapters headed I, II and III, of 50, 32 and 37 passages, cut into seven
    # parts where Marlow's tale turns, each at most 20 passages: a reader's context grows 1,770 tokens a passage and
    # the whole first chapter projects past anything run (choosing-4 spec, drafts 3 and 4). The bare chapter
    # headings are dropped; the four cuts are kept, their paragraphs opening their units. The end is Gutenberg's
    # cover-art note. Dropped: 2,673 words outside any paragraph. No titles or author: it is a Gutenberg book, never
    # Andy's file.
    "heart-of-darkness": Book(
        "a84116057e8194246e5121c7fa7b4c87d67deab11e08d4058f0f618fe8352d7e",
        Rule(headings=("I", "\u201cI left in a French steamer",
                       "\u201cMy first interview with the manager was curious.", "II",
                       "\u201cIt developed itself, I should say,", "III", "\u201cWhen next day we left at noon"),
             kept=("\u201cI left in a French steamer", "\u201cMy first interview with the manager was curious.",
                   "\u201cIt developed itself, I should say,", "\u201cWhen next day we left at noon"),
             end="New original cover art included with this eBook is granted to the public domain."),
        dropped_words=2673,
        labels=tuple(f"chapter I, part {n} of 3" for n in range(1, 4))
        + tuple(f"chapter II, part {n} of 2" for n in range(1, 3))
        + tuple(f"chapter III, part {n} of 2" for n in range(1, 3)),
    ),
    # George MacDonald, The Princess and the Goblin (1872); Gutenberg #708's EPUB3, chosen by the readers on 2026-12-13
    # at their fifth choosing. Measured 2026-12-13: Gutenberg's header, the title page and "CONTENTS" are dropped up to
    # "CHAPTER 1"; thirty-two chapters headed "CHAPTER 1" to "CHAPTER 32", each followed by its title paragraph, which
    # opens the unit as the page does; read one chapter a sitting, 2 to 14 passages, under the measured ceiling
    # (choosing-5 spec, drafts 3 and 4); the end is the licence's heading. Dropped: 2,838 words outside any paragraph.
    # No titles or author: it is a Gutenberg book, never Andy's file.
    "princess-and-the-goblin": Book(
        "ad1f1187678d1fd875a746c2935241ccad8accbb72e7af29da3042b691ab57fe",
        Rule(headings=tuple(f"CHAPTER {n}" for n in range(1, 33)), end="THE FULL PROJECT GUTENBERG\u2122 LICENSE"),
        dropped_words=2838,
        labels=tuple(f"chapter {n}" for n in range(1, 33)),
    ),
}


def book_units(key: str, path: str | Path) -> list[Unit]:
    """The book's units from its file, one per heading, after checking the file is the one its rule was measured on."""
    book = BOOKS.get(key)
    if book is None:
        raise TextError(f"no book {key!r}; the books are {sorted(BOOKS)}")
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if digest != book.source_sha256:
        raise TextError(f"{path} has sha256 {digest}, not {book.source_sha256}, the file {key!r} was measured on")
    parsed = read_epub(path)
    if parsed.dropped_words != book.dropped_words:
        raise TextError(f"{key!r}: the parse dropped {parsed.dropped_words} words, "
                        f"not {book.dropped_words} as measured")
    return units(parsed.paragraphs, book.rule, parsed.quotes)
