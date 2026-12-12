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
# Gutenberg's other places for a subtitle, a volume or a part, besides the colon, semicolon and line break that
# normal_title cuts at: a comma, a full stop, ! or ?, an opening bracket, an em dash.
SUBTITLE_MARKS = re.compile("[,.!?(" + chr(0x2014) + "]")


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


def whole_title(title: str) -> str:
    """A title whole, in normal form, without one leading article."""
    words = normal(title).split()
    if len(words) > 1 and words[0] in ARTICLES:
        words = words[1:]
    return " ".join(words)


def normal_title(title: str) -> str:
    """A title cut at its first colon, semicolon or line break (Gutenberg's subtitles), in normal form, without one
    leading article."""
    return whole_title(re.split(r"[:;\n]", title)[0])


def heads(title: str) -> set[str]:
    """A title cut at each of its SUBTITLE_MARKS, and whole: each a whole_title, none empty."""
    ends = [m.start() for m in SUBTITLE_MARKS.finditer(title)] + [len(title)]
    return {h for h in (whole_title(title[:k]) for k in ends) if h}


def catalogue_rows(path: str | Path) -> list[Row]:
    """The catalogue's rows a group reading in English can read: Type exactly "Text", Language exactly "en"."""
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = tuple(next(reader, ()))
        if header != COLUMNS:
            raise ChoosingError(f"{path} does not have Gutenberg's catalogue columns {list(COLUMNS)}: {list(header)}")
        return [Row(int(r[0]), r[3], r[5]) for r in reader if r[1] == "Text" and r[4] == "en"]


def wanted(title: str, author: str) -> tuple[str, str] | None:
    """What a proposal is matched by: its normal title and the last word of its normal author; None if either is
    empty."""
    want, surname = normal_title(title), normal(author).split()[-1:]
    return (want, surname[0]) if want and surname else None


def match(title: str, author: str, rows: list[Row]) -> Row | None:
    """The row whose authors hold, as a whole word, the last word of the proposal's author, and whose normal title is
    the proposal's. Failing that (the second look, 2026-12-12), such a row one of whose heads is the proposal's whole
    title, or whose whole title is one of the proposal's heads: a subtitle after a comma, a volume, a title Gutenberg
    breaks over two lines. Of several, the lowest ebook number. None when nothing matches or either is empty."""
    w = wanted(title, author)
    if w is None:
        return None
    want, surname = w
    by = [r for r in rows if surname in normal(r.authors).split()]
    found = [r for r in by if normal_title(r.title) == want]
    if not found:
        whole, own = whole_title(title), heads(title)
        found = [r for r in by if whole in heads(r.title) or whole_title(r.title) in own]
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


def match_file(title: str, author: str, files: dict) -> str | None:
    """The key of a book Andy gave as a file (an entry of reading.books.BOOKS) that one of its titles and its author
    match by the catalogue's rule; of several, the first key in sorted order."""
    w = wanted(title, author)
    if w is None:
        return None
    want, surname = w
    for key in sorted(files):
        entry = files[key]
        if want in {normal_title(t) for t in entry.titles} and surname in normal(entry.author).split():
            return key
    return None


def look_up(title: str, author: str, rows: list[Row], files: dict) -> tuple[tuple, str]:
    """A proposal's key and the line the readers see under it. Andy's files count first (each is pinned and measured
    already), then the catalogue: ("file", its key), ("gutenberg", its ebook number), or ("not found", its normal title,
    the last word of its normal author). A proposal is one read_book_line accepted; one with nothing to match is
    refused."""
    w = wanted(title, author)
    if w is None:
        raise ChoosingError(f"a proposal needs a title and an author with something in normal form: {title!r}, "
                            f"{author!r}")
    key = match_file(title, author, files)
    if key is not None:
        entry = files[key]
        return ("file", key), f"available: Andy's file {key}, {entry.titles[0]}, {entry.author}"
    row = match(title, author, rows)
    if row is not None:
        shown = " ".join(row.title.split())  # a title on two lines, shown on one
        return ("gutenberg", row.number), f"available: Gutenberg #{row.number}, {shown}, {row.authors}"
    return ("not found", *w), "not available: not found in the catalogue or Andy's files"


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


LIST_CAP = 20  # the author's titles a second try shows at most (spec draft 3, step 2)


def author_titles(title: str, author: str, rows: list[Row], cap: int = LIST_CAP) -> list[str]:
    """The catalogue's titles by authors named like the proposal's, for a second try (spec draft 3, step 2): the rows
    whose normal authors hold, as a whole word, the last word of the proposal's normal author, scored by the number of
    distinct words their whole_title shares with the whole_title of the title given; highest first, then lowest ebook
    number. At most `cap` lines, each as the check shows a row, then how many more, by the author's last word as
    given. Empty when the catalogue has none."""
    w = wanted(title, author)
    if w is None:
        raise ChoosingError(f"the author's titles need a title and an author with something in normal form: {title!r}, "
                            f"{author!r}")
    given = set(whole_title(title).split())
    by = sorted((r for r in rows if w[1] in normal(r.authors).split()),
                key=lambda r: (-len(given & set(whole_title(r.title).split())), r.number))
    lines = [f"Gutenberg #{r.number}, {' '.join(r.title.split())}, {r.authors}" for r in by[:cap]]
    if len(by) > cap:
        lines.append(f"and {len(by) - cap} more by authors named {author.split()[-1]}")
    return lines


NO_PROPOSAL = "its first line is not BOOK: <title> | <author>"


def opening(entries: list[tuple[str, str, str | None]]) -> str:
    """What the talk opens with, as one entry from the check that every reader hears whole (meeting() never plays a
    reader's own entries back to it). Each entry is (reader, reply, the check's line), the line None for a reply that
    is no proposal; in the readers' order."""
    parts = []
    for reader, reply, line in entries:
        proposal = read_book_line(reply) is not None
        if proposal != (line is not None):
            raise ChoosingError(f"{reader}: the check's line goes with a proposal and only with one")
        said = reply.strip() or "(said nothing)"
        name = reader.capitalize()
        if proposal:
            parts.append(f"{name} proposes:\n\n{said}\n\nThe check: {line}")
        else:
            parts.append(f"{name}'s reply is not a proposal ({NO_PROPOSAL}):\n\n{said}")
    return "\n\n".join(parts)


def numbered(available: list[tuple[tuple, str, list[str]]]) -> str:
    """The books the picks turn shows, 1 for the first, in proposal order: each (key, the check's line, who proposed
    it). Only an available book (found in Andy's files or the catalogue) can be numbered."""
    shown = []
    for n, (key, line, who) in enumerate(available, start=1):
        if key[0] not in ("file", "gutenberg") or not who:
            raise ChoosingError(f"only an available book, with who proposed it, is numbered: {key}, {who}")
        names = [w.capitalize() for w in who]
        by = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        shown.append(f"{n}. {line.removeprefix('available: ')} (proposed by {by})")
    return "\n".join(shown)
