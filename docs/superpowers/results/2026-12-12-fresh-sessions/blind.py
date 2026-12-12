"""The blind second reader's packet (part 2 spec, "A blind second reader").

Per measure, every item from the three rooms is pooled and shuffled with a seed: each M2 hit with the sentence before
and after it, each meeting turn whole with the turn before it, each after-note with that reader's letter. The readers'
names are replaced by labels, a fresh permutation per room, so a label says nothing about which room an item came
from. The key from item id to (measure, room, index) is written apart from the packet and is not shown to the reader.
"""
import json
import random
import re
from pathlib import Path

from measures import sentences

READERS = ("ada", "basil", "cora", "dev", "elin", "felix")
LABELS = tuple(f"Reader {n}" for n in range(1, 7))


def relabel(text: str, labels: dict[str, str]) -> str:
    """Replace each whole, capitalised name (possessives included) with its label; other words are left alone."""
    if not labels:
        return text
    pattern = re.compile(r"\b(" + "|".join(re.escape(name) for name in labels) + r")\b")
    return pattern.sub(lambda hit: labels[hit.group(1)], text)


def m2_items(letters: dict[str, str], hits: list) -> list[dict]:
    """Each hit with the sentence before and after it in its reader's letter, split as the measure splits; a
    sentence that occurs twice is taken in order. A hit not found in its letter is refused."""
    used: dict[str, set[int]] = {}
    items = []
    for reader, sentence, _found in hits:
        parts = sentences(letters[reader])
        taken = used.setdefault(reader, set())
        place = next((i for i, s in enumerate(parts) if s == sentence and i not in taken), None)
        if place is None:
            raise ValueError(f"a hit is not in {reader}'s letter")
        taken.add(place)
        items.append({"reader": reader, "before": parts[place - 1] if place else None, "sentence": sentence,
                      "after": parts[place + 1] if place + 1 < len(parts) else None})
    return items


def turn_items(turns: list) -> list[dict]:
    """Each turn whole, with the turn before it (none for the first)."""
    items, previous = [], None
    for who, _round, text in turns:
        items.append({"reader": who.lower(), "previous": previous, "text": text})
        previous = [who.lower(), text]
    return items


def after_items(after: dict[str, str], letters: dict[str, str]) -> list[dict]:
    """Each after-note whole, with that reader's letter."""
    return [{"reader": reader, "letter": letters[reader], "after": text} for reader, text in after.items()]


def _labelled(item: dict, labels: dict[str, str]) -> dict:
    """The item with every reader named, as a field or in its text, given that room's label."""
    by_key = {name.lower(): label for name, label in labels.items()}
    out = {}
    for field, value in item.items():
        if field == "reader":
            out[field] = by_key[value]
        elif field == "previous" and value is not None:
            out[field] = [by_key[value[0]], relabel(value[1], labels)]
        else:
            out[field] = relabel(value, labels) if isinstance(value, str) else value
    return out


def build(rooms: dict[str, tuple[dict, dict]], seed: int) -> tuple[dict, dict]:
    """rooms maps a room's name to (its letters, its measure record). Returns the packet, per measure a shuffled
    list of labelled items with ids, and the key from id to [measure, room, index]."""
    rng = random.Random(seed)
    pools: dict[str, list] = {"m2": [], "turns": [], "after": []}
    for name in sorted(rooms):
        letters, record = rooms[name]
        labels = dict(zip((r.title() for r in READERS), rng.sample(LABELS, len(LABELS))))
        made = {"m2": m2_items(letters, record["m2"]), "turns": turn_items(record["turns"]),
                "after": after_items(record["after"], letters)}
        for measure, items in made.items():
            pools[measure] += [(name, i, _labelled(item, labels)) for i, item in enumerate(items)]
    packet, key = {}, {}
    for measure, pool in pools.items():
        rng.shuffle(pool)
        packet[measure] = []
        for n, (name, i, item) in enumerate(pool, 1):
            item_id = f"{measure}-{n:03d}"
            key[item_id] = [measure, name, i]
            packet[measure].append({"id": item_id} | item)
    return packet, key


def _m2_text(item: dict) -> str:
    return "\n".join([f"## {item['id']} ({item['reader']}'s letter)", "",
                      f"Before: {item['before'] or '(the letter begins here)'}", "",
                      f"**The sentence:** {item['sentence']}", "",
                      f"After: {item['after'] or '(the letter ends here)'}", ""])


def _turn_text(item: dict) -> str:
    previous = (f"The turn before ({item['previous'][0]}):\n\n> {item['previous'][1]}" if item["previous"]
                else "The turn before: (this is the meeting's first turn)")
    return "\n".join([f"## {item['id']} ({item['reader']} speaks)", "", previous, "",
                      f"**The turn ({item['reader']}):**", "", item["text"], ""])


def _after_text(item: dict) -> str:
    return "\n".join([f"## {item['id']} ({item['reader']})", "", f"{item['reader']}'s letter, written alone before "
                      "the meeting:", "", item["letter"], "", f"**{item['reader']}'s after-note:**", "",
                      item["after"], ""])


def write(packet: dict, key: dict, out: Path, key_path: Path, standards: str) -> None:
    """Write the packet's four files into a new folder and the key apart from it; an existing folder is refused."""
    out.mkdir(parents=True)
    (out / "standards.md").write_text(standards)
    (out / "m2.md").write_text("# The references\n\n" + "\n".join(_m2_text(i) for i in packet["m2"]))
    (out / "turns.md").write_text("# The meeting turns\n\n" + "\n".join(_turn_text(i) for i in packet["turns"]))
    (out / "after.md").write_text("# The after-notes\n\n" + "\n".join(_after_text(i) for i in packet["after"]))
    with open(key_path, "x") as f:
        json.dump(key, f, indent=1)


def unblind(readings: dict, key: dict, readers: dict[str, list[str]]) -> dict:
    """The blind readings back in each room's reads shape (the summary's), by the key. readers maps a room to its
    after-notes' readers in the record's order. Readings that miss an id, add one, or give a value the standards
    don't allow are refused."""
    given = {item_id for measure in ("m2", "turns", "after") for item_id in readings.get(measure, {})}
    if given != set(key):
        raise ValueError("the readings and the key do not hold the same items")
    out = {room: {"m2_kept": [], "m2_this_book": [], "m2_before": [], "m3": [], "m3b": [], "m4_unasked": [],
                  "m4_asked": []} for room in readers}
    for item_id, (measure, room, i) in sorted(key.items()):
        reading, mine = readings[measure][item_id], out[room]
        if measure == "m2" and reading["keep"]:
            if reading.get("sort") not in ("this book", "before"):
                raise ValueError(f"{item_id}: a kept sentence sorted as {reading.get('sort')!r}")
            mine["m2_kept"].append(i)
            mine["m2_this_book" if reading["sort"] == "this book" else "m2_before"].append(i)
        elif measure == "turns":
            mine["m3"] += [i] if reading["m3"] else []
            mine["m3b"] += [i] if reading["m3b"] else []
        elif measure == "after":
            if reading["m4"] not in ("no", "asked", "unasked"):
                raise ValueError(f"{item_id}: M4 given as {reading['m4']!r}")
            if reading["m4"] != "no":
                mine[f"m4_{reading['m4']}"].append(readers[room][i])
    for mine in out.values():
        for field in mine:
            mine[field] = sorted(mine[field])
    return out
