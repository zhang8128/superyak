"""Tests for measures.py: the fresh-sessions measures M1 to M4 (spec draft 3, "The measures")."""
from __future__ import annotations

from pathlib import Path

import pytest

import measures as m

LQ, RQ = chr(0x201C), chr(0x201D)   # curly double marks, built from code points


# Normal form
def test_the_normal_form_lowers_and_keeps_only_letters_and_digits_as_words():
    assert m.normal("  The Captain's  2 ships--sailed!  ") == "the captain s 2 ships sailed"
    assert m.normal("Olaudah Equiano, or Gustavus Vassa.") == "olaudah equiano or gustavus vassa"
    assert m.normal("...") == ""


# Quotes
def test_straight_marks_pair_in_order_within_a_paragraph():
    found = m.quotes('He wrote "ought to regard" and "the author" here.')
    assert found.texts == ["ought to regard", "the author"] and found.dropped == 0


def test_a_quote_never_runs_across_a_blank_line_and_an_unpaired_mark_is_dropped_and_counted():
    # The second paragraph's marks pair in order: the first two hold " more ", the third is left open.
    found = m.quotes('He wrote "the start of it\n\nand then" more "words"')
    assert found.texts == [" more "] and found.dropped == 2


def test_curly_marks_nest_and_only_an_outermost_pair_makes_a_quote():
    text = f"He said {LQ}the captain said {LQ}stay{RQ} to the men{RQ} after."
    found = m.quotes(text)
    assert found.texts == [f"the captain said {LQ}stay{RQ} to the men"] and found.dropped == 0


def test_a_straight_quote_inside_a_straight_quote_comes_out_in_pieces():
    found = m.quotes('He wrote "the captain said "stay still" to the men" afterward.')
    assert found.texts == ["the captain said ", " to the men"]


def test_single_marks_are_not_quote_marks():
    found = m.quotes("He's 'quoted' here, and the boy's name.")
    assert found.texts == [] and found.dropped == 0


def test_an_unclosed_curly_mark_is_dropped_and_counted():
    found = m.quotes(f"He said {LQ}nothing closed here.\n\nNext {LQ}one{RQ}.")
    assert found.texts == ["one"] and found.dropped == 1


def test_marks_are_counted_by_kind():
    found = m.quotes(f'"a" and {LQ}b{RQ}')
    assert (found.straight, found.curly) == (2, 2)


# Sentences
def test_sentences_split_after_a_stop_and_white_space_and_at_blank_lines():
    text = "One. Two! Three? Four.Five\nstill four\n\nTitle page with no stop\nnext line"
    assert m.sentences(text) == ["One.", "Two!", "Three?", "Four.Five\nstill four",
                                 "Title page with no stop\nnext line"]


def test_empty_pieces_are_not_sentences():
    assert m.sentences("\n\n  One.  \n\n\n") == ["One."]


# The known cases read the group's private unit-1 files; where they aren't (the committed copy), they are skipped.
G_UNIT_1 = Path(__file__).resolve().parent / "books" / "equiano" / "units" / "01"
with_g = pytest.mark.skipif(not (G_UNIT_1 / "meeting.md").is_file(), reason="the group's private files aren't here")

# The known case: G's unit-1 letters, fixed since 12-12, give the counts the spec's observation states.
@with_g
def test_the_groups_unit_1_letters_give_the_observations_counts():
    from pathlib import Path
    unit = Path(__file__).resolve().parent / "books" / "equiano" / "units" / "01"
    letters = [(unit / r / "letter.md").read_text() for r in ("ada", "basil", "cora", "dev", "elin", "felix")]
    assert sum(len(m.sentences(t)) for t in letters) == 223
    found = [m.quotes(t) for t in letters]
    assert sum(q.straight for q in found) == 218 and sum(q.curly for q in found) == 0
    assert sum(q.dropped for q in found) == 0


# M1: spans, citations, the arm's figures and G's three items
UNIT = ("To the Lords and Commons. We ought to regard this petition. Printed for and sold by the Author.\n\n"
        "The life of Olaudah Equiano, or Gustavus Vassa. He wrote it himself! And then the end.")


def test_a_span_stands_for_the_sentences_its_first_occurrence_touches():
    index = m.unit_index(UNIT)
    assert index.sentences[1] == "We ought to regard this petition."
    assert m.locate("ought to regard", index) == {1}
    assert m.locate("this petition printed for", index) == {1, 2}
    assert m.locate("he wrote it", index) == {4}
    assert m.locate("not in the unit", index) is None


def test_a_span_matches_on_word_boundaries_only():
    index = m.unit_index("They went there. He went home.")
    assert m.locate("he went home", index) == {1}
    assert m.locate("e went ther", index) is None


def test_a_letters_citations_are_its_spans_sentences_and_short_quotes_are_quoted_words():
    letter = ('I keep "ought to regard" and "Printed for" and "the" and '
              '"a line he never wrote".\n\n'
              'Then "He wrote it himself" and "unclosed')
    found = m.citations(letter, m.unit_index(UNIT))
    assert found.sentences == {1, 4}
    assert found.words == {"printed for", "the"}
    assert found.unmatched == ["a line he never wrote"]
    assert found.dropped == 1


def test_the_arms_figures():
    def c(*s, words=()):
        return m.Citations(sentences=set(s), words=set(words))
    arm = {"ada": c(1, 2, words=["ought"]), "basil": c(1, 3, words=["ought"]), "cora": c(1), "dev": c(),
           "elin": c(2), "felix": c(1, 2, 3)}
    figures = m.arm_figures(arm)
    assert figures["cited_by"] == {1: 0, 2: 1, 3: 1, 4: 1, 5: 0, 6: 0}
    assert figures["distinct"] == 3
    assert figures["words_cited_by"] == {1: 0, 2: 1, 3: 0, 4: 0, 5: 0, 6: 0}
    # 15 pairs; dev's empty set with anyone else gives 0 (their union is not empty)
    pairs = {("ada", "basil"): 1 / 3, ("ada", "cora"): 1 / 2, ("ada", "elin"): 1 / 2, ("ada", "felix"): 2 / 3,
             ("basil", "cora"): 1 / 2, ("basil", "elin"): 0, ("basil", "felix"): 2 / 3, ("cora", "elin"): 0,
             ("cora", "felix"): 1 / 3, ("elin", "felix"): 1 / 3}
    assert figures["pairs"] == 15 and figures["empty_pairs"] == 0
    assert figures["jaccard"] == pytest.approx(sum(pairs.values()) / 15)


def test_a_pair_of_two_empty_sets_is_counted_apart_and_left_out_of_the_mean():
    figures = m.arm_figures({"ada": m.Citations(), "basil": m.Citations(), "cora": m.Citations(sentences={1})})
    assert figures["pairs"] == 3 and figures["empty_pairs"] == 1 and figures["jaccard"] == 0


def test_gs_three_items_count_the_readers_who_cite_each():
    index = m.unit_index(UNIT)
    arm = {"ada": m.citations('"We ought to regard this" and "Printed for and sold by"', index),
           "basil": m.citations('Just "ought" here.', index),
           "cora": m.citations('"Olaudah Equiano, or Gustavus Vassa"', index),
           "dev": m.citations('"the life of Olaudah"', index)}
    assert m.g_items(arm, index) == {"ought": 2, "names": 2, "printed": 1}


@with_g
def test_the_groups_unit_1_letters_give_gs_items_as_counted_by_reading():
    # 6, 6 and 5: read letter by letter on 12-12 (the printing line is absent from one letter, paraphrase included).
    import sys
    from pathlib import Path
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    import group
    unit, _, _ = group.chosen_unit("equiano", 1, group.READERS)
    index = m.unit_index(unit.text)
    letters = here / "books" / "equiano" / "units" / "01"
    arm = {r: m.citations((letters / r / "letter.md").read_text(), index) for r in group.READERS}
    assert m.g_items(arm, index) == {"ought": 6, "names": 6, "printed": 5}


# M2: references to an earlier sitting (scripted, then read)
SPEC_M2 = (r"last time|last meeting|last week|the choosing|choosing meeting|Final Empire|Mistborn|Kelsier|"
           r"\bVin\b|Sazed|Elend|pen[- ]turn|pen confession|my pen|Basil's list|as I said|I said I'd|promised|"
           r"making the quiet brave|earlier book|first book|lost the vote|pitched")


def test_m2s_pattern_is_the_specs_word_for_word():
    assert m.M2.pattern == SPEC_M2 and m.M2.flags & __import__("re").IGNORECASE


def test_m2_lists_each_letter_sentence_a_marker_hits_with_its_marker():
    letter = ("Last time we met, Vin was brave. Vincent came by.\n\nThe ship pitched hard. I PROMISED Ada.\n\n"
              "Nothing here.")
    assert m.marker_hits(letter) == [("Last time we met, Vin was brave.", ["Last time", "Vin"]),
                                     ("The ship pitched hard.", ["pitched"]), ("I PROMISED Ada.", ["PROMISED"])]


# M3: the meeting's shape and its turns
MEETING = """# Chapter X: the meeting

## Ada's letter

Dear all, a letter.

## Basil's letter

Another letter.

## Ada (round 1)

First turn.

More of it.

## Basil (round 1)

Second turn.

*Ada listens (round 2).*

## Basil (round 2)

Third turn.

*Ada listens (round 3): Good night, all.*

*Basil listens (round 3).*
"""


def test_m3_reads_rounds_spoken_turns_and_listens_and_leaves_the_letters_out():
    shape = m.meeting_shape(MEETING)
    assert (shape["rounds"], shape["spoken"], shape["listens"]) == (3, 3, 3)
    assert shape["turns"] == [("Ada", 1, "First turn.\n\nMore of it."), ("Basil", 1, "Second turn."),
                              ("Basil", 2, "Third turn.")]
    assert shape["listen_words"] == [("Ada", 3, "Good night, all.")]


@with_g
def test_the_groups_unit_1_meeting_has_the_shape_its_post_gave():
    # The sitting-1 post (d56f390f): 9 rounds, 33 spoken turns.
    from pathlib import Path
    meeting = (Path(__file__).resolve().parent / "books/equiano/units/01/meeting.md").read_text()
    shape = m.meeting_shape(meeting)
    assert (shape["rounds"], shape["spoken"]) == (9, 33)


# The arm: one unit folder in, counts that may leave the folder and a record that stays
def arm_folder(tmp_path):
    unit = tmp_path / "01"
    letters = {"ada": 'I "ought to regard" it. Last time we met.', "basil": 'Just "ought" here.'}
    for name, letter in letters.items():
        (unit / name).mkdir(parents=True)
        (unit / name / "letter.md").write_text(letter)
        (unit / name / "after.md").write_text(f"{name}'s after-note")
    (unit / "meeting.md").write_text(MEETING)
    return unit


def test_an_arm_is_measured_from_its_unit_folder(tmp_path):
    counts, record = m.measure_arm(arm_folder(tmp_path), UNIT)
    assert counts["readers"] == ["ada", "basil"] and counts["letter_sentences"] == 3
    assert counts["g_items"] == {"ought": 2, "names": 0, "printed": 0}
    assert counts["m1"]["cited_by"][1] == 1 and counts["m2_hits"] == 1
    assert (counts["rounds"], counts["spoken"], counts["listens"]) == (3, 3, 3)
    assert record["citations"]["ada"] == {"sentences": [1], "words": [], "unmatched": [], "dropped": 0}
    assert record["m2"] == [["ada", "Last time we met.", ["Last time"]]]
    assert record["after"] == {"ada": "ada's after-note", "basil": "basil's after-note"}
    assert record["turns"][0] == ["Ada", 1, "First turn.\n\nMore of it."]


def test_the_counts_carry_no_readers_words(tmp_path):
    import json
    counts, _ = m.measure_arm(arm_folder(tmp_path), UNIT)
    text = json.dumps(counts)
    for words in ("ought to regard", "Last time", "First turn", "after-note", "Good night"):
        assert words not in text


# Writing an arm's results, and applying the hand readings
def test_an_arms_results_are_written_once_and_name_the_script_that_made_them(tmp_path):
    import hashlib
    import json
    out = tmp_path / "out"
    counts = m.write_arm(arm_folder(tmp_path), UNIT, out)
    assert json.loads((out / "counts.json").read_text()) == counts
    assert json.loads((out / "record.json").read_text())["m2"] == [["ada", "Last time we met.", ["Last time"]]]
    assert counts["script_sha256"] == hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
    with pytest.raises(SystemExit, match="already there"):
        m.write_arm(arm_folder(tmp_path / "again"), UNIT, out)


def test_the_hand_readings_give_the_judged_counts():
    counts = {"readers": ["ada", "basil", "cora"], "letter_sentences": 40}
    record = {"m2": [["ada", "s1", ["x"]], ["basil", "s2", ["y"]], ["cora", "s3", ["pitched"]]],
              "turns": [["Ada", 1, "t"], ["Basil", 1, "t"], ["Cora", 2, "t"]]}
    reads = {"m2_kept": [0, 1], "m3": [2], "m4_unasked": ["ada"], "m4_asked": ["basil", "cora"]}
    assert m.summary(counts, record, reads) == {"m2_kept": 2, "m2_rate": 0.05, "m3_turns": 1, "m4_unasked": 1,
                                                "m4_asked": 2, "names_order": 0}


@pytest.mark.parametrize("bad", [{"m2_kept": [3]}, {"m2_kept": [0, 0]}, {"m3": [-1]}, {"m4_asked": ["dev"]},
                                 {"m4_unasked": ["ada"], "m4_asked": ["ada"]}, {"m2_kept": ["0"]}])
def test_a_reading_that_points_at_nothing_or_twice_is_refused(bad):
    counts = {"readers": ["ada", "basil", "cora"], "letter_sentences": 40}
    record = {"m2": [["ada", "s1", ["x"]], ["basil", "s2", ["y"]], ["cora", "s3", ["z"]]], "turns": [["Ada", 1, "t"]]}
    reads = {"m2_kept": [], "m3": [], "m4_unasked": [], "m4_asked": []} | bad
    with pytest.raises(ValueError):
        m.summary(counts, record, reads)


# Review 3's required changes
def test_gs_items_hold_only_on_word_boundaries():
    # Change 1: "thought to regard" is not "ought to regard"
    index = m.unit_index("We thought to regard him kindly. Then printed for and sold by the authority.")
    arm = {"ada": m.citations('"thought to regard him kindly" and "printed for and sold by the authority"', index)}
    assert m.g_items(arm, index) == {"ought": 0, "names": 0, "printed": 0}


def test_the_name_order_reading_is_a_validated_list_of_readers():
    # Change 2: item (b)'s hand reading, whether the letter remarks on the order of the two names
    counts = {"readers": ["ada", "basil", "cora"], "letter_sentences": 40}
    record = {"m2": [], "turns": []}
    assert m.summary(counts, record, {"names_order": ["ada", "cora"]})["names_order"] == 2
    for bad in (["dev"], ["ada", "ada"]):
        with pytest.raises(ValueError):
            m.summary(counts, record, {"names_order": bad})


def test_mixed_marks_the_open_kind_holds_the_other_as_text():
    # Change 5: whichever kind is open keeps the other kind's marks as plain text until it closes
    assert m.quotes(f'He said {LQ}a "b" c{RQ} and "d {LQ}e{RQ} f".').texts == ['a "b" c', f"d {LQ}e{RQ} f"]


@with_g
def test_the_groups_unit_1_gives_every_known_figure():
    # Change 3: every figure given to the reviewer, from the group's own files
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import group
    unit, _, _ = group.chosen_unit("equiano", 1, group.READERS)
    counts, record = m.measure_arm(G_UNIT_1, unit.text)
    assert counts["unit_sentences"] == 30 and counts["letter_sentences"] == 223
    assert counts["m1"]["cited_by"] == {1: 0, 2: 2, 3: 1, 4: 0, 5: 3, 6: 3} and counts["m1"]["distinct"] == 9
    assert counts["m1"]["jaccard"] == pytest.approx(0.673015873015873) and counts["m1"]["unmatched"] == 12
    assert counts["m1"]["words_cited_by"] == {1: 15, 2: 2, 3: 3, 4: 1, 5: 1, 6: 0}
    assert counts["g_items"] == {"ought": 6, "names": 6, "printed": 5} and counts["m2_hits"] == 10
    assert (counts["rounds"], counts["spoken"], counts["listens"]) == (9, 33, 21)
    assert len(record["m2"]) == 10 and len(record["turns"]) == 33


# Part 2 (spec part 2, draft 2): M2's extension, M3b, the sort of M2's kept hits, lengths. Part 1's M2 stays as it was.
SPEC_M2X_EXTRA = (r"\b(last|previous|earlier|first) (time|week|meeting|sitting|chapter|unit)s?\b|"
                  r"\b(we|you|i|he|she|they)('d| had| have)? (said|agreed|promised|asked|talked|decided)\b|"
                  r"\bremember(ed)?\b|\bunits?\b|\bchapters?\b|\bweeks?\b")


def test_m2xs_pattern_is_part_1s_and_the_specs_extension_word_for_word():
    import re
    assert m.M2X.pattern == SPEC_M2 + "|" + SPEC_M2X_EXTRA and m.M2X.flags & re.IGNORECASE
    assert m.M2.pattern == SPEC_M2


def test_m2x_finds_this_books_earlier_sittings_and_part_1s_m2_does_not():
    letter = "Last week we read the dedication. We'd agreed to watch the names. In chapter two the bell rang."
    assert [s for s, _ in m.marker_hits(letter)] == ["Last week we read the dedication."]
    assert [s for s, _ in m.marker_hits(letter, m.M2X)] == [
        "Last week we read the dedication.", "We'd agreed to watch the names.", "In chapter two the bell rang."]


def test_a_later_unit_is_measured_without_unit_1s_items_and_with_its_lengths(tmp_path):
    counts, _ = m.measure_arm(arm_folder(tmp_path), UNIT, m2=m.M2X, items=False)
    assert "g_items" not in counts
    assert counts["letter_words"] == 12 and counts["after_words"] == 4   # 9 and 3 words; 2 and 2


def test_the_hand_readings_sort_m2s_kept_hits_and_count_m3b():
    counts = {"readers": ["ada", "basil"], "letter_sentences": 20}
    record = {"m2": [["ada", "a", ["x"]], ["ada", "b", ["y"]], ["basil", "c", ["z"]]], "turns": [["Ada", 1, "t"]] * 3}
    reads = {"m2_kept": [0, 2], "m2_this_book": [0], "m2_before": [2], "m3": [0], "m3b": [1, 2]}
    got = m.summary(counts, record, reads)
    assert (got["m2_this_book"], got["m2_before"], got["m3b_turns"]) == (1, 1, 2)


@pytest.mark.parametrize("bad", [{"m2_this_book": [1]}, {"m2_this_book": [0], "m2_before": [0, 2]},
                                 {"m2_before": []},
                                 {"m3b": [3]}, {"m3b": [0, 0]}, {"m2_this_book": ["0"]},
                                 {"m2_kept": "02"}, {"m3b": 1}])
def test_a_sort_that_leaves_a_kept_hit_out_or_sorts_one_twice_is_refused(bad):
    counts = {"readers": ["ada", "basil"], "letter_sentences": 20}
    record = {"m2": [["ada", "a", ["x"]], ["ada", "b", ["y"]], ["basil", "c", ["z"]]], "turns": [["Ada", 1, "t"]] * 3}
    reads = {"m2_kept": [0, 2], "m2_this_book": [0], "m2_before": [2]} | bad
    with pytest.raises(ValueError):
        m.summary(counts, record, reads)


@with_g
def test_m2x_on_the_three_unit_1_rooms_gives_the_counts_the_spec_states():
    here = Path(__file__).resolve().parent
    for room, want in (("books/equiano/units/01", 13), ("fresh/F1/books/equiano/units/01", 3),
                       ("fresh/F2/books/equiano/units/01", 2)):
        readers = ("ada", "basil", "cora", "dev", "elin", "felix")
        letters = [(here / room / r / "letter.md").read_text() for r in readers]
        assert sum(len(m.marker_hits(t, m.M2X)) for t in letters) == want, room


def test_measure_arm_counts_with_the_pattern_it_is_given(tmp_path):
    # Mutant "measure_arm ignores m2": part 2 must count with M2X, not silently with part 1's pattern.
    unit = tmp_path / "01"
    (unit / "ada").mkdir(parents=True)
    (unit / "ada" / "letter.md").write_text("In chapter two the bell rang. We'd agreed to listen.")
    assert m.measure_arm(unit, UNIT)[0]["m2_hits"] == 0
    assert m.measure_arm(unit, UNIT, m2=m.M2X)[0]["m2_hits"] == 2


def test_write_arm_passes_part_2s_options_through(tmp_path):
    # Found when measuring the group's unit 2: write_arm called measure_arm without the pattern or the items switch.
    import json
    counts = m.write_arm(arm_folder(tmp_path), UNIT, tmp_path / "out", m2=m.M2X, items=False)
    assert "g_items" not in counts and json.loads((tmp_path / "out" / "counts.json").read_text()) == counts
    assert counts["m2_hits"] == 1   # ada's "Last time we met." hits either pattern; nothing else in the fixture does
