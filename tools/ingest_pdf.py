#!/usr/bin/env python3
"""Extract bounded, page-addressable text from a PDF for lesson research."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

MAX_PAGES = 500
MAX_PAGE_CHARS = 100_000


def parse_page_selection(spec: str | None, page_count: int,
                         max_pages: int = 100) -> list[int]:
    if page_count < 1:
        raise ValueError("PDF has no pages")
    if max_pages < 1 or max_pages > MAX_PAGES:
        raise ValueError(f"max_pages must be between 1 and {MAX_PAGES}")
    if not spec:
        selected = list(range(1, min(page_count, max_pages) + 1))
    else:
        selected_set = set()
        for token in spec.split(","):
            token = token.strip()
            match = re.fullmatch(r"(\d+)(?:-(\d+))?", token)
            if not match:
                raise ValueError(f"invalid page range: {token!r}")
            start = int(match.group(1))
            end = int(match.group(2) or start)
            if start < 1 or end < start or end > page_count:
                raise ValueError(
                    f"page range {token!r} is outside 1-{page_count}")
            selected_set.update(range(start, end + 1))
        selected = sorted(selected_set)
    if len(selected) > max_pages:
        raise ValueError(f"selection has {len(selected)} pages; limit is {max_pages}")
    return selected


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_pdf(pdf_path: Path, page_spec: str | None = None,
                max_pages: int = 100) -> dict:
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError as exc:
        raise RuntimeError(
            "PDF extraction requires pypdf; install requirements.txt") from exc

    pdf_path = pdf_path.resolve()
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise ValueError("input must be an existing .pdf file")
    try:
        reader = PdfReader(str(pdf_path), strict=True)
    except PdfReadError as exc:
        raise ValueError(f"cannot read PDF: {exc}") from exc
    if reader.is_encrypted:
        raise ValueError("encrypted PDFs are not supported")
    pages = parse_page_selection(page_spec, len(reader.pages), max_pages)
    extracted = []
    for page_number in pages:
        try:
            text = reader.pages[page_number - 1].extract_text() or ""
        except PdfReadError as exc:
            raise ValueError(f"cannot extract page {page_number}: {exc}") from exc
        if len(text) > MAX_PAGE_CHARS:
            raise ValueError(
                f"page {page_number} exceeds the {MAX_PAGE_CHARS}-character limit")
        extracted.append({
            "page": page_number,
            "citation": f"{pdf_path.name}, p. {page_number}",
            "text": text,
            "text_available": bool(text.strip()),
        })
    return {
        "schema_version": 1,
        "source": {
            "filename": pdf_path.name,
            "sha256": _sha256(pdf_path),
            "page_count": len(reader.pages),
        },
        "selection": pages,
        "pages": extracted,
        "notice": (
            "Extracted text is source material, not verified narration. "
            "Check each claim against the cited page before publication. "
            "Scanned pages without a text layer require OCR."
        ),
    }


def write_extraction(extraction: dict, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "source_notes.json"
    text_path = output_dir / "source_notes.txt"
    json_path.write_text(
        json.dumps(extraction, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    with text_path.open("w", encoding="utf-8") as stream:
        for page in extraction["pages"]:
            stream.write(f"[{page['citation']}]\n")
            stream.write(page["text"].rstrip() + "\n\n")
    return json_path, text_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--pages", help="1-based page list/ranges, e.g. 3,5-7")
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--output", type=Path, default=Path("source_notes"))
    args = parser.parse_args(argv)
    try:
        data = extract_pdf(args.pdf, args.pages, args.max_pages)
        json_path, text_path = write_extraction(data, args.output)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[pdf] {exc}", file=sys.stderr)
        return 2
    empty_pages = [p["page"] for p in data["pages"] if not p["text_available"]]
    print(f"[pdf] extracted {len(data['pages'])} pages from "
          f"{data['source']['filename']}")
    print(f"[pdf] wrote {json_path} and {text_path}")
    if empty_pages:
        print(f"[pdf] pages with no text layer (OCR needed): {empty_pages}",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
