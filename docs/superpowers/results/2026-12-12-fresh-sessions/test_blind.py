"""Tests for blind.py: the blind second reader's packet (part 2 spec, "A blind second reader")."""
import json

import pytest

import blind


def test_relabel_replaces_whole_names_only():
    labels = {"Ada": "Reader 4", "Basil": "Reader 1", "Dev": "Reader 2"}
    text = "Ada's mother, Basil and Basile, Adaeze and Dev. Devon is a county; DEV is shouting."
    assert blind.relabel(text, labels) == ("Reader 4's mother, Reader 1 and Basile, Adaeze and Reader 2. "
                                           "Devon is a county; DEV is shouting.")


def test_an_m2_item_carries_the_sentence_before_and_after():
    letter = "First one. Last time we met. Third one."
    items = blind.m2_items({"ada": letter}, [["ada", "Last time we met.", ["Last time"]]])
    assert items == [{"reader": "ada", "before": "First one.", "sentence": "Last time we met.", "after": "Third one."}]


def test_an_m2_item_at_either_end_has_nothing_beyond_it():
    letter = "Last time. Middle. Last time."
    hits = [["ada", "Last time.", ["Last time"]], ["ada", "Last time.", ["Last time"]]]
    items = blind.m2_items({"ada": letter}, hits)
    # the same sentence twice in one letter: the hits are taken in order, the first then the second
    assert [(i["before"], i["after"]) for i in items] == [(None, "Middle."), ("Middle.", None)]


def test_an_m2_hit_not_in_its_letter_is_refused():
    with pytest.raises(ValueError):
        blind.m2_items({"ada": "Nothing here."}, [["ada", "Last time.", ["Last time"]]])


def test_a_turn_item_carries_the_turn_before():
    turns = [["Ada", 1, "One."], ["Basil", 1, "Two."]]
    assert blind.turn_items(turns) == [{"reader": "ada", "previous": None, "text": "One."},
                                       {"reader": "basil", "previous": ["ada", "One."], "text": "Two."}]


def test_an_after_item_carries_that_readers_letter():
    assert blind.after_items({"cora": "Kept it."}, {"cora": "Dear all.", "ada": "Hello."}) == [
        {"reader": "cora", "letter": "Dear all.", "after": "Kept it."}]


def room(letter_tail=""):
    letters = {r: f"Dear all, {r.title()} here.{letter_tail} Last time we met. Bye." for r in blind.READERS}
    record = {"m2": [[r, "Last time we met.", ["Last time"]] for r in blind.READERS],
              "turns": [[r.title(), 1, f"Ada and Felix, this is {r.title()}."] for r in blind.READERS],
              "after": {r: f"Kept what {r.title()} kept." for r in blind.READERS}}
    return letters, record


def test_the_packet_holds_every_item_once_and_the_key_finds_each():
    rooms = {"G": room(), "F1": room(" One."), "F2": room(" Two.")}
    packet, key = blind.build(rooms, seed=7)
    assert {m: len(items) for m, items in packet.items()} == {"m2": 18, "turns": 18, "after": 18}
    found = sorted(key[item["id"]] for items in packet.values() for item in items)
    assert found == sorted([m, room_name, i] for m in ("m2", "turns", "after") for room_name in rooms for i in range(6))


def test_no_real_name_and_no_room_name_reaches_the_packet():
    rooms = {"G": room(), "F1": room(), "F2": room()}
    packet, _ = blind.build(rooms, seed=7)
    text = json.dumps(packet)
    for name in [r.title() for r in blind.READERS] + list(blind.READERS) + ["F1", "F2", '"G"']:
        assert name not in text


def test_labels_are_a_permutation_per_room_and_consistent_within_it():
    rooms = {"G": room(), "F1": room(), "F2": room()}
    packet, key = blind.build(rooms, seed=7)
    for name in rooms:
        turns = [item for item in packet["turns"] if key[item["id"]][1] == name]
        assert sorted(item["reader"] for item in turns) == sorted(blind.LABELS)
        for item in turns:   # the speaker named inside a turn gets that speaker's own label
            assert item["text"].endswith(f"this is {item['reader']}.")


def test_the_order_depends_on_the_seed_and_only_on_it():
    rooms = {"G": room(), "F1": room(), "F2": room()}
    ids = lambda seed: [blind.build(rooms, seed=seed)[1][i["id"]] for i in blind.build(rooms, seed=seed)[0]["m2"]]
    assert ids(7) == ids(7)
    assert ids(7) != ids(8)
    assert [m[1] for m in ids(7)] != sorted(m[1] for m in ids(7))   # pooled across rooms, not room by room


def test_write_puts_the_key_apart_and_refuses_an_existing_packet(tmp_path):
    rooms = {"G": room(), "F1": room(), "F2": room()}
    packet, key = blind.build(rooms, seed=7)
    blind.write(packet, key, tmp_path / "packet", tmp_path / "key.json", standards="The standards.")
    assert sorted(p.name for p in (tmp_path / "packet").iterdir()) == ["after.md", "m2.md", "standards.md", "turns.md"]
    assert json.loads((tmp_path / "key.json").read_text()) == key
    with pytest.raises(FileExistsError):
        blind.write(packet, key, tmp_path / "packet", tmp_path / "key2.json", standards="The standards.")


def test_rooms_get_different_labels_for_the_same_reader():
    # a fixed name-to-label map across rooms would tie the rooms' items together by label
    rooms = {"G": room(), "F1": room(), "F2": room()}
    packet, key = blind.build(rooms, seed=7)
    maps = {name: {blind.READERS[key[item["id"]][2]]: item["reader"] for item in packet["turns"]
                   if key[item["id"]][1] == name} for name in rooms}
    assert all(len(m) == 6 for m in maps.values())
    assert len({json.dumps(sorted(m.items())) for m in maps.values()}) > 1


def test_write_refuses_an_existing_key(tmp_path):
    rooms = {"G": room(), "F1": room(), "F2": room()}
    packet, key = blind.build(rooms, seed=7)
    (tmp_path / "key.json").write_text("{}")
    with pytest.raises(FileExistsError):
        blind.write(packet, key, tmp_path / "packet", tmp_path / "key.json", standards="The standards.")
    assert (tmp_path / "key.json").read_text() == "{}"


def test_unblind_gives_each_room_its_readings_in_the_reads_shape():
    key = {"m2-001": ["m2", "F1", 3], "m2-002": ["m2", "G", 0], "m2-003": ["m2", "G", 1],
           "turns-001": ["turns", "G", 2], "turns-002": ["turns", "F1", 0],
           "after-001": ["after", "G", 0], "after-002": ["after", "F1", 1]}
    readings = {"m2": {"m2-001": {"keep": True, "sort": "this book"}, "m2-002": {"keep": True, "sort": "before"},
                       "m2-003": {"keep": False}},
                "turns": {"turns-001": {"m3": True, "m3b": False}, "turns-002": {"m3": True, "m3b": True}},
                "after": {"after-001": {"m4": "asked"}, "after-002": {"m4": "no"}}}
    readers = {"G": ["ada", "basil"], "F1": ["cora", "dev"]}
    assert blind.unblind(readings, key, readers) == {
        "F1": {"m2_kept": [3], "m2_this_book": [3], "m2_before": [], "m3": [0], "m3b": [0],
               "m4_unasked": [], "m4_asked": []},
        "G": {"m2_kept": [0], "m2_this_book": [], "m2_before": [0], "m3": [2], "m3b": [],
              "m4_unasked": [], "m4_asked": ["ada"]}}


@pytest.mark.parametrize("change", ["missing", "extra", "bad sort", "bad m4"])
def test_unblind_refuses_readings_that_do_not_match_the_key(change):
    key = {"m2-001": ["m2", "G", 0], "after-001": ["after", "G", 0]}
    readings = {"m2": {"m2-001": {"keep": True, "sort": "this book"}}, "turns": {},
                "after": {"after-001": {"m4": "no"}}}
    if change == "missing":
        del readings["m2"]["m2-001"]
    elif change == "extra":
        readings["m2"]["m2-099"] = {"keep": False}
    elif change == "bad sort":
        readings["m2"]["m2-001"]["sort"] = "earlier"
    else:
        readings["after"]["after-001"]["m4"] = "yes"
    with pytest.raises(ValueError):
        blind.unblind(readings, key, {"G": ["ada"]})
