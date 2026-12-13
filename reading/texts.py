"""A book's units, their passages, and each unit's exact bytes (design draft 8, "Build, test-first").

Only the standard library parses, so the machine that reads and the machine that keys get the same bytes from the
same file: a unit's sha256 is what both compare before any key is written.

An epub's paragraphs are the text of its paragraph-like elements and block quotes, and of the divs Gutenberg's EPUB3
uses for verse (each stanza a paragraph, its lines kept as " / ") and for some headings. Text in none of them is
dropped and its words counted, because converted epubs carry debris between paragraphs (The Final Empire has stray
"1"s, one inside its Prologue, that would otherwise read as chapter 1's heading) and Gutenberg's licence sits in
plain divs.

A book is split by a committed `Rule`: an optional start marker (the reading begins there, and the text between it and
the first heading opens unit 1, as an epigraph before a prologue does), its headings in order (a heading found before
its turn is ordinary text, so a contents page before the start marker is never a heading), an optional divider (a
part's title page: it ends a unit and is dropped up to the next heading), an optional end marker (back matter
starts there), and whether each heading's epigraph is printed before it (then the run of block quotes just before a
heading opens that heading's unit, as a person meets it on the page)."""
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
# Gutenberg's EPUB3 sets verse and some headings in divs, outside every <p> (Equiano's Narrative, 12-12): a div with one
# of these classes is a paragraph. A verse stanza keeps its line breaks as " / "; LINE marks one while gathering
# (XHTML cannot hold a NUL, so no book text is mistaken for it).
VERSE_DIVS = {"poem", "stanza"}
HEADING_DIVS = {"h1", "h2", "h3", "h4", "h5", "h6"}
LINE = "\x00"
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
    epigraph_before: bool = False
    kept: tuple[str, ...] = ()   # headings that are a paragraph's opening words; the paragraph stays in its unit's text
    notes: str | None = None     # the paragraph opening a block of "[n] ..." notes, each placed after its unit


@dataclass(frozen=True)
class Parsed:
    paragraphs: list[str]
    dropped_words: int
    quotes: list[bool]   # one per paragraph: inside a block quote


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
    none of The Final Empire's 39 unit fingerprints, so it was removed, 2026-12-02.) A div is a paragraph only when
    its classes name verse or a heading level (12-12); The Final Empire's parse and all 40 of its unit fingerprints
    stayed the same."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.quotes: list[bool] = []
        self.dropped_words = 0
        self._buf: list[str] = []
        self._in_paragraph = False
        self._quotes = 0
        self._divs: list[str] = []   # each open div: "verse", "heading", or "" for a container
        self._verse = 0              # open verse divs

    def _flush(self) -> None:
        lines = (" ".join(part.split()) for part in "".join(self._buf).split(LINE))
        text = " / ".join(line for line in lines if line)
        if text:
            if self._in_paragraph or self._quotes:
                self.out.append(text)
                # A quote is text set directly in a blockquote. Text in a <p> is the story's even inside one: The Final
                # Empire's epub leaves a blockquote open for 2,539 paragraphs (12-11), and its quotes never use <p>.
                self.quotes.append(self._quotes > 0 and not self._in_paragraph)
            else:
                self.dropped_words += len(text.split())
        self._buf = []

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag == "br":
            self._buf.append(LINE if self._verse else " ")
        elif tag in PARAGRAPHS:
            self._flush()
            self._in_paragraph = True
        elif tag in QUOTES:
            self._flush()
            self._quotes += 1
        elif tag == "div":
            classes = set((dict(attrs).get("class") or "").split())
            kind = "verse" if classes & VERSE_DIVS else "heading" if classes & HEADING_DIVS else ""
            self._divs.append(kind)
            if kind:
                self._flush()
                self._in_paragraph = True
                self._verse += kind == "verse"

    def handle_endtag(self, tag: str) -> None:
        if tag in PARAGRAPHS:
            self._flush()
            self._in_paragraph = any(self._divs)      # inside a verse or heading div, its text is still a paragraph
        elif tag in QUOTES:
            self._flush()
            self._in_paragraph = any(self._divs)
            self._quotes = max(0, self._quotes - 1)   # a stray end tag must not leave a truthy -1
        elif tag == "div" and self._divs:              # a stray end tag closes nothing
            kind = self._divs.pop()
            if kind:
                self._flush()
                self._verse -= kind == "verse"
                self._in_paragraph = any(self._divs)  # the rest of an outer verse or heading div is still its text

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
        quotes: list[bool] = []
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
            quotes.extend(parser.quotes)
            dropped += parser.dropped_words
        return Parsed(paragraphs, dropped, quotes)


def _check_rule(rule: Rule) -> re.Pattern[str] | None:
    if not isinstance(rule, Rule) or not rule.headings:
        raise TextError("a rule needs at least one heading")
    if any(not isinstance(h, str) or not h for h in rule.headings) or len(set(rule.headings)) != len(rule.headings):
        raise TextError("a rule's headings must be distinct, non-empty strings")
    for name in ("start", "end", "divider", "notes"):
        value = getattr(rule, name)
        if value is not None and (not isinstance(value, str) or not value):
            raise TextError(f"a rule's {name} must be a non-empty string or None, not {value!r}")
    if not isinstance(rule.kept, tuple) or any(k not in rule.headings for k in rule.kept):
        raise TextError(f"a rule's kept entries must be among its headings, not {rule.kept!r}")
    if rule.notes is not None and rule.notes in rule.headings:
        raise TextError(f"a rule's notes marker must not be one of its headings: {rule.notes!r}")
    return re.compile(rule.divider) if rule.divider else None


def units(paragraphs: Sequence[str], rule: Rule, quotes: Sequence[bool] | None = None) -> list[Unit]:
    """The units the rule finds, numbered from 1, each its paragraphs joined by a blank line. With the rule's
    epigraph_before, `quotes` flags each paragraph inside a block quote, and the run of quotes just before a heading
    opens that heading's unit, wherever it would have gone (the end of the unit before, or a dropped title page)."""
    divider = _check_rule(rule)
    if rule.epigraph_before and (quotes is None or len(quotes) != len(paragraphs)):
        raise TextError("a rule with epigraph_before needs one quote flag per paragraph")
    found: list[tuple[str, list[str]]] = []
    current: list[str] | None = None          # where the next ordinary paragraph goes; None drops it
    run: list[str] = []                       # quotes since the last other paragraph: an epigraph if a heading follows
    taken = 0                                 # how many of them went into `current`
    want, dropping, ended, started = 0, False, False, rule.start is None
    in_notes, seen_notes, note_paragraphs = False, False, []
    for k, text in enumerate(paragraphs):
        if not started:
            if text == rule.start:
                started, current = True, []   # the lead: it opens unit 1
            continue
        if rule.end is not None and want == len(rule.headings) and text == rule.end:
            ended = True
            break
        heading = rule.headings[want] if want < len(rule.headings) else None
        kept = heading in rule.kept
        if heading is not None and (text.startswith(heading) if kept else text == heading):
            if taken:
                del current[-taken:]          # the epigraph leaves the unit before
            current = current if want == 0 and current is not None else []
            current.extend(run)               # and opens this one (run is empty without epigraph_before)
            if kept:
                current.append(text)          # a kept heading's paragraph is the book's own text: it opens its unit
            found.append((heading, current))
            want += 1
            dropping, run, taken, in_notes = False, [], 0, False
            continue
        if rule.notes is not None and text == rule.notes:
            in_notes, seen_notes = True, True # the notes block runs to the next heading
            continue
        if in_notes:
            note_paragraphs.append(text)
            continue
        is_quote = rule.epigraph_before and bool(quotes[k])  # type: ignore[index]
        if not is_quote:
            run, taken = [], 0
        if divider is not None and found and divider.fullmatch(text):
            dropping, run, taken = True, [], 0
        elif current is not None and not dropping:
            current.append(text)
            if is_quote:
                run.append(text)
                taken += 1
        elif is_quote:
            run.append(text)
    if not started:
        raise TextError(f"the start marker {rule.start!r} was not found")
    if want < len(rule.headings):
        raise TextError(f"the heading {rule.headings[want]!r} was not found after {rule.headings[want - 1]!r}"
                        if want else f"the heading {rule.headings[0]!r} was not found")
    if rule.end is not None and not ended:
        raise TextError(f"the end marker {rule.end!r} was not found after the last heading")
    if rule.notes is not None:
        _place_notes(found, note_paragraphs, rule.notes, seen_notes)
    result = []
    for k, (title, body) in enumerate(found, start=1):
        if not body:
            raise TextError(f"the unit {title!r} has no text")
        result.append(_unit(k, title, "\n\n".join(body)))
    return result


def _place_notes(found: list[tuple[str, list[str]]], note_paragraphs: list[str], marker: str, seen: bool) -> None:
    """Each unit followed by the notes its own text cites, in number order, a note's paragraphs together; refused if a
    cited note is missing, a note is given twice, cited from two units or from none, or text comes before any note."""
    if not seen:
        raise TextError(f"the notes marker {marker!r} was not found")
    groups: dict[int, list[str]] = {}
    number = None
    for paragraph in note_paragraphs:
        mark = re.match(r"\[(\d+)\]", paragraph)
        if mark:
            number = int(mark.group(1))
            if number in groups:
                raise TextError(f"the note [{number}] is given twice")
            groups[number] = [paragraph]
        elif number is None:
            raise TextError(f"a notes paragraph comes before any note: {paragraph[:40]!r}")
        else:
            groups[number].append(paragraph)
    cited_by: dict[int, str] = {}
    for title, body in found:
        cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", "\n\n".join(body))})   # its own text only
        for n in cited:
            if n not in groups:
                raise TextError(f"the unit {title!r} cites [{n}], which the notes do not hold")
            if n in cited_by:
                raise TextError(f"the note [{n}] is cited from two units, {cited_by[n]!r} and {title!r}")
            cited_by[n] = title
        body.extend(p for n in cited for p in groups[n])
    uncited = sorted(set(groups) - set(cited_by))
    if uncited:
        raise TextError(f"the notes {uncited} are cited from no unit")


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
