"""reading.books: each book's committed unit rule, pinned to its source file's sha256."""
from __future__ import annotations

import hashlib

import pytest

from reading import books
from reading.texts import Rule, TextError
from epub_fixtures import BOOK, RULE, epub, page


def test_the_final_empire_rule_is_the_one_measured_on_andys_copy():
    entry = books.BOOKS["final-empire"]
    assert entry.source_sha256 == "3bc08c04608236a68557f9f80cd5fc5b606ec54b58bdc59713724837be12a633"
    assert entry.rule.headings == ("PROLOGUE",) + tuple(str(n) for n in range(1, 39)) + ("EPILOGUE",)
    assert entry.rule.divider == r"PART [A-Z]+" and entry.rule.end == "ARS ARCANUM" and entry.rule.start == "MISTBORN"
    assert entry.rule.epigraph_before



EQUIANO_TITLE_PAGE = ("THE INTERESTING NARRATIVE OF THE LIFE OF OLAUDAH EQUIANO, OR GUSTAVUS VASSA, THE AFRICAN. "
                      "WRITTEN BY HIMSELF.")


def test_equianos_rule_is_the_one_measured_on_gutenbergs_epub3():
    # The readers' first choosing settled on it (12-12). Unit 1 is the title page and the dedication; the subscribers'
    # list and the contents are dropped up to chapter I; chapter IX's heading has no full stop in the book; the end is
    # Gutenberg's note after chapter XII's footnotes, so chapter XII keeps its notes as every chapter does.
    entry = books.BOOKS["equiano"]
    assert entry.source_sha256 == "7179ce6c76904a453e3db4a35755e2b1563c88b5febee47bf8de565772b31eb2"
    assert entry.rule.headings == (EQUIANO_TITLE_PAGE, "CHAPTER I.", "CHAP. II.", "CHAP. III.", "CHAP. IV.",
                                   "CHAP. V.", "CHAP. VI.", "CHAP. VII.", "CHAP. VIII.", "CHAP. IX", "CHAP. X.",
                                   "CHAP. XI.", "CHAP. XII.")
    assert entry.rule.divider == r"LIST of SUBSCRIBERS\."
    assert entry.rule.end == "New original cover art included with this eBook is granted to the public domain."
    assert entry.rule.start is None and not entry.rule.epigraph_before and entry.dropped_words == 2709



def test_equianos_labels_are_what_the_readers_are_told_one_per_unit():
    # Choosing spec draft 5 (review 4's suggestion 1): what a sitting calls each unit, beside the rule that makes it.
    assert books.BOOKS["equiano"].labels == (
        "the title page and the dedication", "Chapter I", "Chapter II", "Chapter III", "Chapter IV", "Chapter V",
        "Chapter VI", "Chapter VII", "Chapter VIII", "Chapter IX", "Chapter X", "Chapter XI", "Chapter XII")


JERUSALEM_HEADINGS = ("I", "II", "III", "IV", "AT THE SCHOOLMASTER'S", '"AND THEY SAW HEAVEN OPEN"',
                      "KARIN, DAUGHTER OF INGMAR", "IN ZION", "THE WILD HUNT", "HELLGUM", "THE NEW WAY",
                      'LOSS OF "L\'UNIVERS"', "HELLGUM'S LETTER", "THE BIG LOG", "THE INGMAR FARM",
                      "HOEK MATTS ERICSSON", "THE AUCTION", "GERTRUDE", "THE DEAN'S WIDOW",
                      "THE DEPARTURE OF THE PILGRIMS")


def test_jerusalems_rule_is_the_one_measured_on_gutenbergs_epub3():
    # The readers' second choosing settled on it (12-12). Chapter I opens unit 1: Gutenberg's header, the title page,
    # the contents and Henry Goddard Leach's Introduction are dropped before it (choosing-2 spec, draft 3, decision 1).
    # "BOOK TWO" and "BOOK THREE" stand alone before their first chapters; the end is the licence's heading.
    entry = books.BOOKS["jerusalem"]
    assert entry.source_sha256 == "6cd55710d2c19bfff41e6eabe35c42247b4cba933db1c17b99aa4e6ef7583cc1"
    assert entry.rule.headings == JERUSALEM_HEADINGS
    assert entry.rule.divider == r"BOOK (TWO|THREE)"
    assert entry.rule.end == "THE FULL PROJECT GUTENBERG\u2122 LICENSE"
    assert entry.rule.start is None and not entry.rule.epigraph_before and entry.dropped_words == 2663


def test_jerusalems_labels_are_what_the_readers_are_told_one_per_unit():
    assert books.BOOKS["jerusalem"].labels == (
        "Book One: The Ingmarssons, chapter I", "Book One: The Ingmarssons, chapter II",
        "Book One: The Ingmarssons, chapter III", "Book One: The Ingmarssons, chapter IV",
        "Book Two: At the Schoolmaster's", 'Book Two: "And They Saw Heaven Open"',
        "Book Two: Karin, Daughter of Ingmar",
        "Book Two: In Zion", "Book Two: The Wild Hunt", "Book Two: Hellgum", "Book Two: The New Way",
        'Book Three: Loss of "L\'Univers"', "Book Three: Hellgum's Letter", "Book Three: The Big Log",
        "Book Three: The Ingmar Farm", "Book Three: Hoek Matts Ericsson", "Book Three: The Auction",
        "Book Three: Gertrude", "Book Three: The Dean's Widow", "Book Three: The Departure of the Pilgrims")


MARY_PRINCE_HEADINGS = ("THE", "THE HISTORY OF MARY PRINCE, A WEST INDIAN SLAVE.", "My new master was a Captain I",
                        "We were nearly four weeks on the voyage", "Mr. Wood took me with him to Antigua",
                        "About this time my master and mistress were going to England", "SUPPLEMENT",
                        "Here perhaps we might safely leave the case", "NARRATIVE OF LOUIS ASA-ASA,")


def test_mary_princes_rule_is_the_one_measured_on_gutenbergs_epub3():
    # The readers' third choosing settled on it (12-13). Her History has no chapters: it is cut where she is sold or
    # carried somewhere new; Pringle's notes follow the units that cite them (choosing-3 spec, drafts 3 to 5). Every
    # heading is kept, the book's own line opening its unit, with no start marker: the dry run showed a dropped
    # heading taking "THE" from the title page and "SUPPLEMENT" from its own heading (draft 5).
    entry = books.BOOKS["mary-prince"]
    assert entry.source_sha256 == "352008e2477bf88c39a791a76675a2145c1baa811bbbd9a6cbeef7142a2acd3a"
    assert entry.rule.headings == MARY_PRINCE_HEADINGS and entry.rule.kept == MARY_PRINCE_HEADINGS
    assert entry.rule.start is None and entry.rule.notes == "FOOTNOTES:"
    assert entry.rule.end == "THE FULL PROJECT GUTENBERG\u2122 LICENSE"
    assert entry.rule.divider is None and not entry.rule.epigraph_before and entry.dropped_words == 2678


def test_mary_princes_labels_are_what_the_readers_are_told_one_per_unit():
    assert books.BOOKS["mary-prince"].labels == (
        "the title page and the editor's preface", "her History, part 1 of 5", "her History, part 2 of 5",
        "her History, part 3 of 5", "her History, part 4 of 5", "her History, part 5 of 5",
        "the editor's Supplement, part 1 of 2", "the editor's Supplement, part 2 of 2",
        "the Narrative of Louis Asa-Asa")


HEART_OF_DARKNESS_HEADINGS = ("I", "\u201cI left in a French steamer",
                              "\u201cMy first interview with the manager was curious.", "II",
                              "\u201cIt developed itself, I should say,", "III", "\u201cWhen next day we left at noon")


def test_heart_of_darknesss_rule_is_the_one_measured_on_gutenbergs_epub3():
    # The readers' fourth choosing settled on it (12-13). Its three chapters are cut into seven parts where Marlow's
    # tale turns, each at most 20 passages, because a reader's context grows 1,770 tokens a passage and the whole
    # first chapter projects past anything run (choosing-4 spec, drafts 3 and 4). The bare chapter headings are
    # dropped; the four cuts are kept, their paragraphs opening their units. Dropped: 2,673 words outside any
    # paragraph (draft 3 pinned 408, the words the rule leaves outside the units; review 3).
    entry = books.BOOKS["heart-of-darkness"]
    assert entry.source_sha256 == "a84116057e8194246e5121c7fa7b4c87d67deab11e08d4058f0f618fe8352d7e"
    assert entry.rule.headings == HEART_OF_DARKNESS_HEADINGS
    assert entry.rule.kept == tuple(h for h in HEART_OF_DARKNESS_HEADINGS if h not in ("I", "II", "III"))
    assert entry.rule.start is None and entry.rule.notes is None
    assert entry.rule.end == "New original cover art included with this eBook is granted to the public domain."
    assert entry.rule.divider is None and not entry.rule.epigraph_before and entry.dropped_words == 2673


def test_heart_of_darknesss_labels_name_the_chapter_and_the_part():
    assert books.BOOKS["heart-of-darkness"].labels == (
        "chapter I, part 1 of 3", "chapter I, part 2 of 3", "chapter I, part 3 of 3", "chapter II, part 1 of 2",
        "chapter II, part 2 of 2", "chapter III, part 1 of 2", "chapter III, part 2 of 2")


def test_the_princess_and_the_goblins_rule_is_the_one_measured_on_gutenbergs_epub3():
    # The readers' fifth choosing settled on it (12-13). Thirty-two chapters headed "CHAPTER 1" to "CHAPTER 32", each
    # followed by its title paragraph, which opens the unit as the page does; read one chapter a sitting: the largest
    # is 14 passages, under the measured ceiling (choosing-5 spec, drafts 3 and 4). Dropped: 2,838 words outside any
    # paragraph.
    entry = books.BOOKS["princess-and-the-goblin"]
    assert entry.source_sha256 == "ad1f1187678d1fd875a746c2935241ccad8accbb72e7af29da3042b691ab57fe"
    assert entry.rule.headings == tuple(f"CHAPTER {n}" for n in range(1, 33))
    assert entry.rule.kept == () and entry.rule.notes is None and entry.rule.start is None
    assert entry.rule.end == "THE FULL PROJECT GUTENBERG\u2122 LICENSE"
    assert entry.rule.divider is None and not entry.rule.epigraph_before and entry.dropped_words == 2838


def test_the_princess_and_the_goblins_labels_name_each_chapter_by_number():
    assert books.BOOKS["princess-and-the-goblin"].labels == tuple(f"chapter {n}" for n in range(1, 33))


def test_the_earlier_books_have_no_kept_cuts_and_no_notes():
    for key in ("final-empire", "equiano", "jerusalem", "princess-and-the-goblin"):
        assert books.BOOKS[key].rule.kept == () and books.BOOKS[key].rule.notes is None


def test_the_final_empire_has_no_labels_here_its_sittings_keep_their_own():
    assert books.BOOKS["final-empire"].labels == ()


@pytest.mark.parametrize("key", sorted(books.BOOKS))
def test_a_book_with_labels_has_one_for_each_unit(key):
    entry = books.BOOKS[key]
    assert entry.labels == () or len(entry.labels) == len(entry.rule.headings)

def test_a_gutenberg_book_with_a_rule_is_never_offered_as_andys_file():
    from reading import choosing
    assert books.BOOKS["equiano"].titles == () and books.BOOKS["equiano"].author == ""
    assert books.BOOKS["jerusalem"].titles == () and books.BOOKS["jerusalem"].author == ""
    assert books.BOOKS["mary-prince"].titles == () and books.BOOKS["mary-prince"].author == ""
    assert books.BOOKS["heart-of-darkness"].titles == () and books.BOOKS["heart-of-darkness"].author == ""
    assert choosing.match_file("Heart of Darkness", "Joseph Conrad", books.BOOKS) is None
    assert books.BOOKS["princess-and-the-goblin"].titles == () and books.BOOKS["princess-and-the-goblin"].author == ""
    assert choosing.match_file("The Princess and the Goblin", "George MacDonald", books.BOOKS) is None
    assert choosing.match_file("The History of Mary Prince", "Mary Prince", books.BOOKS) is None
    assert choosing.match_file("Jerusalem", "Selma Lagerl\u00f6f", books.BOOKS) is None
    assert choosing.match_file("The Interesting Narrative of the Life of Olaudah Equiano", "Olaudah Equiano",
                               books.BOOKS) is None


def test_a_book_is_split_only_from_the_file_it_was_measured_on(tmp_path, monkeypatch):
    path = epub(tmp_path, {"a.html": page(*BOOK)}, spine=["a.html"])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setitem(books.BOOKS, "test", books.Book(digest, RULE, dropped_words=0))
    assert [u.title for u in books.book_units("test", path)] == ["PROLOGUE", "1", "2", "EPILOGUE"]
    monkeypatch.setitem(books.BOOKS, "test", books.Book("0" * 64, RULE, dropped_words=0))
    with pytest.raises(TextError, match="sha256"):
        books.book_units("test", path)


def test_a_parse_that_drops_a_different_amount_is_refused(tmp_path, monkeypatch):
    # Same file, same parser: the same words dropped. A change in either shows here, before any bytes are compared.
    path = epub(tmp_path, {"a.html": page(*BOOK)}, spine=["a.html"])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setitem(books.BOOKS, "test", books.Book(digest, RULE, dropped_words=1))
    with pytest.raises(TextError, match="dropped 0 words, not 1"):
        books.book_units("test", path)


def test_a_books_units_carry_their_epigraphs(tmp_path, monkeypatch):
    html = ('<html xmlns="http://www.w3.org/1999/xhtml"><body><p>PROLOGUE</p><p>a</p>'
            "<blockquote><blockquote><i>An epigraph.</i></blockquote></blockquote><p>1</p><p>b</p></body></html>")
    path = epub(tmp_path, {"a.html": html}, spine=["a.html"])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rule = Rule(headings=("PROLOGUE", "1"), epigraph_before=True)
    monkeypatch.setitem(books.BOOKS, "test", books.Book(digest, rule, dropped_words=0))
    assert [u.text for u in books.book_units("test", path)] == ["a", "An epigraph.\n\nb"]


def test_a_quote_left_open_keeps_each_chapter_in_its_own_unit(tmp_path, monkeypatch):
    # The fault the Mac six read around (12-11): one blockquote left open made every later paragraph a quote, so at
    # each heading the whole chapter before it moved into the next unit as its "epigraph".
    html = ('<html xmlns="http://www.w3.org/1999/xhtml"><body><p>PROLOGUE</p><p>a</p>'
            "<blockquote><blockquote><i>A quote.</i></blockquote><p>b</p>"
            "<blockquote><blockquote><i>An epigraph.</i></blockquote></blockquote><p>1</p><p>c</p>"
            "<blockquote><blockquote><i>Another.</i></blockquote></blockquote><p>2</p><p>d</p></body></html>")
    path = epub(tmp_path, {"a.html": html}, spine=["a.html"])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rule = Rule(headings=("PROLOGUE", "1", "2"), epigraph_before=True)
    monkeypatch.setitem(books.BOOKS, "test", books.Book(digest, rule, dropped_words=0))
    assert [u.text for u in books.book_units("test", path)] == [
        "a\n\nA quote.\n\nb", "An epigraph.\n\nc", "Another.\n\nd"]


def test_an_unknown_book_is_refused(tmp_path):
    with pytest.raises(TextError, match="no book"):
        books.book_units("not-a-book", tmp_path / "x.epub")
