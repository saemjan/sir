#!/usr/bin/env python3
"""Extract bounded, source-addressable text from local PDF, EPUB, and text books."""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.ingest_pdf import MAX_PAGE_CHARS, parse_page_selection, write_extraction

MAX_BOOK_BYTES = 25_000_000
MAX_SPINE_ITEMS = 500
TEXT_LINES_PER_PAGE = 50


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class _BookHtml(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.title_parts: list[str] = []
        self._ignored = 0
        self._in_title = False

    def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "svg"}:
            self._ignored += 1
        elif tag == "title":
            self._in_title = True
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "section"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "svg"} and self._ignored:
            self._ignored -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "section"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._ignored:
            return
        text = " ".join(data.split())
        if text:
            if self._in_title:
                self.title_parts.append(text)
            else:
                self.parts.append(text)


def _clean_text(parser: _BookHtml) -> str:
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def _epub_path(base: str, href: str) -> str:
    path = unquote(urlsplit(href).path)
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(base), path))
    if path.startswith("/") or resolved in {"", ".", ".."} or resolved.startswith("../"):
        raise ValueError(f"EPUB contains an unsafe content path: {href!r}")
    return resolved


def _epub_pages(path: Path) -> tuple[list[dict], int]:
    try:
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            if sum(info.file_size for info in infos) > MAX_BOOK_BYTES:
                raise ValueError(f"EPUB expands beyond the {MAX_BOOK_BYTES}-byte limit")
            names = {info.filename for info in infos}
            container_name = "META-INF/container.xml"
            if container_name not in names:
                raise ValueError("EPUB is missing META-INF/container.xml")
            container = ET.fromstring(archive.read(container_name))
            rootfile = next(
                (node.get("full-path") for node in container.iter()
                 if node.tag.endswith("rootfile")),
                None,
            )
            if not rootfile or rootfile not in names or rootfile.startswith("/"):
                raise ValueError("EPUB has an invalid package document path")
            package = ET.fromstring(archive.read(rootfile))
            manifest = {
                item.get("id"): item.get("href")
                for item in package.iter()
                if item.tag.endswith("item")
                and item.get("id") and item.get("href")
                and (item.get("media-type", "").endswith("xhtml+xml")
                     or item.get("media-type", "").endswith("html"))
            }
            spine_ids = [
                node.get("idref") for node in package.iter()
                if node.tag.endswith("itemref") and node.get("idref")
            ]
            if not spine_ids or len(spine_ids) > MAX_SPINE_ITEMS:
                raise ValueError(
                    f"EPUB spine must contain 1 to {MAX_SPINE_ITEMS} chapters")
            pages = []
            for index, item_id in enumerate(spine_ids, start=1):
                href = manifest.get(item_id)
                if not href:
                    raise ValueError(
                        f"EPUB spine references an unsupported item: {item_id!r}")
                entry = _epub_path(rootfile, href)
                if entry not in names:
                    raise ValueError(f"EPUB spine references missing content: {href!r}")
                parser = _BookHtml()
                parser.feed(archive.read(entry).decode("utf-8-sig"))
                text = _clean_text(parser)
                if len(text) > MAX_PAGE_CHARS:
                    raise ValueError(
                        f"EPUB chapter {index} exceeds the "
                        f"{MAX_PAGE_CHARS}-character limit")
                title = " ".join(parser.title_parts).strip() or f"Chapter {index}"
                pages.append({
                    "page": index,
                    "citation": f"{path.name}, {title}",
                    "text": text,
                    "text_available": bool(text),
                })
            if not pages:
                raise ValueError("EPUB has no readable chapters")
            return pages, len(spine_ids)
    except (zipfile.BadZipFile, ET.ParseError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read EPUB: {exc}") from exc


def _text_pages(path: Path) -> list[dict]:
    if path.stat().st_size > MAX_BOOK_BYTES:
        raise ValueError(f"text book exceeds the {MAX_BOOK_BYTES}-byte limit")
    try:
        content = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("text books must use UTF-8 encoding") from exc
    raw_pages = content.split("\f")
    pages = []
    for form_page, raw in enumerate(raw_pages, start=1):
        lines = raw.splitlines()
        if not lines:
            lines = [""]
        for offset in range(0, len(lines), TEXT_LINES_PER_PAGE):
            chunk = lines[offset:offset + TEXT_LINES_PER_PAGE]
            text = "\n".join(chunk).strip()
            if len(text) > MAX_PAGE_CHARS:
                raise ValueError(
                    f"text section exceeds the {MAX_PAGE_CHARS}-character limit")
            if not text:
                continue
            start = offset + 1
            end = offset + len(chunk)
            locator = (f"p. {form_page}" if len(raw_pages) > 1 else
                       f"lines {start}-{end}")
            if len(raw_pages) > 1 and len(lines) > TEXT_LINES_PER_PAGE:
                locator += f", lines {start}-{end}"
            pages.append({
                "page": len(pages) + 1,
                "citation": f"{path.name}, {locator}",
                "text": text,
                "text_available": True,
            })
    if not pages:
        raise ValueError("text book contains no readable text")
    return pages


def extract_book(book_path: Path, selection: str | None = None,
                 max_pages: int = 100) -> dict:
    book_path = book_path.expanduser().resolve()
    if not book_path.is_file():
        raise ValueError("input must be an existing local book file")
    if book_path.stat().st_size > MAX_BOOK_BYTES:
        raise ValueError(f"book exceeds the {MAX_BOOK_BYTES}-byte limit")
    suffix = book_path.suffix.lower()
    if suffix == ".pdf":
        from tools.ingest_pdf import extract_pdf
        data = extract_pdf(book_path, selection, max_pages)
        data["source"]["format"] = "pdf"
        return data
    if suffix not in {".epub", ".txt", ".md"}:
        raise ValueError("supported book formats are PDF, EPUB, TXT, and Markdown")
    if suffix == ".epub":
        pages, source_page_count = _epub_pages(book_path)
        selected = parse_page_selection(selection, len(pages), max_pages)
        pages = [pages[index - 1] for index in selected]
        format_name = "epub"
    else:
        all_pages = _text_pages(book_path)
        selected = parse_page_selection(selection, len(all_pages), max_pages)
        pages = [all_pages[index - 1] for index in selected]
        source_page_count = len(all_pages)
        format_name = "markdown" if suffix == ".md" else "text"
    return {
        "schema_version": 1,
        "source": {
            "filename": book_path.name,
            "sha256": _sha256(book_path),
            "page_count": source_page_count,
            "format": format_name,
        },
        "selection": selected,
        "pages": pages,
        "notice": (
            "Extracted text is source material, not verified narration. "
            "Check each claim against its cited location before publication. "
            "Scanned PDFs without a text layer require OCR."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("book", type=Path)
    parser.add_argument("--pages", help="1-based page/chapter list, e.g. 3,5-7")
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--output", type=Path, default=Path("source_notes"))
    args = parser.parse_args(argv)
    try:
        extraction = extract_book(args.book, args.pages, args.max_pages)
        json_path, text_path = write_extraction(extraction, args.output)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[book] {exc}", file=sys.stderr)
        return 2
    print(f"[book] extracted {len(extraction['pages'])} sections from "
          f"{extraction['source']['filename']}")
    print(f"[book] wrote {json_path} and {text_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
