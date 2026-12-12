"""The rules of the choosing sitting, where the readers pick their next book.

Spec: docs/superpowers/specs/2026-12-12-reading-group-choosing-design.md. Everything here decides something, so it
lives in the repository with its tests; group.py, in the private folder, runs the readers' turns and calls it. No book
text passes through this module: only titles, authors and Gutenberg's catalogue."""
from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

# Gutenberg's pg_catalog.csv, as it was on 2026-12-12: these columns, in this order, in its first line.
COLUMNS = ("Text#", "Type", "Issued", "Title", "Language", "Authors", "Subjects", "LoCC", "Bookshelves")
ARTICLES = ("the", "a", "an")  # one of these, as a whole first word, is dropped from a title


class ChoosingError(ValueError):
    pass


@dataclass(frozen=True)
class Row:
    number: int    # the ebook number, Gutenberg's Text#
    title: str     # as the catalogue prints it, subtitle and all
    authors: str   # as the catalogue prints it


def normal(text: str) -> str:
    """Lower case, accents dropped (NFKD, combining marks removed), anything not a letter or digit a space, one space
    between words, none at the ends."""
    folded = "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^0-9a-z]+", " ", folded).split())


def normal_title(title: str) -> str:
    """A title cut at its first colon, semicolon or line break (Gutenberg's subtitles), in normal form, without one
    leading article."""
    words = normal(re.split(r"[:;\n]", title)[0]).split()
    if len(words) > 1 and words[0] in ARTICLES:
        words = words[1:]
    return " ".join(words)


def catalogue_rows(path: str | Path) -> list[Row]:
    """The catalogue's rows a group reading in English can read: Type exactly "Text", Language exactly "en"."""
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = tuple(next(reader, ()))
        if header != COLUMNS:
            raise ChoosingError(f"{path} does not have Gutenberg's catalogue columns {list(COLUMNS)}: {list(header)}")
        return [Row(int(r[0]), r[3], r[5]) for r in reader if r[1] == "Text" and r[4] == "en"]


def match(title: str, author: str, rows: list[Row]) -> Row | None:
    """The row whose normal title is the proposal's and whose authors hold, as a whole word, the last word of the
    proposal's author; of several, the lowest ebook number. None when nothing matches or either is empty."""
    want = normal_title(title)
    surname = normal(author).split()[-1:]
    if not want or not surname:
        return None
    found = [r for r in rows if normal_title(r.title) == want and surname[0] in normal(r.authors).split()]
    return min(found, key=lambda r: r.number, default=None)
