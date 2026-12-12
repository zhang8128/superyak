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


# When the first-cut titles match nothing, a title may still be found at Gutenberg's other subtitle marks (a comma,
# a full stop, ! or ?, an opening bracket, an em dash): the readers' own titles on 2026-12-12 missed Equiano this way.

EM_DASH = chr(0x2014)
EQUIANO = ("The Interesting Narrative of the Life of Olaudah Equiano, Or Gustavus Vassa, The African\n"
           "Written By Himself")
HEAD_ROWS = ROWS + [
    (15399, "Text", EQUIANO, "en", "Equiano, Olaudah, 1745-1797"),
    (9010, "Text", "The Son of Monte-Cristo, Volume I", "en", "Lermina, Jules, 1839-1915"),
    (9011, "Text", "The Son of Monte-Cristo", "en", "Lermina, Jules, 1839-1915"),
    (9020, "Text", "Uncle Tom's Cabin", "en", "Stowe, Harriet Beecher, 1811-1896"),
    (9200, "Text", "Alpha Beta, Delta", "en", "Colon, Cy"),
] + [(9100 + k, "Text", f"Alpha{mark} Beta Gamma", "en", f"Mark{k}, Ann") for k, mark in
     enumerate([",", ".", "!", "?", " (", " " + EM_DASH])]


@pytest.fixture
def head_rows(tmp_path):
    return choosing.catalogue_rows(catalogue(tmp_path, HEAD_ROWS))


@pytest.mark.parametrize("title", ["The Interesting Narrative of the Life of Olaudah Equiano",
                                   "Interesting Narrative of the Life of Olaudah Equiano"])
def test_a_title_given_up_to_a_comma_finds_the_book_whose_subtitle_follows_it(head_rows, title):
    assert choosing.match(title, "Olaudah Equiano", head_rows).number == 15399


def test_a_title_given_whole_finds_a_title_gutenberg_breaks_over_two_lines(head_rows):
    felix = ("The Interesting Narrative of the Life of Olaudah Equiano, or Gustavus Vassa, the African. Written by "
             "Himself.")
    assert choosing.match(felix, "Equiano", head_rows).number == 15399


def test_a_proposal_may_add_a_subtitle_after_a_comma_that_the_catalogue_leaves_out(head_rows):
    assert choosing.match("Uncle Tom's Cabin, or Life Among the Lowly", "Harriet Beecher Stowe",
                          head_rows).number == 9020


def test_a_match_of_the_first_cut_comes_before_a_lower_numbered_volume(head_rows):
    assert choosing.match("The Son of Monte-Cristo", "Jules Lermina", head_rows).number == 9011


@pytest.mark.parametrize("k", range(6))
def test_each_of_gutenbergs_other_subtitle_marks_ends_a_head(head_rows, k):
    assert choosing.match("Alpha", f"Ann Mark{k}", head_rows).number == 9100 + k


def test_a_head_ends_only_at_a_mark_not_inside_a_title(head_rows):
    assert choosing.match("Interesting Narrative", "Equiano", head_rows) is None
    assert choosing.match("Alpha Beta", "Mark0", head_rows) is None


def test_a_title_gutenberg_breaks_over_two_lines_may_be_given_on_one_with_a_space(head_rows):
    one_line = ("The Interesting Narrative of the Life of Olaudah Equiano, or Gustavus Vassa, the African Written by "
                "Himself")
    assert choosing.match(one_line, "Equiano", head_rows).number == 15399


def test_a_proposals_whole_title_is_matched_even_when_it_holds_a_colon_the_catalogue_lacks(head_rows):
    assert choosing.match("Alpha: Beta", "Cy Colon", head_rows).number == 9200


def test_a_mark_at_the_start_of_a_title_makes_no_empty_head(head_rows):
    assert choosing.match("(A Lost Book)", "Wells", head_rows) is None   # row 9002 by Wells has an empty title


def test_a_head_still_needs_the_authors_last_word(head_rows):
    assert choosing.match("The Interesting Narrative of the Life of Olaudah Equiano", "Gustavus Vassa",
                          head_rows) is None


def test_an_author_word_must_be_a_whole_word_of_the_authors(rows):
    assert choosing.match("The Time Machine", "Well", rows) is None


def test_an_empty_title_or_author_is_no_match(rows):
    assert choosing.match("", "Wells", rows) is None
    assert choosing.match("The Time Machine", "", rows) is None
    assert choosing.match("...", "!!", rows) is None
    assert choosing.match("???", "Wells", rows) is None   # an empty title matches no row


# A proposal's first line: BOOK: <title> | <author>. Anything else is kept as no proposal.

def test_a_book_line_gives_its_title_and_author():
    assert choosing.read_book_line("BOOK: The Time Machine | H. G. Wells\nBecause it asks what lasts.") == \
        ("The Time Machine", "H. G. Wells")


def test_blank_lines_before_the_book_line_and_spaces_around_it_are_allowed():
    assert choosing.read_book_line("\n\n  BOOK:Frankenstein|Mary Shelley  \n") == ("Frankenstein", "Mary Shelley")


def test_a_title_holding_a_bar_is_cut_at_the_last_one():
    assert choosing.read_book_line("BOOK: Either | Or | Kierkegaard") == ("Either | Or", "Kierkegaard")


@pytest.mark.parametrize("reply", [
    "",
    "I'd like us to read The Time Machine, by Wells.",
    "BOOK: The Time Machine",                      # no author
    "BOOK: | H. G. Wells",                         # no title
    "BOOK: The Time Machine |   ",                 # an empty author
    "BOOK: ... | !!",                              # nothing left in normal form
    "book: The Time Machine | H. G. Wells",        # the word is BOOK, as the prompt writes it
    "**BOOK:** The Time Machine | H. G. Wells",
    "Here is mine.\nBOOK: The Time Machine | H. G. Wells",  # not the first line
])
def test_a_reply_without_a_book_line_is_no_proposal(reply):
    assert choosing.read_book_line(reply) is None


# A pick's first line: PICK: <n>, one of the n available books. Anything else is kept as no pick.

def test_a_pick_line_gives_its_number():
    assert choosing.read_pick_line("PICK: 2\nThe second, for its ending.", available=3) == 2
    assert choosing.read_pick_line("\n PICK:3 ", available=3) == 3
    assert choosing.read_pick_line("PICK: 1   \nThe first.", available=3) == 1


@pytest.mark.parametrize("reply", ["PICK: 0", "PICK: 4", "PICK: -1", "PICK: two", "PICK: 2.", "PICK: 2 or 3",
                                   "pick: 2", "I pick 2.", "", "Mine.\nPICK: 2"])
def test_a_reply_without_a_valid_pick_line_is_no_pick(reply):
    assert choosing.read_pick_line(reply, available=3) is None


def test_with_nothing_available_no_reply_is_a_pick():
    assert choosing.read_pick_line("PICK: 1", available=0) is None


# The look-up: Andy's files first, then the catalogue; one key per book, and the line the readers see.

from reading import books  # noqa: E402

FILES = {"final-empire": books.BOOKS["final-empire"]}


def test_andys_copy_of_the_final_empire_is_named_by_both_its_titles():
    entry = books.BOOKS["final-empire"]
    assert entry.titles == ("The Final Empire", "Mistborn") and entry.author == "Brandon Sanderson"


@pytest.mark.parametrize("title", ["Mistborn: The Final Empire", "The Final Empire", "Mistborn", "final empire!"])
def test_a_book_andy_gave_as_a_file_is_found_by_any_of_its_titles(rows, title):
    key, line = choosing.look_up(title, "Brandon Sanderson", rows, FILES)
    assert key == ("file", "final-empire")
    assert line == "available: Andy's file final-empire, The Final Empire, Brandon Sanderson"


def test_a_file_needs_its_author_too(rows):
    assert choosing.look_up("The Final Empire", "Robin Hobb", rows, FILES)[0][0] == "not found"


def test_a_files_author_word_must_be_a_whole_word():
    assert choosing.match_file("The Final Empire", "Sanders", FILES) is None


def test_of_two_files_with_one_name_the_first_key_in_sorted_order_is_the_book():
    rule = books.BOOKS["final-empire"].rule
    twin = books.Book("0" * 64, rule, 0, ("Frankenstein",), "Mary Shelley")
    assert choosing.match_file("Frankenstein", "Shelley", {"b-copy": twin, "a-copy": twin}) == "a-copy"


def test_a_file_is_not_matched_by_an_empty_title_or_author():
    assert choosing.match_file("", "Sanderson", FILES) is None
    assert choosing.match_file("The Final Empire", "", FILES) is None


def test_the_look_up_refuses_a_proposal_with_nothing_to_match(rows):
    with pytest.raises(choosing.ChoosingError, match="title and an author"):
        choosing.look_up("...", "Sanderson", rows, FILES)
    with pytest.raises(choosing.ChoosingError, match="title and an author"):
        choosing.look_up("The Final Empire", "", rows, FILES)


def test_andys_file_counts_before_the_catalogue(rows):
    files = dict(FILES, frank=books.Book("0" * 64, books.BOOKS["final-empire"].rule, 0, ("Frankenstein",),
                                         "Mary Shelley"))
    assert choosing.look_up("Frankenstein", "Mary Shelley", rows, files)[0] == ("file", "frank")


def test_a_book_in_the_catalogue_is_keyed_by_its_ebook_number_and_shown_as_printed(rows):
    key, line = choosing.look_up("Frankenstein", "Mary Shelley", rows, FILES)
    assert key == ("gutenberg", 84)
    assert line == ("available: Gutenberg #84, Frankenstein; Or, The Modern Prometheus, "
                    "Shelley, Mary Wollstonecraft, 1797-1851")
    assert choosing.look_up("FRANKENSTEIN; or, The Modern Prometheus", "Shelley", rows, FILES)[0] == key


def test_a_catalogue_title_on_two_lines_is_shown_on_one(rows):
    line = choosing.look_up("The United States Bill of Rights", "United States", rows, FILES)[1]
    assert line == ("available: Gutenberg #2, The United States Bill of Rights The Ten Original Amendments, "
                    "United States")


def test_a_book_not_found_is_keyed_by_its_normal_title_and_last_author_word(rows):
    key, line = choosing.look_up("The Well of Ascension", "Brandon Sanderson", rows, FILES)
    assert key == ("not found", "well of ascension", "sanderson")
    assert line == "not available: not found in the catalogue or Andy's files"
    assert choosing.look_up("well of ascension!", "Sanderson", rows, FILES)[0] == key


def test_books_are_listed_once_each_at_their_first_place():
    a, b, c = ("gutenberg", 1), ("gutenberg", 2), ("not found", "x", "y")
    assert choosing.in_order([a, b, a, None, c, b]) == [a, b, c]


# The book: the most picks; a tie drawn by random.Random(20261212) over the tied books in proposal order.

A, B, C = ("gutenberg", 84), ("gutenberg", 35), ("gutenberg", 135)


def test_the_available_book_with_the_most_picks_is_the_book():
    assert choosing.the_book([A, B, C], picks=[2, 2, 1, None, 3, 2], proposed=[A, B, C]) == B


def test_a_tie_is_drawn_by_the_fixed_seed_over_the_tied_books_in_proposal_order():
    # random.Random(20261212).choice draws index 1 of two or of three: read 12-12 and pinned here.
    assert choosing.the_book([A, B, C], picks=[1, 2, 1, 2, 3, None], proposed=[A, B, C]) == B
    assert choosing.the_book([B, A, C], picks=[1, 2, 1, 2, 3, None], proposed=[B, A, C]) == A
    assert choosing.the_book([A, B, C], picks=[1, 2, 3], proposed=[A, B, C]) == B


def test_the_seed_is_the_one_the_spec_fixed_before_any_run():
    assert choosing.SEED == 20261212   # another seed can draw the same index for small ties, so it is pinned itself


def test_the_same_tie_gives_the_same_book_every_time():
    assert {choosing.the_book([A, B], picks=[1, 2], proposed=[A, B]) for _ in range(20)} == {B}


def test_with_no_counted_pick_the_most_proposed_available_book_is_the_book():
    missing = ("not found", "well of ascension", "sanderson")
    proposed = [A, B, B, None, missing, missing, missing]
    assert choosing.the_book([A, B], picks=[None] * 6, proposed=proposed) == B


def test_with_no_counted_pick_the_count_of_proposals_decides_not_a_draw_among_all():
    assert choosing.the_book([A, B], picks=[None, None, None], proposed=[A, A, B]) == A   # a draw would give B


def test_with_no_counted_pick_a_tie_of_proposals_is_drawn_the_same_way():
    assert choosing.the_book([A, B, C], picks=[None, None], proposed=[A, B, C]) == B


def test_with_nothing_available_there_is_no_book():
    assert choosing.the_book([], picks=[None, None], proposed=[("not found", "x", "y"), None]) is None


def test_a_pick_outside_the_available_books_is_refused():
    with pytest.raises(choosing.ChoosingError, match="pick"):
        choosing.the_book([A, B], picks=[3], proposed=[A, B])
    with pytest.raises(choosing.ChoosingError, match="pick"):
        choosing.the_book([A, B], picks=[0], proposed=[A, B])


def test_the_available_books_must_be_distinct():
    with pytest.raises(choosing.ChoosingError, match="once"):
        choosing.the_book([A, A], picks=[1], proposed=[A])


# The opening: one entry, from the check, that every reader hears whole before anyone speaks. meeting() never plays a
# reader's own entries back to it, so a proposal as its proposer's entry would hide that proposal's line from it.

GUT = "available: Gutenberg #84, Frankenstein; Or, The Modern Prometheus, Shelley, Mary Wollstonecraft, 1797-1851"
NOT = "not available: not found in the catalogue or Andy's files"


def test_the_opening_gives_each_proposal_in_its_readers_words_and_the_checks_line_under_it():
    well = "  BOOK: The Well of Ascension | Brandon Sanderson\nTo see what happens.  "
    frank = "BOOK: Frankenstein | Mary Shelley\nFor the creature."
    text = choosing.opening([("ada", frank, GUT), ("basil", well, NOT)])
    assert text == (
        "Ada proposes:\n\nBOOK: Frankenstein | Mary Shelley\nFor the creature.\n\nThe check: " + GUT + "\n\n"
        "Basil proposes:\n\nBOOK: The Well of Ascension | Brandon Sanderson\nTo see what happens.\n\nThe check: " + NOT)


def test_a_reply_that_is_no_proposal_is_shown_and_says_why():
    text = choosing.opening([("cora", "I'd like something with the sea in it.", None)])
    assert text == ("Cora's reply is not a proposal (its first line is not BOOK: <title> | <author>):\n\n"
                    "I'd like something with the sea in it.")


def test_an_empty_reply_is_shown_as_nothing_said():
    assert choosing.opening([("dev", "   ", None)]) == \
        "Dev's reply is not a proposal (its first line is not BOOK: <title> | <author>):\n\n(said nothing)"


def test_the_opening_keeps_the_readers_order():
    text = choosing.opening([("felix", "x", None), ("ada", "y", None)])
    assert text.index("Felix") < text.index("Ada")


def test_a_proposal_without_a_check_line_is_refused():
    with pytest.raises(choosing.ChoosingError, match="check"):
        choosing.opening([("ada", "BOOK: Frankenstein | Mary Shelley", None)])


def test_a_check_line_on_a_reply_that_is_no_proposal_is_refused():
    with pytest.raises(choosing.ChoosingError, match="check"):
        choosing.opening([("ada", "Something by the sea.", NOT)])


# The picks turn shows the available books numbered in proposal order, each with who proposed it.

def test_the_available_books_are_numbered_in_proposal_order_with_their_proposers():
    shown = choosing.numbered([(("gutenberg", 84), GUT, ["ada", "dev"]), (("file", "final-empire"),
                               "available: Andy's file final-empire, The Final Empire, Brandon Sanderson", ["basil"])])
    assert shown == ("1. Gutenberg #84, Frankenstein; Or, The Modern Prometheus, Shelley, Mary Wollstonecraft, "
                     "1797-1851 (proposed by Ada and Dev)\n"
                     "2. Andy's file final-empire, The Final Empire, Brandon Sanderson (proposed by Basil)")


def test_three_proposers_are_listed_with_commas():
    shown = choosing.numbered([(("gutenberg", 84), GUT, ["ada", "cora", "elin"])])
    assert shown.endswith("(proposed by Ada, Cora and Elin)")


def test_only_available_books_can_be_numbered():
    with pytest.raises(choosing.ChoosingError, match="available"):
        choosing.numbered([(("not found", "x", "y"), NOT, ["ada"])])


def test_a_book_with_nobody_proposing_it_is_refused():
    with pytest.raises(choosing.ChoosingError, match="proposed"):
        choosing.numbered([(("gutenberg", 84), GUT, [])])


# The author's titles a second try shows (spec draft 3, step 2): rows by authors named like the proposal's, scored by
# the distinct words their whole_title shares with the title given, then by ebook number; at most 20, then a count.

O_UMLAUT = chr(0xF6)
LAGERLOF = "Lagerl" + O_UMLAUT + "f, Selma, 1858-1940"
AUTHOR_ROWS = [
    (56158, "Text", "The Story of G" + O_UMLAUT + "sta Berling", "en", LAGERLOF + "; Flach, Pauline Bancroft"),
    (5161, "Text", "The Treasure", "en", LAGERLOF),
    (14273, "Text", "Invisible Links", "en", LAGERLOF),
    (76681, "Text", "Liliecrona's home", "en", LAGERLOF + "; Barwell, Anna [Translator]"),
    (300, "Text", "A Saga of Elsewhere", "en", "Lagerlofsson, Nils"),        # a longer name, not a whole word
    (301, "Text", "Saga of the North\nA Tale", "en", "Other, Ann; Lagerlof, Erik"),
    (1, "Text", "Alpha Beta", "en", "Rep, Ann"),
    (2, "Text", "Alpha Alpha Alpha", "en", "Rep, Ann"),
    (11, "Text", "A Thing the Sea", "en", "Art, Ann"),
    (12, "Text", "Saga", "en", "Art, Ann"),
    (31, "Text", "Tale", "en", "Bard, Ann"),
    (32, "Text", "A Tale", "en", "Bard, Ann"),
] + [(1000 + k, "Text", f"Book {k}", "en", "Dickens, Charles, 1812-1870") for k in range(25)]


@pytest.fixture
def author_rows(tmp_path):
    return choosing.catalogue_rows(catalogue(tmp_path, AUTHOR_ROWS))


def test_the_authors_titles_come_closest_to_the_title_given_first_then_by_number(author_rows):
    lines = choosing.author_titles("G" + O_UMLAUT + "sta Berling's Saga", "Selma Lagerl" + O_UMLAUT + "f",
                                   author_rows)
    assert lines == [
        "Gutenberg #56158, The Story of G" + O_UMLAUT + "sta Berling, " + LAGERLOF + "; Flach, Pauline Bancroft",
        "Gutenberg #301, Saga of the North A Tale, Other, Ann; Lagerlof, Erik",              # saga: 1
        "Gutenberg #76681, Liliecrona's home, " + LAGERLOF + "; Barwell, Anna [Translator]",  # s: 1
        "Gutenberg #5161, The Treasure, " + LAGERLOF,
        "Gutenberg #14273, Invisible Links, " + LAGERLOF,
    ]


def test_a_shared_word_counts_once_however_often_it_appears(author_rows):
    assert choosing.author_titles("Alpha Alpha Delta", "Ann Rep", author_rows) == [
        "Gutenberg #1, Alpha Beta, Rep, Ann", "Gutenberg #2, Alpha Alpha Alpha, Rep, Ann"]


def test_the_title_given_loses_its_leading_article_before_words_are_shared(author_rows):
    assert choosing.author_titles("The Saga", "Art", author_rows) == [
        "Gutenberg #12, Saga, Art, Ann", "Gutenberg #11, A Thing the Sea, Art, Ann"]


def test_a_catalogue_title_loses_its_leading_article_before_words_are_shared(author_rows):
    assert choosing.author_titles("Once a King", "Bard", author_rows) == [
        "Gutenberg #31, Tale, Bard, Ann", "Gutenberg #32, A Tale, Bard, Ann"]


def test_at_most_twenty_titles_are_shown_then_how_many_more_by_the_name_as_given(author_rows):
    lines = choosing.author_titles("Great Expectations", "Charles Dickens", author_rows)
    assert lines[:20] == [f"Gutenberg #{1000 + k}, Book {k}, Dickens, Charles, 1812-1870" for k in range(20)]
    assert lines[20:] == ["and 5 more by authors named Dickens"]
    lines = choosing.author_titles("Great Expectations", "Charles Dickens", author_rows, cap=25)
    assert len(lines) == 25 and not lines[-1].startswith("and ")


def test_the_count_names_the_author_as_the_reader_gave_it(author_rows):
    lines = choosing.author_titles("Nothing Like It", "Selma Lagerl" + O_UMLAUT + "f", author_rows, cap=2)
    assert lines[-1] == "and 3 more by authors named Lagerl" + O_UMLAUT + "f"


def test_an_author_with_no_titles_gives_an_empty_list(author_rows):
    assert choosing.author_titles("Mistborn", "Brandon Sanderson", author_rows) == []


def test_the_authors_titles_need_a_title_and_an_author(author_rows):
    for title, author in [("", "Dickens"), ("Bleak House", ""), ("???", "Dickens")]:
        with pytest.raises(choosing.ChoosingError, match="a title and an author"):
            choosing.author_titles(title, author, author_rows)
