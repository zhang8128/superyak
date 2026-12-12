"""reading.choosing: the rules of the choosing sitting, where the readers pick their next book (spec
docs/superpowers/specs/2026-12-12-reading-group-choosing-design.md, "How a proposal is looked up")."""
from __future__ import annotations

import csv

import pytest

from reading import choosing

E_ACUTE = chr(0xE9)            # one code point
E_COMBINING = "e" + chr(0x301)  # e, then a combining acute accent

HEADER = ["Text#", "Type", "Issued", "Title", "Language", "Authors", "Subjects", "LoCC", "Bookshelves"]


def catalogue(tmp_path, rows):
    """A catalogue in Gutenberg's own form: its header, then one row per book, quoted the way csv quotes."""
    path = tmp_path / "pg_catalog.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for number, kind, title, language, authors in rows:
            w.writerow([number, kind, "2000-01-01", title, language, authors, "", "", ""])
    return path


ROWS = [
    (84, "Text", "Frankenstein; Or, The Modern Prometheus", "en", "Shelley, Mary Wollstonecraft, 1797-1851"),
    (42324, "Text", "Frankenstein; Or, The Modern Prometheus", "en", "Shelley, Mary Wollstonecraft, 1797-1851"),
    (35, "Text", "The Time Machine", "en", "Wells, H. G. (Herbert George), 1866-1946"),
    (2, "Text", "The United States Bill of Rights\nThe Ten Original Amendments", "en", "United States"),
    (135, "Text", "Les Mis" + E_ACUTE + "rables", "en", "Hugo, Victor, 1802-1885"),
    (17489, "Text", "Les Mis" + E_ACUTE + "rables, Tome I", "fr", "Hugo, Victor, 1802-1885"),
    (9000, "Sound", "The Time Machine", "en", "Wells, H. G. (Herbert George), 1866-1946"),
    (9001, "Text", "A Bilingual Reader", "en; fr", "Somebody, Anne"),
    (9002, "Text", "???", "en", "Wells, Somebody"),   # a title with nothing left in normal form
]


# The normal form: lower case, accents dropped, anything not a letter or digit a space, spaces collapsed.

def test_the_normal_form_folds_case_and_punctuation_and_collapses_spaces():
    assert choosing.normal("  Pride & PREJUDICE!!  ") == "pride prejudice"
    assert choosing.normal("H. G. (Herbert George)") == "h g herbert george"


def test_the_normal_form_drops_accents_written_either_way():
    assert choosing.normal("Les Mis" + E_ACUTE + "rables") == "les miserables"
    assert choosing.normal("Les Mis" + E_COMBINING + "rables") == "les miserables"


def test_the_normal_form_folds_rather_than_lowers_and_unpacks_ligatures():
    assert choosing.normal("Stra" + chr(0xDF) + "e") == "strasse"   # sharp s folds to ss
    assert choosing.normal(chr(0xFB01) + "nd") == "find"            # the fi ligature (casefold unpacks it)
    assert choosing.normal("Henry " + chr(0x2167)) == "henry viii"   # one numeral; only NFKD unpacks it


def test_the_normal_form_keeps_digits():
    assert choosing.normal("Twenty Thousand Leagues, 20,000") == "twenty thousand leagues 20 000"


def test_a_title_is_cut_at_its_first_colon_semicolon_or_line_break():
    assert choosing.normal_title("Frankenstein; Or, The Modern Prometheus") == "frankenstein"
    assert choosing.normal_title("Walden: Or, Life in the Woods") == "walden"
    assert choosing.normal_title("The United States Bill of Rights\nThe Ten Original Amendments") == \
        "united states bill of rights"


def test_one_leading_article_is_dropped_and_only_a_whole_word():
    assert choosing.normal_title("The Time Machine") == "time machine"
    assert choosing.normal_title("A Tale of Two Cities") == "tale of two cities"
    assert choosing.normal_title("An Old-Fashioned Girl") == "old fashioned girl"
    assert choosing.normal_title("The The") == "the"
    assert choosing.normal_title("Theory of Colours") == "theory of colours"
    assert choosing.normal_title("Anne of Green Gables") == "anne of green gables"
    assert choosing.normal_title("The") == "the"   # a lone article is the whole title


# The catalogue: only rows a group reading in English can read.

def test_only_text_rows_in_english_are_kept(tmp_path):
    rows = choosing.catalogue_rows(catalogue(tmp_path, ROWS))
    assert sorted(r.number for r in rows) == [2, 35, 84, 135, 9002, 42324]
    assert all(isinstance(r.number, int) for r in rows)


def test_a_row_keeps_its_own_title_and_authors_as_printed(tmp_path):
    rows = {r.number: r for r in choosing.catalogue_rows(catalogue(tmp_path, ROWS))}
    assert rows[2].title == "The United States Bill of Rights\nThe Ten Original Amendments"
    assert rows[35].authors == "Wells, H. G. (Herbert George), 1866-1946"


def test_a_catalogue_without_gutenbergs_columns_is_refused(tmp_path):
    path = tmp_path / "pg_catalog.csv"
    path.write_text("Number,Kind,Name\n1,Text,Something\n", encoding="utf-8")
    with pytest.raises(choosing.ChoosingError, match="columns"):
        choosing.catalogue_rows(path)


# The match: the normal title equal, and the author's last word a word of the row's authors.

@pytest.fixture
def rows(tmp_path):
    return choosing.catalogue_rows(catalogue(tmp_path, ROWS))


def test_a_title_and_an_authors_full_name_find_the_book(rows):
    assert choosing.match("The Time Machine", "H. G. Wells", rows).number == 35


def test_of_several_editions_the_lowest_ebook_number_is_the_book(rows):
    assert choosing.match("Frankenstein", "Mary Shelley", rows).number == 84


def test_the_proposal_may_give_the_subtitle_or_leave_it_out(rows):
    assert choosing.match("Frankenstein; or, the Modern Prometheus", "Shelley", rows).number == 84


def test_a_title_written_with_or_without_its_accent_finds_the_same_book(rows):
    assert choosing.match("Les Miserables", "Victor Hugo", rows).number == 135
    assert choosing.match("les mis" + E_COMBINING + "rables", "hugo", rows).number == 135


def test_the_right_title_by_the_wrong_author_is_no_match(rows):
    assert choosing.match("The Time Machine", "Jules Verne", rows) is None


def test_the_author_is_matched_by_the_last_word_given(rows):
    assert choosing.match("The Time Machine", "Herbert Smith", rows) is None   # Herbert is in Wells's row; Smith isn't


def test_a_book_not_in_the_catalogue_is_no_match(rows):
    assert choosing.match("Mistborn: The Well of Ascension", "Brandon Sanderson", rows) is None


def test_a_title_is_matched_whole_not_as_a_prefix(rows):
    assert choosing.match("The Time", "Wells", rows) is None


def test_an_author_word_must_be_a_whole_word_of_the_authors(rows):
    assert choosing.match("The Time Machine", "Well", rows) is None


def test_an_empty_title_or_author_is_no_match(rows):
    assert choosing.match("", "Wells", rows) is None
    assert choosing.match("The Time Machine", "", rows) is None
    assert choosing.match("...", "!!", rows) is None
    assert choosing.match("???", "Wells", rows) is None   # an empty title matches no row
