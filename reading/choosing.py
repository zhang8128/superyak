"""The rules of the choosing sitting, where the readers pick their next book.

Spec: docs/superpowers/specs/2026-12-12-reading-group-choosing-design.md. Everything here decides something, so it
lives in the repository with its tests; group.py, in the private folder, runs the readers' turns and calls it. No book
text passes through this module: only titles, authors and Gutenberg's catalogue."""
from __future__ import annotations

import csv
import random
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

# Gutenberg's pg_catalog.csv, as it was on 2026-12-12: these columns, in this order, in its first line.
COLUMNS = ("Text#", "Type", "Issued", "Title", "Language", "Authors", "Subjects", "LoCC", "Bookshelves")
ARTICLES = ("the", "a", "an")  # one of these, as a whole first word, is dropped from a title
SEED = 20261212  # draws a tie between books; fixed in the spec before any run
BOOK_LINE = re.compile(r"BOOK:(.*)\|(.*)")
PICK_LINE = re.compile(r"PICK:\s*([0-9]+)")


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


def first_line(reply: str) -> str:
    """A reply's first line that isn't blank, without the spaces around it."""
    return reply.strip().split("\n", 1)[0].strip()


def read_book_line(reply: str) -> tuple[str, str] | None:
    """The title and author of a proposal, from its first line, BOOK: <title> | <author> (a title holding a bar is cut
    at the last one). None, no proposal, when that line isn't there or either part has nothing in normal form."""
    found = BOOK_LINE.fullmatch(first_line(reply))
    if found is None:
        return None
    title, author = found.group(1).strip(), found.group(2).strip()
    return (title, author) if normal_title(title) and normal(author) else None


def read_pick_line(reply: str, available: int) -> int | None:
    """The number a reader picked, from its first line, PICK: <n>, n one of the 1 to `available` books shown. None, no
    pick, for anything else."""
    found = PICK_LINE.fullmatch(first_line(reply))
    if found is None:
        return None
    n = int(found.group(1))
    return n if 1 <= n <= available else None


def book_key(title: str, author: str, rows: list[Row]) -> tuple:
    """One key per book: ("gutenberg", its ebook number) when the catalogue has it, else ("not found", its normal
    title, the last word of its normal author)."""
    row = match(title, author, rows)
    if row is not None:
        return ("gutenberg", row.number)
    return ("not found", normal_title(title), normal(author).split()[-1])


def in_order(keys: list) -> list:
    """Each book once, at its first place; no proposal (None) is no book."""
    out = []
    for k in keys:
        if k is not None and k not in out:
            out.append(k)
    return out


def the_book(available: list, picks: list[int | None], proposed: list):
    """The book the group reads. `available` are the available books in proposal order, each once; `picks` are the
    readers' picks as numbers into it (1 for the first), None for no pick; `proposed` is every proposal's key. The book
    with the most picks; with no pick counted, the most proposed; a tie drawn by random.Random(SEED).choice over the
    tied books in proposal order. None when nothing is available."""
    if len(set(available)) != len(available):
        raise ChoosingError(f"each available book is listed once: {available}")
    for n in picks:
        if n is not None and not 1 <= n <= len(available):
            raise ChoosingError(f"a pick names one of the {len(available)} available books, not {n}")
    if not available:
        return None
    counts = {b: 0 for b in available}
    for n in picks:
        if n is not None:
            counts[available[n - 1]] += 1
    if not any(counts.values()):
        counts = {b: sum(1 for k in proposed if k == b) for b in available}
    most = max(counts.values())
    tied = [b for b in available if counts[b] == most]
    return random.Random(SEED).choice(tied)
