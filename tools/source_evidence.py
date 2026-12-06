#!/usr/bin/env python3
"""Build a versioned, inspectable source-page evidence receipt."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from tools.ingest_book import extract_book


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def build_source_evidence(manifest: dict[str, Any]) -> dict[str, Any]:
    """Resolve attached source files to bounded source-page records.

    This adapter establishes source identity and extracted text addresses.
    It intentionally does not infer claim meaning, scientific correctness,
    reuse rights, or approval from an excerpt.
    """
    if not isinstance(manifest, dict):
        raise ValueError("lesson manifest must be an object")
    if (isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1):
        raise ValueError("lesson manifest must use schema_version 1")
    request_sha256 = manifest.get("request_sha256")
    if not isinstance(request_sha256, str):
        raise ValueError("lesson manifest requires request_sha256")

    sources = manifest.get("sources")
    segments = manifest.get("segments")
    if not isinstance(sources, list) or not isinstance(segments, list):
        raise ValueError("lesson manifest requires source and segment arrays")

    records = []
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError("source records must be objects")
        source_id = source.get("id")
        if not isinstance(source_id, str):
            raise ValueError("source id must be a string")

        record: dict[str, Any] = {
            "id": source_id,
            "kind": source.get("kind"),
            "title": source.get("title"),
            "locator": source.get("locator"),
            "rights_basis": source.get("rights_basis"),
            "state": "locator_only",
            "claim_check": "not_performed",
            "reuse_rights_check": "not_performed",
            "approval": "not_granted",
            "pages": [],
        }
        source_path = source.get("path")
        if source_path is not None:
            path = Path(source_path)
            if not path.is_absolute():
                path = Path(__file__).resolve().parents[1] / path
            if not path.is_file():
                raise ValueError(f"evidence source is missing: {source_path}")
            selection = source.get("page_selection")
            extraction = extract_book(path, selection=selection)
            record["state"] = "source_identity_and_pages_resolved"
            record["source"] = {
                "path": source_path,
                "sha256": extraction["source"]["sha256"],
                "format": extraction["source"]["format"],
                "page_count": extraction["source"]["page_count"],
                "selection": extraction["selection"],
            }
            for page in extraction["pages"]:
                text = page.get("text", "")
                record["pages"].append({
                    "locator": page["citation"],
                    "page": page["page"],
                    "text_available": bool(page["text_available"]),
                    "text_sha256": _sha256_bytes(text.encode("utf-8")),
                    "text_excerpt": text[:500],
                })
        else:
            record["source"] = None
        records.append(record)

    segment_records = []
    for segment in segments:
        if not isinstance(segment, dict):
            raise ValueError("segment records must be objects")
        cited = segment.get("source_ids")
        segment_records.append({
            "id": segment.get("id"),
            "source_ids": cited if isinstance(cited, list) else [],
            "claim_check": "not_performed",
            "quote_check": "not_performed",
            "authority": "draft_only",
        })

    unresolved_pages = sum(
        1 for record in records
        if record["state"] == "locator_only"
    )
    return {
        "schema_version": 1,
        "kind": "source-page-evidence",
        "authority": "draft_only",
        "request_sha256": request_sha256,
        "source_count": len(records),
        "attached_source_count": sum(
            1 for record in records if record["source"] is not None),
        "unresolved_locator_count": unresolved_pages,
        "sources": records,
        "segments": segment_records,
        "limits": [
            "Extracted text is source material, not verified narration.",
            "No claim meaning or scientific correctness is established.",
            "No reuse-rights determination or human approval is granted.",
        ],
    }
