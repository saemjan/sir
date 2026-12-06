"""Build a deterministic, planning-only timeline for a validated lesson."""
from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

import schema_validator


def _is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and re.fullmatch(r"[0-9a-f]{64}", value) is not None
    )


def _validate_projectile_witness(
        witness: dict[str, Any] | None, manifest: dict[str, Any]) -> bool:
    if witness is None:
        return False
    if not isinstance(witness, dict):
        raise ValueError("projectile witness must be an object")

    projectile_ids = [
        visual.get("id")
        for visual in manifest.get("visuals", [])
        if isinstance(visual, dict)
        and visual.get("type") == "projectile_motion"
    ]
    witness_records = witness.get("witnesses")
    receipt_hash = witness.get("receipt_sha256")
    payload = dict(witness)
    payload.pop("receipt_sha256", None)
    encoded = json.dumps(
        payload, ensure_ascii=False, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    def valid_record(record: Any) -> bool:
        if not isinstance(record, dict):
            return False
        launch_components = record.get("launch_components")
        return (
            record.get("identity_passed") is True
            and isinstance(launch_components, dict)
            and launch_components.get("check")
            == "passed_symbolically_using_trigonometric_identity"
        )

    if (
        not projectile_ids
        or isinstance(witness.get("schema_version"), bool)
        or witness.get("schema_version") != 1
        or witness.get("kind") != "qcos-exact-projectile-model-witness"
        or witness.get("authority") != "mathematical_identity_only"
        or witness.get("status") != "verified_exact"
        or witness.get("request_sha256") != manifest.get("request_sha256")
        or not isinstance(witness_records, list)
        or [record.get("visual_id") for record in witness_records
            if isinstance(record, dict)] != projectile_ids
        or not all(valid_record(record) for record in witness_records)
        or not _is_sha256(receipt_hash)
        or hashlib.sha256(encoded).hexdigest() != receipt_hash
    ):
        raise ValueError("projectile witness does not match the lesson request")
    return True


def duration_milliseconds(seconds: int | float) -> int:
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        raise ValueError("lesson duration must be a finite number")
    try:
        value = Decimal(str(seconds))
    except InvalidOperation as exc:
        raise ValueError("lesson duration must be a finite number") from exc
    if not value.is_finite() or value <= 0:
        raise ValueError("lesson duration must be positive and finite")
    try:
        milliseconds = (value * 1000).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError("lesson duration cannot be represented in milliseconds") from exc
    return int(milliseconds)


def allocate_timeline(segments: list[dict[str, Any]],
                      duration_ms: int) -> list[dict[str, Any]]:
    if (not isinstance(duration_ms, int) or isinstance(duration_ms, bool)
            or duration_ms <= 0):
        raise ValueError("duration_ms must be a positive integer")
    if not isinstance(segments, list) or not 1 <= len(segments) <= 16:
        raise ValueError("segments must contain 1 to 16 items")

    weights = []
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise ValueError(f"segments[{index}] must be an object")
        segment_id = segment.get("id")
        narration = segment.get("narration")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"segments[{index}].id must be non-empty")
        if not isinstance(narration, str):
            raise ValueError(f"segments[{index}].narration must be a string")
        source_ids = segment.get("source_ids", [])
        if (not isinstance(source_ids, list)
                or any(not isinstance(item, str) for item in source_ids)):
            raise ValueError(
                f"segments[{index}].source_ids must be a string list")
        weights.append(max(1, schema_validator.spoken_words(narration)))

    total_weight = sum(weights)
    elapsed_weight = 0
    timeline = []
    for segment, weight in zip(segments, weights):
        start_ms = duration_ms * elapsed_weight // total_weight
        elapsed_weight += weight
        end_ms = duration_ms * elapsed_weight // total_weight
        if end_ms <= start_ms:
            raise ValueError(
                f"segment {segment['id']!r} receives no timeline duration")
        timeline.append({
            "segment_id": segment["id"],
            "start_ms": start_ms,
            "end_ms": end_ms,
            "duration_ms": end_ms - start_ms,
            "word_weight": weight,
            "visual_focus": segment.get("focus"),
            "beat_type": segment.get("beat_type"),
            "source_ids": list(segment.get("source_ids", [])),
        })

    if timeline[0]["start_ms"] != 0 or timeline[-1]["end_ms"] != duration_ms:
        raise ValueError("timeline does not cover the requested duration")
    return timeline


def build_work_time_matrix(manifest: dict[str, Any], *,
                           render_requested: bool,
                           rtm_resolution: dict[str, Any] | None = None,
                           source_evidence: dict[str, Any] | None = None,
                           claim_verification: dict[str, Any] | None = None,
                           projectile_witness: dict[str, Any] | None = None,
                           ) -> dict[str, Any]:
    if (not isinstance(manifest, dict)
            or isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1):
        raise ValueError("lesson manifest must use schema_version 1")
    if not isinstance(render_requested, bool):
        raise ValueError("render_requested must be boolean")
    rtm_record = None
    if rtm_resolution is not None:
        if not isinstance(rtm_resolution, dict):
            raise ValueError("RTM resolution must be an object")
        index_record = rtm_resolution.get("rtm_index")
        request_record = rtm_resolution.get("lesson_request")
        index_hash = index_record.get("sha256") if isinstance(
            index_record, dict) else None
        route_request_hash = request_record.get("sha256") if isinstance(
            request_record, dict) else None
        if (
            isinstance(rtm_resolution.get("schema_version"), bool)
            or rtm_resolution.get("schema_version") != 1
            or rtm_resolution.get("match_mode")
            != "exact_normalized_alias"
            or rtm_resolution.get("state") != "draft"
            or not isinstance(rtm_resolution.get("rtm_entry"), str)
            or not rtm_resolution["rtm_entry"].strip()
            or re.fullmatch(
                r"[a-z0-9][a-z0-9_-]{0,63}",
                rtm_resolution["rtm_entry"],
            ) is None
            or not isinstance(rtm_resolution.get("title"), str)
            or not rtm_resolution["title"].strip()
            or not isinstance(rtm_resolution.get("query"), str)
            or not rtm_resolution["query"].strip()
            or not isinstance(rtm_resolution.get("source_status"), str)
            or not rtm_resolution["source_status"].strip()
            or not _is_sha256(route_request_hash)
            or route_request_hash != manifest.get("request_sha256")
            or not isinstance(index_record, dict)
            or not isinstance(index_record.get("path"), str)
            or not index_record["path"].strip()
            or not _is_sha256(index_hash)
            or not isinstance(request_record, dict)
            or not isinstance(request_record.get("path"), str)
            or not request_record["path"].strip()
        ):
            raise ValueError("RTM resolution does not match the lesson request")
        rtm_record = {
            "match_mode": "exact_normalized_alias",
            "rtm_entry": rtm_resolution["rtm_entry"],
            "title": rtm_resolution["title"],
            "source_status": rtm_resolution["source_status"],
            "index_path": index_record["path"],
            "index_sha256": index_hash,
            "request_path": request_record["path"],
            "request_sha256": route_request_hash,
        }
    duration_ms = duration_milliseconds(manifest.get("target_duration_sec"))
    timeline = allocate_timeline(manifest.get("segments"), duration_ms)
    has_projectile_witness = _validate_projectile_witness(
        projectile_witness, manifest)

    stages = [
        {
            "id": "topic-resolution",
            "engine": "RTM",
            "state": "resolved" if rtm_record else "not_recorded",
            "depends_on": [],
            "scope": (
                "Exact local alias route; no semantic book search"
                if rtm_record else
                "RTM topic-route receipt is not present"
            ),
        },
        {
            "id": "qcos-request-gates",
            "engine": "QCOS",
            "state": "passed" if manifest.get("content_gate") == "passed"
            else "not_passed",
            "depends_on": [],
            "scope": "Current request, citation, and route validation only",
        },
        {
            "id": "source-evidence",
            "engine": "FTM",
            "state": (
                "integrated_draft_only"
                if source_evidence is not None
                else "not_integrated"
            ),
            "depends_on": ["topic-resolution"],
            "scope": (
                "Source-page identity and evidence receipt; claim quotes are unverified"
                if source_evidence is not None
                else "Source-page identity and quote verification"
            ),
        },
        {
            "id": "claim-verification",
            "engine": "VTM",
            "state": (
                "integrated_pending_only"
                if claim_verification is not None
                else "not_integrated"
            ),
            "depends_on": ["source-evidence"],
            "scope": (
                "Structural claim/evidence links only; every claim remains PENDING"
                if claim_verification is not None
                else "Claim evidence and attestation status"
            ),
        },
        {
            "id": "math-witness",
            "engine": "MTM",
            "state": (
                "integrated_limited_projectile_model"
                if has_projectile_witness
                else "not_integrated"
            ),
            "depends_on": ["qcos-request-gates"],
            "scope": (
                "Exact projectile model identities and boundary check only; "
                "units are assumed and claims remain unverified"
                if has_projectile_witness
                else "Lesson-specific bounded mathematical witness"
            ),
        },
        {
            "id": "program-trace",
            "engine": "PTM",
            "state": "not_requested",
            "depends_on": ["math-witness"],
            "scope": "Optional bounded program/toolchain trace",
        },
        {
            "id": "lesson-plan",
            "engine": "Lisp",
            "state": "not_integrated",
            "depends_on": ["claim-verification", "math-witness"],
            "scope": "Symbolic lesson planning from verified material",
        },
        {
            "id": "work-time-layout",
            "engine": "WTM",
            "state": "draft_layout",
            "depends_on": ["lesson-plan"],
            "scope": "Word-weighted presentation timeline, not physical time",
        },
        {
            "id": "qcos-scene-gate",
            "engine": "QCOS-C17",
            "state": "not_integrated",
            "depends_on": ["qcos-request-gates", "work-time-layout"],
            "scope": "C17 scene validation for this lesson route",
        },
        {
            "id": "render",
            "engine": "Manim",
            "state": "requested" if render_requested else "not_requested",
            "depends_on": ["qcos-scene-gate"],
            "scope": "Existing renderer request; not a render receipt",
        },
        {
            "id": "human-review",
            "engine": "human",
            "state": "pending" if manifest.get("review_status") != "reviewed"
            else "declared_in_request",
            "depends_on": ["render"],
            "scope": "Review of claims, layout, and any rendered artifact",
        },
    ]
    return {
        "schema_version": 1,
        "kind": "qcos-work-time-matrix",
        "authority": "planning_only",
        "status": "draft",
        "request_sha256": manifest.get("request_sha256"),
        "lesson_id": manifest.get("video_id"),
        "rtm_resolution": rtm_record,
        "timeline_basis": "narration_word_weighted",
        "duration_rounding": "nearest_millisecond_half_up",
        "target_duration_ms": duration_ms,
        "stages": stages,
        "timeline": timeline,
        "production_ready": False,
        "render_requested": render_requested,
    }


def timeline_beats(segments: list[dict[str, Any]],
                   duration_ms: int) -> list[dict[str, Any]]:
    timeline = allocate_timeline(segments, duration_ms)
    return [
        {
            "time": round(item["start_ms"] / 1000, 3),
            "focus": item["visual_focus"],
            "type": item["beat_type"],
        }
        for item in timeline
    ]
