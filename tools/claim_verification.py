#!/usr/bin/env python3
"""Create a structural, pending-only claim-verification receipt."""
from __future__ import annotations

import hashlib
import json
from typing import Any


def _canonical_sha256(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_claim_verification(manifest: dict[str, Any],
                             source_evidence: dict[str, Any]
                             ) -> dict[str, Any]:
    """Validate claim/evidence record structure without asserting truth."""
    if not isinstance(manifest, dict) or not isinstance(source_evidence, dict):
        raise ValueError("lesson manifest and source evidence must be objects")
    if (isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1
            or isinstance(source_evidence.get("schema_version"), bool)
            or source_evidence.get("schema_version") != 1
            or source_evidence.get("kind") != "source-page-evidence"
            or source_evidence.get("authority") != "draft_only"):
        raise ValueError("claim verification requires schema-v1 draft inputs")
    request_sha256 = manifest.get("request_sha256")
    if (not isinstance(request_sha256, str) or len(request_sha256) != 64
            or any(char not in "0123456789abcdef"
                   for char in request_sha256)
            or source_evidence.get("request_sha256") != request_sha256):
        raise ValueError("lesson and source-evidence identities do not match")

    sources = source_evidence.get("sources")
    source_segments = source_evidence.get("segments")
    segments = manifest.get("segments")
    manifest_sources = manifest.get("sources")
    if (not isinstance(sources, list) or not isinstance(source_segments, list)
            or not isinstance(manifest_sources, list)
            or not isinstance(segments, list)
            or len(source_segments) != len(segments)
            or len(sources) != len(manifest_sources)):
        raise ValueError("claim verification inputs require matching arrays")

    manifest_sources_by_id = {}
    for source in manifest_sources:
        if not isinstance(source, dict) or not isinstance(
                source.get("id"), str):
            raise ValueError("lesson sources require string IDs")
        if source["id"] in manifest_sources_by_id:
            raise ValueError(f"duplicate lesson source ID: {source['id']}")
        manifest_sources_by_id[source["id"]] = source

    sources_by_id: dict[str, dict[str, Any]] = {}
    for source in sources:
        if not isinstance(source, dict) or not isinstance(
                source.get("id"), str):
            raise ValueError("source evidence entries require string IDs")
        source_id = source["id"]
        if source_id in sources_by_id:
            raise ValueError(f"duplicate source evidence ID: {source_id}")
        if (not isinstance(source.get("state"), str)
                or not isinstance(source.get("pages"), list)):
            raise ValueError(f"source evidence {source_id!r} is malformed")
        original = manifest_sources_by_id.get(source_id)
        if original is None or any(
                source.get(field) != original.get(field)
                for field in ("kind", "title", "locator", "rights_basis")):
            raise ValueError(
                f"source evidence {source_id!r} does not match the lesson")
        source_identity = source.get("source")
        if original.get("sha256") is None:
            if source_identity is not None:
                raise ValueError(
                    f"source evidence {source_id!r} has unexpected file identity")
        elif (
            not isinstance(source_identity, dict)
            or source_identity.get("path") != original.get("path")
            or source_identity.get("sha256") != original.get("sha256")
        ):
            raise ValueError(
                f"source evidence {source_id!r} file identity does not match")
        sources_by_id[source_id] = source
    if set(sources_by_id) != set(manifest_sources_by_id):
        raise ValueError("source evidence does not cover lesson sources")

    claims = []
    seen_segments = set()
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise ValueError("lesson segments must be objects")
        segment_id = segment.get("id")
        narration = segment.get("narration")
        cited_ids = segment.get("source_ids")
        evidence_segment = source_segments[index]
        if (not isinstance(segment_id, str) or segment_id in seen_segments
                or not isinstance(narration, str)
                or not isinstance(cited_ids, list) or not cited_ids
                or any(not isinstance(source_id, str)
                       for source_id in cited_ids)
                or not isinstance(evidence_segment, dict)
                or evidence_segment.get("id") != segment_id
                or evidence_segment.get("source_ids") != cited_ids):
            raise ValueError("source evidence does not match lesson segments")
        seen_segments.add(segment_id)

        evidence_refs = []
        reasons = {"claim_review_required", "human_attestation_missing"}
        for source_id in cited_ids:
            source = sources_by_id.get(source_id)
            if source is None:
                raise ValueError(
                    f"claim {segment_id!r} references unknown source {source_id!r}")
            pages = source["pages"]
            if source["state"] == "locator_only":
                reasons.add(
                    "derivation_witness_unreviewed"
                    if source.get("kind") == "original_derivation"
                    else "source_page_unresolved"
                )
            elif pages:
                reasons.add("page_to_claim_mapping_unreviewed")
            evidence_refs.append({
                "source_id": source_id,
                "locator": source.get("locator"),
                "source_state": source["state"],
                "page_numbers": [
                    page.get("page") for page in pages
                    if isinstance(page, dict)
                ],
            })

        claims.append({
            "id": segment_id,
            "claim_text": narration,
            "claim_text_status": "unparsed_narration",
            "evidence": evidence_refs,
            "verdict": "PENDING",
            "reasons": sorted(reasons),
            "attestation": None,
        })

    receipt: dict[str, Any] = {
        "schema_version": 1,
        "kind": "claim-verification",
        "authority": "draft_only",
        "engine_status": "integrated_pending_only",
        "request_sha256": request_sha256,
        "source_evidence_sha256": _canonical_sha256(source_evidence),
        "claim_count": len(claims),
        "pending_count": len(claims),
        "claims": claims,
        "limits": [
            "Narration is not parsed into independently verified propositions.",
            "Page-to-claim mapping and quote accuracy require human review.",
            "No verdict establishes scientific correctness, reuse rights, or approval.",
            "No claim can be promoted beyond PENDING by this adapter.",
        ],
    }
    receipt["receipt_sha256"] = _canonical_sha256(receipt)
    return receipt
