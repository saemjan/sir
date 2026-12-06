#!/usr/bin/env python3
"""Compile a versioned, draft-only lesson-to-renderer handoff."""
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


def build_lesson_scene_handoff(
        manifest: dict[str, Any],
        work_time_matrix: dict[str, Any]) -> dict[str, Any]:
    """Bind authored beats to visual inputs without claiming a render."""
    if not isinstance(manifest, dict) or not isinstance(work_time_matrix, dict):
        raise ValueError("lesson scene handoff inputs must be objects")
    if (isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1
            or isinstance(work_time_matrix.get("schema_version"), bool)
            or work_time_matrix.get("schema_version") != 1
            or work_time_matrix.get("kind") != "qcos-work-time-matrix"
            or work_time_matrix.get("authority") != "planning_only"):
        raise ValueError("lesson scene handoff requires schema-v1 inputs")

    request_sha256 = manifest.get("request_sha256")
    if (not isinstance(request_sha256, str) or len(request_sha256) != 64
            or any(char not in "0123456789abcdef"
                   for char in request_sha256)
            or work_time_matrix.get("request_sha256") != request_sha256):
        raise ValueError("lesson scene handoff request identities do not match")

    segments = manifest.get("segments")
    visuals = manifest.get("visuals")
    sources = manifest.get("sources")
    timeline = work_time_matrix.get("timeline")
    duration_ms = work_time_matrix.get("target_duration_ms")
    if (not isinstance(segments, list) or not 1 <= len(segments) <= 16
            or not isinstance(visuals, list) or not 1 <= len(visuals) <= 128
            or not isinstance(sources, list)
            or not isinstance(timeline, list)
            or len(segments) != len(timeline)
            or isinstance(duration_ms, bool)
            or not isinstance(duration_ms, int) or duration_ms <= 0):
        raise ValueError("lesson scene handoff needs matching bounded records")

    source_ids = {
        source.get("id") for source in sources
        if isinstance(source, dict) and isinstance(source.get("id"), str)
    }
    if len(source_ids) != len(sources):
        raise ValueError("lesson scene handoff source records are invalid")

    visual_by_id: dict[str, dict[str, Any]] = {}
    visual_records = []
    for visual in visuals:
        if (not isinstance(visual, dict)
                or not isinstance(visual.get("id"), str)
                or not visual["id"]
                or not isinstance(visual.get("type"), str)
                or not visual["type"]
                or visual["id"] in visual_by_id):
            raise ValueError("lesson scene handoff visual records are invalid")
        visual_by_id[visual["id"]] = visual
        visual_records.append({
            "id": visual["id"],
            "type": visual["type"],
            "definition": visual,
            "definition_sha256": _canonical_sha256(visual),
        })

    beats = []
    previous_end_ms = 0
    for segment, timing in zip(segments, timeline):
        if not isinstance(segment, dict) or not isinstance(timing, dict):
            raise ValueError("lesson scene handoff beat records must be objects")
        segment_id = segment.get("id")
        narration = segment.get("narration")
        focus = segment.get("focus")
        beat_type = segment.get("beat_type")
        start_ms = timing.get("start_ms")
        end_ms = timing.get("end_ms")
        segment_sources = segment.get("source_ids")
        if (not isinstance(segment_id, str)
                or not segment_id
                or any(beat["segment_id"] == segment_id for beat in beats)
                or timing.get("segment_id") != segment_id
                or not isinstance(narration, str)
                or not isinstance(focus, str)
                or focus not in visual_by_id
                or not isinstance(beat_type, str)
                or not isinstance(segment_sources, list)
                or any(not isinstance(item, str) or item not in source_ids
                       for item in segment_sources)
                or isinstance(start_ms, bool) or not isinstance(start_ms, int)
                or isinstance(end_ms, bool) or not isinstance(end_ms, int)
                or start_ms != previous_end_ms or end_ms <= start_ms
                or end_ms > duration_ms):
            raise ValueError("lesson scene handoff beat does not match timeline")
        previous_end_ms = end_ms
        beats.append({
            "segment_id": segment_id,
            "beat_type": beat_type,
            "presentation_start_ms": start_ms,
            "presentation_end_ms": end_ms,
            "visual_id": focus,
            "narration_sha256": hashlib.sha256(
                narration.encode("utf-8")).hexdigest(),
            "source_ids": segment_sources,
        })

    if previous_end_ms != duration_ms:
        raise ValueError("lesson scene handoff timeline does not cover duration")

    handoff: dict[str, Any] = {
        "schema_version": 1,
        "kind": "qcos-lesson-scene-handoff",
        "authority": "planning_only",
        "status": "validated_handoff_not_rendered",
        "request_sha256": request_sha256,
        "lesson_id": manifest.get("video_id"),
        "scene_contract": {
            "name": "qcos-lesson-scene-handoff",
            "version": 1,
            "timebase": "lesson_presentation_ms",
            "visual_parameters": "authored_request_references",
            "physical_model_time": "separate_and_not_inferred",
        },
        "duration_ms": duration_ms,
        "visuals": visual_records,
        "beats": beats,
        "adapters": {
            "default_lesson_renderer": "not_consumed",
            "optional_projectile_preview": "phase_labels_only",
            "c17_scene_validation": "not_consumed",
            "qcs1_encoding": "not_consumed",
            "narration_audio": "not_rendered",
        },
        "limits": [
            "This handoff binds authored beat timing and visual references only.",
            "It does not contain rendered frames, narration audio, or captions.",
            "The media preview profile is not inferred from lesson presentation time.",
            "Source and claim review remain separate and pending.",
        ],
    }
    handoff["receipt_sha256"] = _canonical_sha256(handoff)
    return handoff
