"""Small epubs built by the reading tests themselves, and a book of paragraphs with its rule. No real book."""
from __future__ import annotations

import zipfile

from reading.texts import Rule

CONTAINER = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""


def opf(spine: list[str], manifest: dict[str, str]) -> str:
    items = "".join(f'<item id="{i}" href="{h}" media-type="application/xhtml+xml"/>' for i, h in manifest.items())
    refs = "".join(f'<itemref idref="{i}"/>' for i in spine)
    return (f'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="2.0">'
            f"<manifest>{items}</manifest><spine>{refs}</spine></package>")


def page(*paragraphs: str) -> str:
    body = "".join(f"<p>{p}</p>" for p in paragraphs)
    return ('<?xml version="1.0" encoding="utf-8"?>'
            f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>')


def epub(tmp_path, documents: dict[str, str], spine: list[str], name="book.epub",
         container: str | None = CONTAINER):
    path = tmp_path / name
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        if container is not None:
            z.writestr("META-INF/container.xml", container)
        manifest = {f"d{k}": href for k, href in enumerate(documents)}
        ids = {href: i for i, href in manifest.items()}
        z.writestr("OEBPS/content.opf", opf([ids[h] for h in spine], manifest))
        for href, html in documents.items():
            z.writestr(f"OEBPS/{href}", html)
    return path


BOOK = [
    "THE TITLE", "Front matter that is not a unit.",
    "PROLOGUE", "First words of the prologue.", "Second paragraph, with  odd   spacing\n and a line break.",
    "PART ONE", "THE PART'S SUBTITLE", "An epigraph on the part's title page.",
    "1", "Chapter one begins.", "Chapter one ends.",
    "2", "Chapter two, alone.",
    "EPILOGUE", "The end.",
    "APPENDIX", "Reference matter, not a unit.", "1", "2", "EPILOGUE",
]
RULE = Rule(headings=("PROLOGUE", "1", "2", "EPILOGUE"), divider=r"PART [A-Z]+", end="APPENDIX")
