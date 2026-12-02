"""A book's units, their passages, and each unit's exact bytes (design draft 8, "Build, test-first").

Only the standard library parses, so the machine that reads and the machine that keys get the same bytes from the
same file: a unit's sha256 is what both compare before any key is written.

An epub's paragraphs are the text of its paragraph-like elements and block quotes. Text in neither is dropped and its
words counted, because converted epubs carry debris between paragraphs (The Final Empire has stray "1"s, one inside
its Prologue, that would otherwise read as chapter 1's heading).

A book is split by a committed `Rule`: an optional start marker (the reading begins there, and the text between it and
the first heading opens unit 1, as an epigraph before a prologue does), its headings in order (a heading found before
its turn is ordinary text, so a contents page before the start marker is never a heading), an optional divider (a
part's title page: it ends a unit and is dropped up to the next heading), and an optional end marker (back matter
starts there)."""
from __future__ import annotations

import hashlib
import posixpath
import re
import zipfile
import zlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Sequence

CONTAINER_NS = "{urn:oasis:names:tc:opendocument:xmlns:container}"
OPF_NS = "{http://www.idpf.org/2007/opf}"
PARAGRAPHS = {"p", "p1", "h1", "h2", "h3", "h4", "h5", "h6", "li"}   # p1: The Final Empire's typo for p, twice
QUOTES = {"blockquote"}                                              # its epigraphs: blockquote > blockquote > i
MAX_MEMBER_BYTES = 64 * 1024 * 1024   # a whole novel in one document is under 5 MB
MAX_BOOK_BYTES = 64 * 1024 * 1024     # every spine document read, together


class TextError(ValueError):
    """A book, rule or setting the harness refuses, with the reason."""


@dataclass(frozen=True)
class Rule:
    headings: tuple[str, ...]
    divider: str | None = None
    end: str | None = None
    start: str | None = None


@dataclass(frozen=True)
class Parsed:
    paragraphs: list[str]
    dropped_words: int


@dataclass(frozen=True)
class Unit:
    index: int
    title: str
    text: str
    sha256: str


def _unit(index: int, title: str, text: str) -> Unit:
    return Unit(index, title, text, hashlib.sha256(text.encode("utf-8")).hexdigest())


class _Paragraphs(HTMLParser):
    """The text of each paragraph-like element and block quote, in document order. A paragraph's start closes an open
    one, and a quote's end closes a paragraph left open inside it, as in HTML. Every state change first flushes the
    text gathered under the state before it. (A set of other blocks that also flushed, div, td and the like, changed
    none of The Final Empire's 39 unit fingerprints, so it was removed, 2026-12-02.)"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.dropped_words = 0
        self._buf: list[str] = []
        self._in_paragraph = False
        self._quotes = 0

    def _flush(self) -> None:
        text = " ".join("".join(self._buf).split())
        if text:
            if self._in_paragraph or self._quotes:
                self.out.append(text)
            else:
                self.dropped_words += len(text.split())
        self._buf = []

    def handle_starttag(self, tag: str, _attrs: Any) -> None:
        if tag == "br":
            self._buf.append(" ")
        elif tag in PARAGRAPHS:
            self._flush()
            self._in_paragraph = True
        elif tag in QUOTES:
            self._flush()
            self._quotes += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in PARAGRAPHS:
            self._flush()
            self._in_paragraph = False
        elif tag in QUOTES:
            self._flush()
            self._in_paragraph = False
            self._quotes = max(0, self._quotes - 1)   # a stray end tag must not leave a truthy -1

    def handle_data(self, data: str) -> None:
        self._buf.append(data)

    def close(self) -> None:
        super().close()
        self._flush()


def _read(z: zipfile.ZipFile, name: str, room: int) -> bytes:
    """A member's bytes, refused before unpacking if it is over the member cap or the room left in the book's."""
    try:
        info = z.getinfo(name)
    except KeyError:
        raise TextError(f"the epub has no {name!r}") from None
    if info.file_size > MAX_MEMBER_BYTES:
        raise TextError(f"{name!r} unpacks to {info.file_size} bytes, larger than {MAX_MEMBER_BYTES}")
    if info.file_size > room:
        raise TextError(f"the book unpacks to more than {MAX_BOOK_BYTES} bytes")
    try:
        return z.read(info)
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, OSError) as error:
        raise TextError(f"{name!r} cannot be unpacked: {error}") from None


def _xml(data: bytes, name: str) -> ET.Element:
    """Parse a container or package file: UTF-8 only, so no entity declaration can hide from the check below."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise TextError(f"{name!r} is not UTF-8, the only encoding this reader takes for it") from None
    if "\x00" in text:
        raise TextError(f"{name!r} holds NUL bytes, so it is not UTF-8 text (UTF-16 without a byte-order mark?)")
    if "<!ENTITY" in text:   # XML keywords are case-sensitive: "<!entity" declares nothing
        raise TextError(f"{name!r} declares entities, which an epub's container and package never need")
    try:
        return ET.fromstring(data)
    except ET.ParseError as error:
        raise TextError(f"{name!r} is not XML: {error}") from None


def epub_paragraphs(path: str | Path) -> list[str]:
    """Every paragraph of the epub's spine documents, in spine order, whitespace collapsed, empty ones dropped."""
    return read_epub(path).paragraphs


def read_epub(path: str | Path) -> Parsed:
    """The epub's paragraphs, in spine order, and the count of words outside any paragraph or quote."""
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as error:
        raise TextError(f"not a readable epub: {error}") from None
    with z:
        container = _xml(_read(z, "META-INF/container.xml", MAX_BOOK_BYTES), "META-INF/container.xml")
        rootfile = container.find(f".//{CONTAINER_NS}rootfile")
        if rootfile is None or not rootfile.get("full-path"):
            raise TextError("the container names no package file")
        opf_path = rootfile.get("full-path", "")
        package = _xml(_read(z, opf_path, MAX_BOOK_BYTES), opf_path)
        manifest_el, spine_el = package.find(f"{OPF_NS}manifest"), package.find(f"{OPF_NS}spine")
        if manifest_el is None or spine_el is None:
            raise TextError("the package has no manifest or no spine")
        manifest = {item.get("id"): item.get("href") for item in manifest_el}
        base = posixpath.dirname(opf_path)
        paragraphs: list[str] = []
        dropped, room = 0, MAX_BOOK_BYTES
        for ref in spine_el:
            idref = ref.get("idref")
            href = manifest.get(idref)
            if not href:
                raise TextError(f"the spine names {idref!r}, which the manifest does not hold")
            name = posixpath.normpath(posixpath.join(base, href))
            if name == ".." or name.startswith(("../", "/")):
                raise TextError(f"the spine names {href!r}, outside the book")
            data = _read(z, name, room)
            room -= len(data)
            try:
                html = data.decode("utf-8")
            except UnicodeDecodeError:
                raise TextError(f"{name!r} is not UTF-8") from None
            parser = _Paragraphs()
            parser.feed(html)
            parser.close()
            paragraphs.extend(parser.out)
            dropped += parser.dropped_words
        return Parsed(paragraphs, dropped)


def _check_rule(rule: Rule) -> re.Pattern[str] | None:
    if not isinstance(rule, Rule) or not rule.headings:
        raise TextError("a rule needs at least one heading")
    if any(not isinstance(h, str) or not h for h in rule.headings) or len(set(rule.headings)) != len(rule.headings):
        raise TextError("a rule's headings must be distinct, non-empty strings")
    for name in ("start", "end", "divider"):
        value = getattr(rule, name)
        if value is not None and (not isinstance(value, str) or not value):
            raise TextError(f"a rule's {name} must be a non-empty string or None, not {value!r}")
    return re.compile(rule.divider) if rule.divider else None


def units(paragraphs: Sequence[str], rule: Rule) -> list[Unit]:
    """The units the rule finds, numbered from 1, each its paragraphs joined by a blank line."""
    divider = _check_rule(rule)
    found: list[tuple[str, list[str]]] = []
    current: list[str] | None = None          # where the next ordinary paragraph goes; None drops it
    want, dropping, ended, started = 0, False, False, rule.start is None
    for text in paragraphs:
        if not started:
            if text == rule.start:
                started, current = True, []   # the lead: it opens unit 1
            continue
        if rule.end is not None and want == len(rule.headings) and text == rule.end:
            ended = True
            break
        if want < len(rule.headings) and text == rule.headings[want]:
            current = current if want == 0 and current is not None else []
            found.append((text, current))
            want += 1
            dropping = False
        elif divider is not None and found and divider.fullmatch(text):
            dropping = True
        elif current is not None and not dropping:
            current.append(text)
    if not started:
        raise TextError(f"the start marker {rule.start!r} was not found")
    if want < len(rule.headings):
        raise TextError(f"the heading {rule.headings[want]!r} was not found after {rule.headings[want - 1]!r}"
                        if want else f"the heading {rule.headings[0]!r} was not found")
    if rule.end is not None and not ended:
        raise TextError(f"the end marker {rule.end!r} was not found after the last heading")
    result = []
    for k, (title, body) in enumerate(found, start=1):
        if not body:
            raise TextError(f"the unit {title!r} has no text")
        result.append(_unit(k, title, "\n\n".join(body)))
    return result


def _target(target: Any) -> int:
    if isinstance(target, bool) or not isinstance(target, int) or target < 1:
        raise TextError(f"a passage target must be a whole number of words, 1 or more, not {target!r}")
    return target


def passages(text: str, target: int = 300) -> list[str]:
    """Consecutive whole paragraphs, packed up to `target` words; a paragraph over it is a passage by itself."""
    target = _target(target)
    out: list[list[str]] = []
    words = 0
    for paragraph in text.split("\n\n"):
        n = len(paragraph.split())
        if out and words + n <= target:
            out[-1].append(paragraph)
            words += n
        else:
            out.append([paragraph])
            words = n
    return ["\n\n".join(group) for group in out]


def join_short(us: Sequence[Unit], floor: int = 10, target: int = 300) -> list[Unit]:
    """Join each unit with fewer than `floor` passages to the next; a short last unit joins the one before."""
    floor, target = _target(floor), _target(target)
    merged: list[tuple[str, str]] = []
    pending: tuple[str, str] | None = None
    for u in us:
        if pending is None:
            title, text = u.title, u.text
        else:
            title, text = f"{pending[0]} + {u.title}", f"{pending[1]}\n\n{u.text}"
        if len(passages(text, target)) < floor:
            pending = (title, text)
        else:
            merged.append((title, text))
            pending = None
    if pending is not None:
        if not merged:
            raise TextError(f"the whole book yields fewer than the floor of {floor} passages")
        title, text = merged.pop()
        merged.append((f"{title} + {pending[0]}", f"{text}\n\n{pending[1]}"))
    return [_unit(k, t, x) for k, (t, x) in enumerate(merged, start=1)]
