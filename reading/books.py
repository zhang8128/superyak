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
