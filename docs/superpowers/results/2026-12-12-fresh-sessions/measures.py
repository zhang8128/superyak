"""The fresh-sessions measures M1 to M4 (spec draft 3, "The measures", in the reading-group worktree's
docs/superpowers/specs). Run the same way on every arm; none scores a reader or a reading."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

LQ, RQ = chr(0x201C), chr(0x201D)   # curly double marks
BLANK = re.compile(r"\n\s*\n")


@dataclass
class Quotes:
    texts: list[str] = field(default_factory=list)
    dropped: int = 0
    straight: int = 0
    curly: int = 0


def normal(text: str) -> str:
    """Lowercase; every run of characters that are not letters or digits becomes one space; trimmed."""
    return re.sub(r"[\W_]+", " ", text.lower()).strip()


def quotes(letter: str) -> Quotes:
    """The quotes in a letter, paired within each paragraph: curly marks nest by depth and only an outermost pair
    makes a quote; straight marks pair in order. A mark left unpaired at a paragraph's end is dropped and counted.
    Single marks are not quote marks."""
    found = Quotes()
    for paragraph in BLANK.split(letter):
        depth, start, straight_open = 0, 0, None
        for i, ch in enumerate(paragraph):
            if ch == LQ:
                found.curly += 1
                if straight_open is None:
                    if depth == 0:
                        start = i + 1
                    depth += 1
            elif ch == RQ:
                found.curly += 1
                if straight_open is None:
                    if depth == 0:
                        found.dropped += 1
                    else:
                        depth -= 1
                        if depth == 0:
                            found.texts.append(paragraph[start:i])
            elif ch == '"':
                found.straight += 1
                if depth == 0:
                    if straight_open is None:
                        straight_open = i + 1
                    else:
                        found.texts.append(paragraph[straight_open:i])
                        straight_open = None
        found.dropped += depth + (straight_open is not None)
    return found


def sentences(text: str) -> list[str]:
    """Split after ., ! or ? followed by white space, and at every blank line; empty pieces are not sentences."""
    return [piece.strip() for block in BLANK.split(text) for piece in re.split(r"(?<=[.!?])\s+", block)
            if piece.strip()]


@dataclass
class Index:
    sentences: list[str]
    text: str = ""
    places: list[tuple[int, int, int]] = field(default_factory=list)   # (start, end, sentence) in text


@dataclass
class Citations:
    sentences: set[int] = field(default_factory=set)
    words: set[str] = field(default_factory=set)
    unmatched: list[str] = field(default_factory=list)
    dropped: int = 0


def unit_index(unit: str) -> Index:
    """The unit's sentences, and its normal form with where each sentence lies in it."""
    index = Index(sentences=sentences(unit))
    for i, sentence in enumerate(index.sentences):
        words = normal(sentence)
        if not words:
            continue
        if index.text:
            index.text += " "
        index.places.append((len(index.text), len(index.text) + len(words), i))
        index.text += words
    return index


def locate(span: str, index: Index) -> set[int] | None:
    """The sentences the span's first occurrence touches, matched on word boundaries; None when it isn't there."""
    at = f" {index.text} ".find(f" {span} ")
    if not span or at < 0:
        return None
    end = at + len(span)
    return {i for start, stop, i in index.places if start < end and stop > at}


def citations(letter: str, index: Index) -> Citations:
    """A letter's citations: the union of its matched spans' sentences (a span is a quote of 3 or more words), the
    shorter quotes as quoted words (M1b), its unmatched spans, and its unpaired marks."""
    found = quotes(letter)
    out = Citations(dropped=found.dropped)
    for quote in found.texts:
        words = normal(quote)
        if not words:
            continue
        if len(words.split()) < 3:
            out.words.add(words)
            continue
        touched = locate(words, index)
        if touched is None:
            out.unmatched.append(words)
        else:
            out.sentences |= touched
    return out


def arm_figures(arm: dict[str, Citations]) -> dict:
    """Per arm: sentences cited by k readers (k = 1 to 6), distinct sentences cited, quoted words cited by k readers,
    and the mean Jaccard overlap of the readers' pairs. A pair whose union is empty is counted apart and left out."""
    names = sorted(arm)

    def by_k(sets: list[set]) -> dict[int, int]:
        counts: dict = {}
        for items in sets:
            for item in items:
                counts[item] = counts.get(item, 0) + 1
        return {k: sum(1 for n in counts.values() if n == k) for k in range(1, 7)}
    overlaps, empty = [], 0
    for a, b in combinations(names, 2):
        union = arm[a].sentences | arm[b].sentences
        if not union:
            empty += 1
        else:
            overlaps.append(len(arm[a].sentences & arm[b].sentences) / len(union))
    return {"cited_by": by_k([arm[n].sentences for n in names]),
            "distinct": len(set().union(*(arm[n].sentences for n in names))),
            "words_cited_by": by_k([arm[n].words for n in names]),
            "pairs": len(names) * (len(names) - 1) // 2, "empty_pairs": empty,
            "jaccard": sum(overlaps) / len(overlaps) if overlaps else 0,
            "unmatched": sum(len(arm[n].unmatched) for n in names), "dropped": sum(arm[n].dropped for n in names)}


G_ITEMS = {"ought": ("ought to regard", "ought to entreat"), "names": ("olaudah equiano or gustavus vassa",),
           "printed": ("printed for and sold by the author",)}


def g_items(arm: dict[str, Citations], index: Index) -> dict[str, int]:
    """For each of G's three items, how many readers cite a sentence holding it ("ought" also as a quoted word).
    Chosen after reading G: they ask whether an arm converges on G's items, not whether it converges."""
    def holds(reader: Citations, phrases: tuple) -> bool:
        # On word boundaries, as locate() matches: "thought to regard" does not hold "ought to regard" (review 3).
        return any(f" {p} " in f" {normal(index.sentences[i])} " for i in reader.sentences for p in phrases)
    return {"ought": sum(holds(c, G_ITEMS["ought"]) or "ought" in c.words for c in arm.values()),
            "names": sum(holds(c, G_ITEMS["names"]) for c in arm.values()),
            "printed": sum(holds(c, G_ITEMS["printed"]) for c in arm.values())}


# M2's rule, word for word from the spec (one pattern, case ignored). Every hit is read and kept or dropped by hand.
M2 = re.compile(r"last time|last meeting|last week|the choosing|choosing meeting|Final Empire|Mistborn|Kelsier|"
                r"\bVin\b|Sazed|Elend|pen[- ]turn|pen confession|my pen|Basil's list|as I said|I said I'd|promised|"
                r"making the quiet brave|earlier book|first book|lost the vote|pitched", re.IGNORECASE)
# Part 2's M2: part 1's pattern and the extension the part 2 spec fixes, word for word, so that references to this
# book's earlier sittings are found too. Written after reading G's units 2 to 5; it leans to recall, every hit is read.
M2X = re.compile(M2.pattern + "|" + r"\b(last|previous|earlier|first) (time|week|meeting|sitting|chapter|unit)s?\b|"
                 r"\b(we|you|i|he|she|they)('d| had| have)? (said|agreed|promised|asked|talked|decided)\b|"
                 r"\bremember(ed)?\b|\bunits?\b|\bchapters?\b|\bweeks?\b", re.IGNORECASE)
TURN = re.compile(r"^## (.+?) \(round (\d+)\)\s*$")
LISTEN = re.compile(r"^\*(.+?) listens \(round (\d+)\)(?:\.|:\s*(.*))\*\s*$")


def marker_hits(letter: str, pattern: re.Pattern = M2) -> list[tuple[str, list[str]]]:
    """Each letter sentence (split as the unit's are) that the pattern (part 1's M2 unless given) hits, with its
    markers."""
    return [(s, found) for s in sentences(letter) if (found := [hit.group(0) for hit in pattern.finditer(s)])]


def meeting_shape(meeting: str) -> dict:
    """The meeting's rounds (its highest round number), spoken turns and listens, with each turn's words and the
    words any listen line carries. The letters at its head are not turns."""
    turns, listens, words, current, body = [], 0, [], None, []

    def close():
        if current is not None:
            turns.append((current[0], current[1], "\n".join(body).strip()))
    rounds = 0
    for line in meeting.splitlines():
        turn, listen = TURN.match(line), LISTEN.match(line)
        if turn or listen or line.startswith("## "):
            close()
            current, body = None, []
        if turn:
            current = (turn.group(1), int(turn.group(2)))
            rounds = max(rounds, current[1])
        elif listen:
            listens += 1
            rounds = max(rounds, int(listen.group(2)))
            if listen.group(3):
                words.append((listen.group(1), int(listen.group(2)), listen.group(3)))
        elif current is not None:
            body.append(line)
    close()
    return {"rounds": rounds, "spoken": len(turns), "listens": listens, "turns": turns, "listen_words": words}


def measure_arm(unit: Path, text: str, m2: re.Pattern = M2, items: bool = True) -> tuple[dict, dict]:
    """Measure one arm's unit folder against the unit's text. The counts hold numbers and readers' names only, and
    may leave the private folder; the record holds what the counts came from (citations, M2's hits to be read, the
    meeting's turns, the after-notes for M4) and stays."""
    index = unit_index(text)
    readers = sorted(p.parent.name for p in unit.glob("*/letter.md"))
    letters = {r: (unit / r / "letter.md").read_text() for r in readers}
    arm = {r: citations(letters[r], index) for r in readers}
    meeting = unit / "meeting.md"
    shape = meeting_shape(meeting.read_text()) if meeting.is_file() else meeting_shape("")
    hits = [[r, sentence, found] for r in readers for sentence, found in marker_hits(letters[r], m2)]
    counts = {"readers": readers, "unit_sentences": len(index.sentences),
              "letter_sentences": sum(len(sentences(letters[r])) for r in readers),
              "m1": arm_figures(arm), "m2_hits": len(hits),
              "rounds": shape["rounds"], "spoken": shape["spoken"], "listens": shape["listens"],
              "letter_words": sum(len(letters[r].split()) for r in readers),
              "after_words": sum(len((unit / r / "after.md").read_text().split()) for r in readers
                                 if (unit / r / "after.md").is_file())}
    if items:   # G's three items belong to unit 1 (part 1); a later unit is measured without them (part 2)
        counts["g_items"] = g_items(arm, index)
    record = {"citations": {r: {"sentences": sorted(c.sentences), "words": sorted(c.words), "unmatched": c.unmatched,
                                "dropped": c.dropped} for r, c in arm.items()},
              "m2": hits, "turns": [list(t) for t in shape["turns"]],
              "listen_words": [list(w) for w in shape["listen_words"]],
              "after": {r: (unit / r / "after.md").read_text().strip() for r in readers
                        if (unit / r / "after.md").is_file()}}
    return counts, record


def write_arm(unit: Path, text: str, out: Path, m2: re.Pattern = M2, items: bool = True) -> dict:
    """Measure an arm and write counts.json and record.json into out, once: an out already there is refused. The
    counts name the sha256 of this script, so each arm's numbers say which version made them."""
    import hashlib
    import json
    if out.exists():
        raise SystemExit(f"{out} is already there; nothing written.")
    counts, record = measure_arm(unit, text, m2=m2, items=items)
    counts["script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    counts = json.loads(json.dumps(counts))
    out.mkdir(parents=True)
    (out / "counts.json").write_text(json.dumps(counts, indent=1) + "\n")
    (out / "record.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return counts


def summary(counts: dict, record: dict, reads: dict) -> dict:
    """The judged counts from the hand readings (each marked my judgement where reported): M2's kept hits, by their
    place in record["m2"]; M3's turns, by their place in record["turns"]; M4's readers, unasked or asked by another
    reader; and item (b)'s readers whose letter remarks on the order of the two names (names_order). A reading that
    points at nothing, or at the same thing twice, is refused."""
    def places(key: str, size: int) -> list[int]:
        chosen = reads.get(key, [])
        if not isinstance(chosen, list):
            raise ValueError(f"{key} is not a list: {chosen!r}")
        if any(not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < size for i in chosen) \
                or len(set(chosen)) != len(chosen):
            raise ValueError(f"{key} points outside the record or twice: {chosen}")
        return chosen
    kept = places("m2_kept", len(record["m2"]))
    turns = places("m3", len(record["turns"]))
    unasked, asked = reads.get("m4_unasked", []), reads.get("m4_asked", [])
    order = reads.get("names_order", [])
    for key, names in (("m4_unasked", unasked), ("m4_asked", asked), ("names_order", order)):
        if any(n not in counts["readers"] for n in names) or len(set(names)) != len(names):
            raise ValueError(f"{key} names a reader not in this arm, or twice: {names}")
    if set(unasked) & set(asked):
        raise ValueError(f"a reader is both unasked and asked: {sorted(set(unasked) & set(asked))}")
    sentences_in_letters = counts["letter_sentences"]
    out = {"m2_kept": len(kept), "m2_rate": len(kept) / sentences_in_letters if sentences_in_letters else 0,
           "m3_turns": len(turns), "m4_unasked": len(unasked), "m4_asked": len(asked), "names_order": len(order)}
    if "m2_this_book" in reads or "m2_before" in reads:   # part 2: every kept hit sorted, exactly once
        this_book, before = places("m2_this_book", len(record["m2"])), places("m2_before", len(record["m2"]))
        if sorted(this_book + before) != sorted(kept):
            raise ValueError("every kept M2 hit is sorted once, into this book or before it")
        out |= {"m2_this_book": len(this_book), "m2_before": len(before)}
    if "m3b" in reads:   # part 2: the category part 1 listed apart, now pre-registered
        out["m3b_turns"] = len(places("m3b", len(record["turns"])))
    return out


if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == "measure":
        # The unit's text comes from group.py beside this script, which reads the pinned epub: the same for every arm.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import group
        unit, _, _ = group.chosen_unit("equiano", 1, group.READERS)
        print(json.dumps(write_arm(Path(sys.argv[2]), unit.text, Path(sys.argv[3])), indent=1))
    elif len(sys.argv) == 4 and sys.argv[1] == "summary":
        out = Path(sys.argv[2])
        counts, record = (json.loads((out / name).read_text()) for name in ("counts.json", "record.json"))
        print(json.dumps(summary(counts, record, json.loads(Path(sys.argv[3]).read_text())), indent=1))
    else:
        raise SystemExit("usage: measures.py measure <unit folder> <out folder> | summary <out folder> <reads.json>")
