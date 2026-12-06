#!/usr/bin/env python3
"""Build a planning-only projection of the ATSW coordinates for a lesson."""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any


_UNIFIED_AXES = [
    "scene_x", "scene_y", "scene_z", "presentation_time_ms", "lesson_step",
]


def _sha256(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _matches_request(value: dict[str, Any], request_sha256: str) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("request_sha256"), str)
        and value["request_sha256"] == request_sha256
    )


def _stage_events(work_time_matrix: dict[str, Any]) -> list[dict[str, Any]]:
    stages = work_time_matrix.get("stages")
    if not isinstance(stages, list):
        raise ValueError("work-time matrix stages must be an array")
    events = []
    seen = set()
    for stage in stages:
        if (not isinstance(stage, dict)
                or not isinstance(stage.get("id"), str)
                or not isinstance(stage.get("engine"), str)
                or not isinstance(stage.get("state"), str)
                or not isinstance(stage.get("depends_on"), list)
                or any(not isinstance(item, str)
                       for item in stage["depends_on"])
                or not isinstance(stage.get("scope"), str)):
            raise ValueError("each workflow stage requires a complete record")
        if stage["id"] in seen:
            raise ValueError(f"duplicate workflow stage: {stage['id']}")
        seen.add(stage["id"])
        events.append({
            "id": stage["id"],
            "engine": stage["engine"],
            "state": stage["state"],
            "depends_on": stage["depends_on"],
            "scope": stage["scope"],
            "execution_receipt": False,
        })
    for event in events:
        if any(dependency not in seen for dependency in event["depends_on"]):
            raise ValueError(
                f"workflow stage {event['id']!r} has an unknown dependency")
    return events


def build_atsw_matrix(manifest: dict[str, Any],
                      work_time_matrix: dict[str, Any],
                      unified_matrix: dict[str, Any]) -> dict[str, Any]:
    """Project lesson planning records into ATSW without physical claims."""
    if not all(isinstance(item, dict) for item in (
            manifest, work_time_matrix, unified_matrix)):
        raise ValueError("ATSW inputs must be objects")
    if (isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1
            or isinstance(work_time_matrix.get("schema_version"), bool)
            or work_time_matrix.get("schema_version") != 1
            or work_time_matrix.get("authority") != "planning_only"
            or isinstance(unified_matrix.get("schema_version"), bool)
            or unified_matrix.get("schema_version") != 1
            or unified_matrix.get("kind") != "qcos-unified-space-time-matrix"
            or unified_matrix.get("authority") != "planning_only"):
        raise ValueError("ATSW requires schema-v1 planning inputs")
    request_sha256 = manifest.get("request_sha256")
    if (not isinstance(request_sha256, str) or len(request_sha256) != 64
            or any(char not in "0123456789abcdef"
                   for char in request_sha256)
            or not _matches_request(work_time_matrix, request_sha256)
            or not _matches_request(unified_matrix, request_sha256)):
        raise ValueError("ATSW input identities do not match")

    segments = manifest.get("segments")
    timeline = work_time_matrix.get("timeline")
    worldline = unified_matrix.get("worldline")
    if (not isinstance(segments, list) or not isinstance(timeline, list)
            or not isinstance(worldline, dict)
            or worldline.get("kind") != "presentation_path"
            or not isinstance(worldline.get("points"), list)
            or len(segments) != len(timeline)
            or len(segments) != len(worldline["points"])):
        raise ValueError("ATSW needs matching lesson and timeline records")
    axes = unified_matrix.get("axes")
    if (not isinstance(axes, list)
            or [axis.get("id") for axis in axes if isinstance(axis, dict)]
            != _UNIFIED_AXES):
        raise ValueError("unified matrix has unsupported spatial/time axes")

    duration_ms = work_time_matrix.get("target_duration_ms")
    if (isinstance(duration_ms, bool) or not isinstance(duration_ms, int)
            or duration_ms <= 0):
        raise ValueError("ATSW needs a positive presentation duration")

    scene_positions = []
    presentation_events = []
    world_points = []
    previous_end_ms = 0
    for index, (segment, timing, point) in enumerate(
            zip(segments, timeline, worldline["points"])):
        if not all(isinstance(item, dict)
                   for item in (segment, timing, point)):
            raise ValueError("ATSW segment, timing, and path items must be objects")
        segment_id = segment.get("id")
        if (not isinstance(segment_id, str)
                or timing.get("segment_id") != segment_id
                or point.get("segment_id") != segment_id):
            raise ValueError("ATSW segment identities do not match")
        start_ms = timing.get("start_ms")
        end_ms = timing.get("end_ms")
        if (isinstance(start_ms, bool) or not isinstance(start_ms, int)
                or isinstance(end_ms, bool) or not isinstance(end_ms, int)
                or start_ms != previous_end_ms or end_ms <= start_ms
                or end_ms > duration_ms):
            raise ValueError("ATSW presentation intervals are not contiguous")
        previous_end_ms = end_ms

        coordinates = point.get("coordinates")
        if (not isinstance(coordinates, list) or len(coordinates) != 5
                or coordinates[3] != start_ms or coordinates[4] != index):
            raise ValueError("ATSW path point does not match its timeline")
        spatial = coordinates[:3]
        for value in spatial:
            if (value is not None
                    and (isinstance(value, bool)
                         or not isinstance(value, (int, float))
                         or not math.isfinite(value))):
                raise ValueError("ATSW scene coordinates must be finite or null")

        scene_positions.append({
            "segment_id": segment_id,
            "coordinates": spatial,
            "unit": "scene_unit",
        })
        presentation_events.append({
            "segment_id": segment_id,
            "start_ms": start_ms,
            "end_ms": end_ms,
            "duration_ms": end_ms - start_ms,
        })
        world_points.append({
            "segment_id": segment_id,
            "lesson_step": index,
            "presentation_time_ms": start_ms,
            "scene_position_index": index,
        })

    if previous_end_ms != duration_ms:
        raise ValueError("ATSW presentation intervals do not cover duration")

    action_events = _stage_events(work_time_matrix)
    declared_equations = manifest.get("equations", [])
    if (not isinstance(declared_equations, list)
            or any(not isinstance(item, str) for item in declared_equations)):
        raise ValueError("lesson equations must be an array of strings")

    receipt: dict[str, Any] = {
        "schema_version": 1,
        "kind": "qcos-atsw-projection",
        "authority": "planning_only",
        "status": "bounded_projection",
        "lesson_id": manifest.get("video_id"),
        "request_sha256": request_sha256,
        "input_sha256": {
            "work_time_matrix": _sha256(work_time_matrix),
            "unified_space_time_matrix": _sha256(unified_matrix),
        },
        "coordinates": {
            "A": {
                "kind": "workflow_action_schedule",
                "state": "planning_only",
                "physical_action": "not_modeled",
                "events": action_events,
            },
            "T": {
                "kind": "presentation_time",
                "source": "WTM",
                "unit": "ms",
                "intervals": presentation_events,
                "physical_model_time": "not_modeled",
            },
            "S": {
                "kind": "scene_space",
                "unit": "scene_unit",
                "positions": scene_positions,
                "imaginary_flat_space": "not_modeled",
                "physical_field_volume": "not_modeled",
            },
            "W": {
                "kind": "lesson_presentation_path",
                "points": world_points,
                "physical_worldline": False,
                "observer_worldlines": "not_modeled",
            },
        },
        "V": {
            "state": "not_modeled",
            "reason": "scene coordinates do not define a physical field volume",
        },
        "M": {
            "state": "declared_unverified",
            "equations": declared_equations,
            "variational_action": "not_modeled",
            "null_geometry": "not_modeled",
        },
        "C": {
            "state": "workflow_status_only",
            "numeric_witness": "not_received",
            "conservation_check": "not_performed",
        },
        "algebra_channels": {
            "R": {
                "state": "present_not_integrated",
                "source": "core/c17/cos_rat.h",
            },
            "Q": {
                "state": "illustrative_only",
                "source": "unified_space_time_matrix",
                "numeric_representation": "floating_point",
            },
            "H": {"state": "not_modeled"},
            "O": {
                "state": "illustrative_only",
                "source": "unified_space_time_matrix",
                "numeric_representation": "floating_point",
            },
        },
        "limits": [
            "A contains workflow stage records, not a variational action integral.",
            "T is presentation time; physical model time is not inferred.",
            "S and W describe a lesson scene and presentation path, not physical geometry.",
            "V, observer worldlines, null geometry, and conservation are not modeled.",
            "Declared equations and illustrative algebra channels are not verified witnesses.",
        ],
    }
    receipt["receipt_sha256"] = _sha256(receipt)
    return receipt
