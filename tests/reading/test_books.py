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
