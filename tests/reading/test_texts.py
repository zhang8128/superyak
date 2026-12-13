"""reading.texts: a book's units, their passages, and each unit's exact bytes (design draft 8, "Build, test-first").

Every epub here is built by the test itself; no book is read. The standard library alone parses the epub, so the Mac
and the key's machine produce the same bytes from the same file."""
from __future__ import annotations

import hashlib
import zipfile

import pytest

from epub_fixtures import BOOK, CONTAINER, RULE, epub, opf, page
from reading import texts
from reading.texts import Rule, TextError


def test_paragraphs_follow_the_spine_not_the_manifest(tmp_path):
    path = epub(tmp_path, {"b.html": page("second"), "a.html": page("first")}, spine=["a.html", "b.html"])
    assert texts.epub_paragraphs(path) == ["first", "second"]


def test_paragraph_whitespace_is_collapsed_and_empty_paragraphs_are_dropped(tmp_path):
    path = epub(tmp_path, {"a.html": page("  one \n two\tthree  ", "", "   ", "four")}, spine=["a.html"])
    assert texts.epub_paragraphs(path) == ["one two three", "four"]


def test_entities_and_inline_markup_become_plain_text(tmp_path):
    path = epub(tmp_path, {"a.html": page("Vin&#8217;s <i>knife</i> &amp; the <b>mist</b>")}, spine=["a.html"])
    assert texts.epub_paragraphs(path) == ["Vin’s knife & the mist"]


def body(tmp_path, inner: str):
    html = f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>t</title></head><body>{inner}</body></html>'
    return texts.read_epub(epub(tmp_path, {"a.html": html}, spine=["a.html"]))


def test_headings_and_list_items_are_paragraphs_too(tmp_path):
    assert body(tmp_path, "<h1>Title</h1><p>Text</p><ul><li>item</li></ul>").paragraphs == ["Title", "Text", "item"]


def test_text_outside_paragraph_elements_is_dropped_and_counted(tmp_path):
    # The Final Empire's epub has stray "1"s between paragraphs; one inside the Prologue would become chapter 1.
    parsed = body(tmp_path, "<p>a</p>1<p>b</p><div>loose div text</div>")
    assert parsed.paragraphs == ["a", "b"] and parsed.dropped_words == 1 + 3 + 1   # "1", the div, the head's title


def test_blockquote_text_is_a_paragraph_without_a_p(tmp_path):
    # The Final Empire's epigraphs sit in blockquote > blockquote > i, outside every <p>: 4,508 words.
    quote = "<blockquote><blockquote><i>An epigraph, here.</i></blockquote></blockquote>"
    parsed = body(tmp_path, f"<p>a</p>{quote}<p>b</p>")
    assert parsed.paragraphs == ["a", "An epigraph, here.", "b"] and parsed.dropped_words == 1


def test_a_p1_tag_is_a_paragraph(tmp_path):
    # The Final Empire's epub has two <p1> tags, never closed, holding 16 and 22 words of story.
    parsed = body(tmp_path, '<p>one</p><p1 align="left">two words<p>three</p>')
    assert parsed.paragraphs == ["one", "two words", "three"]


def test_a_stray_quote_end_does_not_make_loose_text_a_paragraph(tmp_path):
    parsed = body(tmp_path, "<p>a</p></blockquote>loose<p>b</p>")
    assert parsed.paragraphs == ["a", "b"] and parsed.dropped_words == 2


def test_a_quote_end_closes_a_paragraph_left_open_inside_it(tmp_path):
    parsed = body(tmp_path, "<blockquote><p1>x</blockquote>loose<p>b</p>")
    assert parsed.paragraphs == ["x", "b"] and parsed.dropped_words == 2


def test_a_line_break_inside_a_paragraph_is_a_space(tmp_path):
    assert body(tmp_path, "<p>one<br/>two<br></br>three</p>").paragraphs == ["one two three"]



# Gutenberg's EPUB3 (ebookmaker) sets verse and some headings in divs, outside every <p>: in Equiano's Narrative
# (#15399, 12-12) 1,181 words of the book's own verse, the author's poem of 725 words among them, and headings such as
# "VOLUME II" and "THE END." A div whose classes name a heading level or verse is a paragraph; other divs are not.
STANZA = ('<div class="poem"><div class="stanza"> <span>"Oh Jove! O father!<br/> </span>\n <span>That we must '
          'perish,<br/> </span> </div>\n<div class="stanza"><span>A second stanza.<br/></span></div></div>')


def test_each_stanza_of_gutenbergs_verse_is_a_paragraph_with_its_lines_marked(tmp_path):
    parsed = body(tmp_path, f"<p>before</p>{STANZA}<p>after</p>")
    assert parsed.paragraphs == ["before", '"Oh Jove! O father! / That we must perish,', "A second stanza.", "after"]
    assert parsed.quotes == [False] * 4 and parsed.dropped_words == 1   # the head's title only


def test_blank_lines_in_verse_leave_no_empty_line(tmp_path):
    parsed = body(tmp_path, '<div class="stanza"><br/>one<br/><br/>  <br/>two<br/></div>')
    assert parsed.paragraphs == ["one / two"]


def test_text_directly_in_a_poem_is_verse_too(tmp_path):
    parsed = body(tmp_path, '<div class="poem">line one<br/>line two</div><div>loose</div>')
    assert parsed.paragraphs == ["line one / line two"] and parsed.dropped_words == 2


def test_gutenbergs_heading_divs_are_paragraphs(tmp_path):
    parsed = body(tmp_path, '<div class="h4" id="VOLUME_II">VOLUME II</div><div class="smcap h4">LIST of '
                            'SUBSCRIBERS.</div><p>x<br/>y</p><div class="h5">THE END.</div>')
    assert parsed.paragraphs == ["VOLUME II", "LIST of SUBSCRIBERS.", "x y", "THE END."]


@pytest.mark.parametrize("level", ["h1", "h2", "h3", "h4", "h5", "h6"])
def test_every_heading_level_as_a_div_is_a_paragraph(tmp_path, level):
    assert body(tmp_path, f'<p>a</p><div class="{level}">A HEADING</div>b').paragraphs == ["a", "A HEADING"]


def test_a_line_break_in_a_heading_div_is_a_space_as_in_a_paragraph(tmp_path):
    parsed = body(tmp_path, '<div class="h4">MISCELLANEOUS<br/>VERSES,<br/> </div>')
    assert parsed.paragraphs == ["MISCELLANEOUS VERSES,"]


def test_text_in_a_poem_after_a_stanza_is_still_verse(tmp_path):
    parsed = body(tmp_path, '<div class="poem"><div class="stanza">a<br/>b<br/></div>c<br/>d</div>after')
    assert parsed.paragraphs == ["a / b", "c / d"]


def test_a_stray_div_end_closes_nothing(tmp_path):
    parsed = body(tmp_path, '<p>a</p></div>loose<div class="h4">B</div></div>more')
    assert parsed.paragraphs == ["a", "B"] and parsed.dropped_words == 1 + 1 + 1   # the title, loose, more


# Review 3 (12-12): text after a nested element closes inside a verse or heading div was dropped, and the pinned count
# of dropped words would have absorbed it. Every outer div of that kind keeps its text a paragraph until it closes.
@pytest.mark.parametrize("outer", ["poem", "stanza", "h1", "h4", "h6"])
@pytest.mark.parametrize("inner", ["<p>B</p>", "<h3>B</h3>", "<blockquote>B</blockquote>", '<div class="h5">B</div>',
                                   '<div class="stanza">B</div>'])
def test_text_after_a_nested_element_in_a_verse_or_heading_div_is_kept(tmp_path, outer, inner):
    parsed = body(tmp_path, f'<p>first</p><div class="{outer}">A {inner} C</div>D')
    assert parsed.paragraphs == ["first", "A", "B", "C"] and parsed.dropped_words == 1 + 1   # the title, D


def test_after_a_nested_element_in_a_plain_div_text_is_still_dropped(tmp_path):
    parsed = body(tmp_path, '<p>first</p><div>A <p>B</p> C</div> D<p>end</p>')
    assert parsed.paragraphs == ["first", "B", "end"] and parsed.dropped_words == 1 + 1 + 2   # the title, A, C D


@pytest.mark.parametrize("cls", ["secthead", "agate", "blockquot", "h45", "xh4", "poems", "", None])
def test_other_divs_stay_containers(tmp_path, cls):
    attr = "" if cls is None else f' class="{cls}"'
    parsed = body(tmp_path, f"<p>first</p><div{attr}>loose words<p>kept</p>more loose</div>")
    assert parsed.paragraphs == ["first", "kept"] and parsed.dropped_words == 1 + 2 + 2   # the head's title, the div


def test_a_container_inside_verse_keeps_it_verse_and_closing_it_ends_nothing(tmp_path):
    parsed = body(tmp_path, '<div class="stanza"><div class="i2">one<br/></div>two<br/></div>after')
    assert parsed.paragraphs == ["one / two"] and parsed.dropped_words == 2   # "after" and the head's title


def test_a_new_paragraph_closes_an_unclosed_one(tmp_path):
    parsed = body(tmp_path, "<p>a<p>b</p>c")
    assert parsed.paragraphs == ["a", "b"] and parsed.dropped_words == 2


def test_epub_paragraphs_is_the_paragraphs_of_read_epub(tmp_path):
    path = epub(tmp_path, {"a.html": page("x", "y")}, spine=["a.html"])
    assert texts.epub_paragraphs(path) == texts.read_epub(path).paragraphs == ["x", "y"]


def test_units_follow_the_rule():
    units = texts.units(BOOK, RULE)
    assert [(u.index, u.title) for u in units] == [(1, "PROLOGUE"), (2, "1"), (3, "2"), (4, "EPILOGUE")]
    assert units[0].text == "First words of the prologue.\n\nSecond paragraph, with  odd   spacing\n and a line break."
    assert units[1].text == "Chapter one begins.\n\nChapter one ends."
    assert units[2].text == "Chapter two, alone."
    assert units[3].text == "The end."


def test_a_divider_ends_a_unit_and_its_title_page_is_dropped():
    units = texts.units(BOOK, RULE)
    assert "PART ONE" not in units[0].text and "epigraph" not in units[0].text and "epigraph" not in units[1].text


def test_the_end_marker_ends_the_last_unit_and_later_copies_of_headings_are_ignored():
    units = texts.units(BOOK, RULE)
    assert len(units) == 4 and "Reference" not in units[3].text and "APPENDIX" not in units[3].text


def test_a_heading_before_its_turn_is_ordinary_text():
    paragraphs = ["PROLOGUE", "Counting: 2", "2", "1", "One.", "2", "Two.", "EPILOGUE", "End."]
    units = texts.units(paragraphs, Rule(headings=("PROLOGUE", "1", "2", "EPILOGUE")))
    assert units[0].text == "Counting: 2\n\n2" and units[1].text == "One." and units[2].text == "Two."


def test_without_an_end_marker_the_last_unit_runs_to_the_end():
    units = texts.units(["PROLOGUE", "a", "1", "b", "c"], Rule(headings=("PROLOGUE", "1")))
    assert units[-1].text == "b\n\nc"


def test_the_reading_begins_at_the_start_marker_and_its_lead_opens_unit_one():
    # A contents page lists the headings first; the reading begins at the half-title, whose epigraph opens unit 1.
    paragraphs = ["PROLOGUE", "1", "HALF", "An epigraph.", "PROLOGUE", "Text.", "1", "One."]
    units = texts.units(paragraphs, Rule(headings=("PROLOGUE", "1"), start="HALF"))
    assert [(u.title, u.text) for u in units] == [("PROLOGUE", "An epigraph.\n\nText."), ("1", "One.")]


def test_without_a_start_marker_text_before_the_first_heading_is_not_read():
    units = texts.units(["Front.", "PROLOGUE", "Text."], Rule(headings=("PROLOGUE",)))
    assert units[0].text == "Text."


def test_a_missing_start_marker_is_refused():
    with pytest.raises(TextError, match="HALF"):
        texts.units(["PROLOGUE", "Text."], Rule(headings=("PROLOGUE",), start="HALF"))


def quoted(*marked: str) -> tuple[list[str], list[bool]]:
    """Paragraphs and their quote flags from strings, where a leading '>' marks a block quote."""
    return [m.lstrip(">") for m in marked], [m.startswith(">") for m in marked]


def test_an_epigraph_before_a_heading_opens_that_headings_unit():
    # The Final Empire prints each chapter's epigraph before its number: every one of its 40 headings has quotes
    # just before it and story just after (measured 2026-12-02; Tardis found it first, 1f1825e8).
    paragraphs, quotes = quoted("PROLOGUE", "a", ">Q1", ">Q2", "1", "b", ">Q3", "2", "c")
    units = texts.units(paragraphs, Rule(headings=("PROLOGUE", "1", "2"), epigraph_before=True), quotes)
    assert [u.text for u in units] == ["a", "Q1\n\nQ2\n\nb", "Q3\n\nc"]


def test_a_quote_inside_a_chapter_stays_in_it():
    paragraphs, quotes = quoted("PROLOGUE", "a", ">Q", "b", "1", "c")
    units = texts.units(paragraphs, Rule(headings=("PROLOGUE", "1"), epigraph_before=True), quotes)
    assert [u.text for u in units] == ["a\n\nQ\n\nb", "c"]


def test_an_epigraph_after_a_parts_title_page_is_kept_for_the_chapter():
    paragraphs, quotes = quoted("PROLOGUE", "a", "PART ONE", "THE SUBTITLE", ">Q", "1", "b")
    rule = Rule(headings=("PROLOGUE", "1"), divider=r"PART [A-Z]+", epigraph_before=True)
    assert [u.text for u in texts.units(paragraphs, rule, quotes)] == ["a", "Q\n\nb"]


def test_an_epigraph_between_the_start_marker_and_the_first_heading_opens_unit_one():
    paragraphs, quotes = quoted("CONTENTS", "PROLOGUE", "HALF", "lead", ">Q", "PROLOGUE", "a")
    rule = Rule(headings=("PROLOGUE",), start="HALF", epigraph_before=True)
    assert [u.text for u in texts.units(paragraphs, rule, quotes)] == ["lead\n\nQ\n\na"]


def test_without_epigraph_before_a_quote_before_a_heading_stays_where_it_is():
    paragraphs, quotes = quoted("PROLOGUE", "a", ">Q", "1", "b")
    assert [u.text for u in texts.units(paragraphs, Rule(headings=("PROLOGUE", "1")), quotes)] == ["a\n\nQ", "b"]


@pytest.mark.parametrize("quotes", [None, [False], [False] * 9])
def test_epigraph_before_needs_one_quote_flag_per_paragraph(quotes):
    with pytest.raises(TextError, match="quote flag"):
        texts.units(["PROLOGUE", "a"], Rule(headings=("PROLOGUE",), epigraph_before=True), quotes)


def test_read_epub_marks_which_paragraphs_are_quotes(tmp_path):
    parsed = body(tmp_path, "<p>a</p><blockquote><blockquote><i>q</i></blockquote></blockquote><p>b</p>")
    assert parsed.paragraphs == ["a", "q", "b"] and parsed.quotes == [False, True, False]


def test_a_quote_left_open_does_not_make_the_story_after_it_a_quote(tmp_path):
    # The Final Empire's epub opens two blockquotes for "In the end, I worry" (Chapter 21) and closes one; the other
    # closes 2,539 paragraphs later. A paragraph in a <p> is the story's, so the ones between are not quotes.
    parsed = body(tmp_path, "<p>a</p><blockquote><blockquote><i>q</i></blockquote><p>b</p><p>c</p>")
    assert parsed.paragraphs == ["a", "q", "b", "c"] and parsed.quotes == [False, True, False, False]


def test_a_missing_heading_is_refused():
    with pytest.raises(TextError, match="'3'"):
        texts.units(BOOK, Rule(headings=("PROLOGUE", "1", "2", "3", "EPILOGUE"), end="APPENDIX"))


def test_a_missing_end_marker_is_refused():
    with pytest.raises(TextError, match="ARS ARCANUM"):
        texts.units(BOOK, Rule(headings=("PROLOGUE", "1", "2", "EPILOGUE"), end="ARS ARCANUM"))


def test_an_empty_unit_is_refused():
    with pytest.raises(TextError, match="no text"):
        texts.units(["PROLOGUE", "1", "text"], Rule(headings=("PROLOGUE", "1")))


@pytest.mark.parametrize("rule", [Rule(headings=()), Rule(headings=("A", "A")), Rule(headings=("A", ""))])
def test_a_malformed_rule_is_refused(rule):
    with pytest.raises(TextError):
        texts.units(["A", "x"], rule)


@pytest.mark.parametrize("field, value", [("start", ""), ("end", ""), ("divider", ""), ("start", 5)])
def test_an_empty_or_non_string_marker_is_refused_as_such(field, value):
    with pytest.raises(TextError, match=f"rule's {field} must be"):
        texts.units(["A", "x"], Rule(headings=("A",), **{field: value}))


def test_each_unit_carries_the_sha256_of_its_utf8_text():
    for u in texts.units(BOOK, RULE):
        assert u.sha256 == hashlib.sha256(u.text.encode("utf-8")).hexdigest()


def test_unit_bytes_do_not_depend_on_the_order_of_the_zip(tmp_path):
    docs = {"a.html": page(*BOOK[:9]), "b.html": page(*BOOK[9:])}
    one = epub(tmp_path, docs, spine=["a.html", "b.html"], name="one.epub")
    two = epub(tmp_path, dict(reversed(list(docs.items()))), spine=["a.html", "b.html"], name="two.epub")
    assert [u.sha256 for u in texts.units(texts.epub_paragraphs(one), RULE)] == \
           [u.sha256 for u in texts.units(texts.epub_paragraphs(two), RULE)]


def test_passages_pack_whole_paragraphs_up_to_the_target():
    text = "\n\n".join(["one two three", "four five", "six seven eight nine", "ten"])
    assert texts.passages(text, target=5) == ["one two three\n\nfour five", "six seven eight nine\n\nten"]


def test_a_paragraph_longer_than_the_target_is_a_passage_by_itself():
    text = "\n\n".join(["a b", "c d e f g h i", "j"])
    assert texts.passages(text, target=3) == ["a b", "c d e f g h i", "j"]


def test_passages_joined_give_back_the_unit_text_exactly():
    for u in texts.units(BOOK, RULE):
        assert "\n\n".join(texts.passages(u.text, target=3)) == u.text


@pytest.mark.parametrize("target", [0, -1, 1.5, True, "300"])
def test_a_bad_passage_target_is_refused(target):
    with pytest.raises(TextError):
        texts.passages("a b", target=target)


def test_not_a_zip_is_refused(tmp_path):
    path = tmp_path / "x.epub"
    path.write_bytes(b"not a zip")
    with pytest.raises(TextError):
        texts.epub_paragraphs(path)


def test_a_missing_container_is_refused(tmp_path):
    path = epub(tmp_path, {"a.html": page("x")}, spine=["a.html"], container=None)
    with pytest.raises(TextError, match="container"):
        texts.epub_paragraphs(path)


def test_a_spine_entry_outside_the_manifest_is_refused(tmp_path):
    path = tmp_path / "bad.epub"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/container.xml", CONTAINER)
        z.writestr("OEBPS/content.opf", opf(["missing"], {"d0": "a.html"}))
        z.writestr("OEBPS/a.html", page("x"))
    with pytest.raises(TextError, match="missing"):
        texts.epub_paragraphs(path)


def test_a_document_that_is_not_utf8_is_refused(tmp_path):
    path = tmp_path / "latin.epub"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/container.xml", CONTAINER)
        z.writestr("OEBPS/content.opf", opf(["d0"], {"d0": "a.html"}))
        z.writestr("OEBPS/a.html", "<html><body><p>caf\xe9</p></body></html>".encode("latin-1"))
    with pytest.raises(TextError, match="UTF-8"):
        texts.epub_paragraphs(path)


@pytest.mark.parametrize("href", ["../../etc/passwd", "../..", "/etc/passwd"])
def test_a_spine_path_outside_the_book_is_refused_as_such(tmp_path, href):
    path = tmp_path / "out.epub"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/container.xml", CONTAINER)
        z.writestr("OEBPS/content.opf", opf(["d0"], {"d0": href}))
    with pytest.raises(TextError, match="outside the book"):
        texts.epub_paragraphs(path)


def test_xml_that_declares_entities_is_refused(tmp_path):
    laughs = ('<?xml version="1.0"?><!DOCTYPE c [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
              '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
              '<rootfile full-path="OEBPS/content.opf">&b;</rootfile></rootfiles></container>')
    path = epub(tmp_path, {"a.html": page("x")}, spine=["a.html"], container=laughs)
    with pytest.raises(TextError, match="entit"):
        texts.epub_paragraphs(path)


def test_a_member_over_the_size_cap_is_refused_before_it_is_read(tmp_path, monkeypatch):
    path = epub(tmp_path, {"a.html": page("x" * 5000)}, spine=["a.html"])
    monkeypatch.setattr(texts, "MAX_MEMBER_BYTES", 1000)
    with pytest.raises(TextError, match="larger than"):
        texts.epub_paragraphs(path)
    monkeypatch.setattr(texts, "MAX_MEMBER_BYTES", 10_000)  # control: under the cap, the same book reads
    assert texts.epub_paragraphs(path) == ["x" * 5000]


def test_xml_in_utf16_is_refused_so_an_entity_declaration_cannot_hide(tmp_path):
    laughs = ('<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE c [<!ENTITY a "aaaaaaaaaa">]>'
              '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
              '<rootfile full-path="OEBPS/content.opf">&a;</rootfile></rootfiles></container>')
    for encoded in (laughs.encode("utf-16"), laughs.encode("utf-16-le")):   # with and without a byte-order mark
        path = tmp_path / "u16.epub"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("META-INF/container.xml", encoded)
        with pytest.raises(TextError, match="UTF-8"):
            texts.epub_paragraphs(path)


def test_a_corrupt_member_is_refused(tmp_path):
    path = epub(tmp_path, {"a.html": page("a sentence long enough to find")}, spine=["a.html"])
    data = path.read_bytes()
    path.write_bytes(data.replace(b"long enough", b"LONG ENOUGH", 1))   # stored, so the CRC no longer matches
    with pytest.raises(TextError, match="a.html"):
        texts.epub_paragraphs(path)


def test_the_whole_book_has_a_size_cap_too(tmp_path, monkeypatch):
    # Many spine entries naming one large member would otherwise unpack it again and again.
    path = epub(tmp_path, {"a.html": page("x" * 600)}, spine=["a.html"] * 4)
    monkeypatch.setattr(texts, "MAX_BOOK_BYTES", 2000)
    with pytest.raises(TextError, match="book"):
        texts.epub_paragraphs(path)
    monkeypatch.setattr(texts, "MAX_BOOK_BYTES", 4000)   # control: four reads of about 700 bytes fit
    assert texts.epub_paragraphs(path) == ["x" * 600] * 4


def test_a_container_without_a_package_and_a_package_without_a_spine_are_refused(tmp_path):
    bare = ('<?xml version="1.0"?><container version="1.0" '
            'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles/></container>')
    with pytest.raises(TextError, match="names no package"):
        texts.epub_paragraphs(epub(tmp_path, {"a.html": page("x")}, spine=["a.html"], name="1.epub", container=bare))
    path = tmp_path / "2.epub"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/container.xml", CONTAINER)
        z.writestr("OEBPS/content.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest/></package>')
    with pytest.raises(TextError, match="no spine"):
        texts.epub_paragraphs(path)


def test_a_rule_that_is_not_a_rule_is_refused():
    with pytest.raises(TextError):
        texts.units(["A", "x"], ("A",))  # type: ignore[arg-type]


# kept and notes (choosing-3 spec, draft 4, for The History of Mary Prince): a cut at a book's own paragraph keeps it
# as its unit's first; notes gathered at the end follow the units that cite them, as footnotes follow their page.

def test_a_kept_heading_opens_its_unit_and_stays_in_its_text():
    paragraphs = ["TITLE", "Born.", "Sold to a captain, who was hard.", "Hard years.", "Taken to Antigua by him.",
                  "There."]
    rule = Rule(headings=("TITLE", "Sold to a captain", "Taken to Antigua"),
                kept=("Sold to a captain", "Taken to Antigua"))
    assert [(u.title, u.text) for u in texts.units(paragraphs, rule)] == [
        ("TITLE", "Born."), ("Sold to a captain", "Sold to a captain, who was hard.\n\nHard years."),
        ("Taken to Antigua", "Taken to Antigua by him.\n\nThere.")]


def test_a_kept_heading_matches_by_opening_words_in_turn_and_an_ordinary_one_still_exactly():
    paragraphs = ["TITLE page", "TITLE", "Taken to Antigua, she said later.", "Sold to x.", "Taken to Antigua.",
                  "There."]
    rule = Rule(headings=("TITLE", "Sold to", "Taken to Antigua"), kept=("Sold to", "Taken to Antigua"))
    assert [(u.title, u.text) for u in texts.units(paragraphs, rule)] == [
        ("TITLE", "Taken to Antigua, she said later."), ("Sold to", "Sold to x."),
        ("Taken to Antigua", "Taken to Antigua.\n\nThere.")]


def test_a_kept_entry_that_is_not_a_heading_is_refused():
    with pytest.raises(TextError, match="kept"):
        texts.units(["A", "a."], Rule(headings=("A",), kept=("B",)))


def test_notes_follow_the_units_that_cite_them_in_number_order_with_their_continuations():
    paragraphs = ["ONE", "A[2] and b[1].", "TWO", "C[3].", "NOTES:", "[1] First.", "[2] Second.", "More of two.",
                  "[3] Third.", "END", "[4] after the end."]
    units = texts.units(paragraphs, Rule(headings=("ONE", "TWO"), notes="NOTES:", end="END"))
    assert [u.text for u in units] == ["A[2] and b[1].\n\n[1] First.\n\n[2] Second.\n\nMore of two.",
                                       "C[3].\n\n[3] Third."]


def test_a_notes_block_between_headings_runs_to_the_next_heading():
    units = texts.units(["ONE", "a[1].", "NOTES:", "[1] n.", "TWO", "b."],
                        Rule(headings=("ONE", "TWO"), notes="NOTES:"))
    assert [u.text for u in units] == ["a[1].\n\n[1] n.", "b."]


def test_citations_are_read_from_a_units_own_text_not_from_its_notes():
    units = texts.units(["ONE", "a[1].", "TWO", "b[2].", "NOTES:", "[1] See [2].", "[2] m."],
                        Rule(headings=("ONE", "TWO"), notes="NOTES:"))
    assert [u.text for u in units] == ["a[1].\n\n[1] See [2].", "b[2].\n\n[2] m."]


@pytest.mark.parametrize("paragraphs, words", [
    (["ONE", "a[1] b[2].", "NOTES:", "[1] n."], "\\[2\\]"),
    (["ONE", "a[1].", "NOTES:", "[1] n.", "[2] m."], "cited from no unit"),
    (["ONE", "a[1].", "TWO", "b[1].", "NOTES:", "[1] n."], "two units"),
    (["ONE", "a[1].", "NOTES:", "stray.", "[1] n."], "before any note"),
    (["ONE", "a[1].", "NOTES:", "[1] n.", "[1] again."], "twice"),
    (["ONE", "a."], "NOTES:"),
])
def test_a_note_lost_doubled_or_unplaced_is_refused(paragraphs, words):
    two = ("ONE", "TWO") if "TWO" in paragraphs else ("ONE",)
    with pytest.raises(TextError, match=words):
        texts.units(paragraphs, Rule(headings=two, notes="NOTES:"))


def test_a_kept_unit_with_notes_ends_with_its_kept_paragraph_its_own_and_its_notes_in_that_order():
    # The Supplement's second part: opened by a kept paragraph, followed by the notes it cites.
    paragraphs = ["TITLE", "x.", "Here perhaps we leave it[1].", "More[2].", "NOTES:", "[1] n1.", "[2] n2.",
                  "n2 goes on."]
    rule = Rule(headings=("TITLE", "Here perhaps"), kept=("Here perhaps",), notes="NOTES:")
    assert [(u.title, u.text) for u in texts.units(paragraphs, rule)] == [
        ("TITLE", "x."),
        ("Here perhaps", "Here perhaps we leave it[1].\n\nMore[2].\n\n[1] n1.\n\n[2] n2.\n\nn2 goes on.")]


def test_without_notes_a_mark_is_ordinary_text():
    assert texts.units(["ONE", "a[1]."], Rule(headings=("ONE",)))[0].text == "a[1]."


@pytest.mark.parametrize("rule, words", [(Rule(headings=("A",), notes=""), "notes must be a non-empty string"),
                                         (Rule(headings=("A",), notes="A"), "must not be one of its headings")])
def test_a_malformed_notes_marker_is_refused_for_what_it_is(rule, words):
    # Each its own refusal: otherwise a later "marker was not found" would pass for both (build mutants, 12-13).
    with pytest.raises(TextError, match=words):
        texts.units(["A", "a."], rule)
