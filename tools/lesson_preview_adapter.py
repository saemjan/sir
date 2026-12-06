#!/usr/bin/env python3
"""Adapt authored lesson timing to the bounded visual-only native preview."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

if __package__:
    from tools.projectile_contract import ANIMATION_FRAME_COUNT
else:
    from projectile_contract import ANIMATION_FRAME_COUNT

PHASE_SLOT_COUNT = 16
MAX_HANDOFF_BYTES = 65_536
MAX_PRESENTATION_DURATION_MS = 600_000
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


def _canonical_sha256(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-finite handoff JSON value is not allowed: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate handoff field: {key}")
        result[key] = value
    return result


def load_lesson_scene_handoff(path: Path) -> dict[str, Any]:
    path = Path(path)
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_HANDOFF_BYTES + 1)
        if len(raw) > MAX_HANDOFF_BYTES:
            raise ValueError(
                f"lesson scene handoff must not exceed "
                f"{MAX_HANDOFF_BYTES} bytes")
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_json_constant,
        )
    except UnicodeDecodeError as error:
        raise ValueError("lesson scene handoff must be UTF-8 JSON") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid lesson scene handoff JSON: {error}") from error
    if not isinstance(value, dict):
        raise ValueError("lesson scene handoff must be a JSON object")
    return value


def _phase_slot_counts(durations: list[int]) -> list[int]:
    remaining = PHASE_SLOT_COUNT - len(durations)
    total = sum(durations)
    counts = [1] * len(durations)
    remainders = []
    allocated = 0
    for index, duration in enumerate(durations):
        quotient, remainder = divmod(remaining * duration, total)
        counts[index] += quotient
        allocated += quotient
        remainders.append((remainder, index))
    for _remainder, index in sorted(
            remainders, key=lambda item: (-item[0], item[1])
    )[:remaining - allocated]:
        counts[index] += 1
    return counts


def _bounded_physics(visual: dict[str, Any]) -> dict[str, float]:
    fields = {
        "speed_m_s": visual.get("v0"),
        "angle_degrees": visual.get("angle"),
        "gravity_m_s2": visual.get("g"),
    }
    bounds = {
        "speed_m_s": (0.0, 1000.0),
        "angle_degrees": (0.0, 90.0),
        "gravity_m_s2": (0.1, 100.0),
    }
    result = {}
    for name, value in fields.items():
        minimum, maximum = bounds[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"lesson scene handoff has invalid {name}")
        lower_bound = (
            minimum <= value if name == "gravity_m_s2" else minimum < value
        )
        if not lower_bound or value > maximum:
            raise ValueError(f"lesson scene handoff has invalid {name}")
        if not math.isfinite(value) or (
                name == "angle_degrees" and value >= 90):
            raise ValueError(f"lesson scene handoff has invalid {name}")
        result[name] = float(value)
    return result


def adapt_lesson_scene_handoff(handoff: dict[str, Any]) -> dict[str, Any]:
    """Create a bounded phase schedule for a ten-second, silent-narration preview."""
    if not isinstance(handoff, dict):
        raise ValueError("lesson scene handoff must be an object")
    receipt_sha256 = handoff.get("receipt_sha256")
    payload = dict(handoff)
    payload.pop("receipt_sha256", None)
    if (handoff.get("schema_version") != 1
            or isinstance(handoff.get("schema_version"), bool)
            or handoff.get("kind") != "qcos-lesson-scene-handoff"
            or handoff.get("authority") != "planning_only"
            or handoff.get("status") != "validated_handoff_not_rendered"
            or not isinstance(receipt_sha256, str)
            or _SHA256.fullmatch(receipt_sha256) is None
            or _canonical_sha256(payload) != receipt_sha256):
        raise ValueError("lesson scene handoff receipt is invalid")

    scene_contract = handoff.get("scene_contract")
    visuals = handoff.get("visuals")
    beats = handoff.get("beats")
    duration_ms = handoff.get("duration_ms")
    request_sha256 = handoff.get("request_sha256")
    if (not isinstance(scene_contract, dict)
            or isinstance(scene_contract.get("version"), bool)
            or scene_contract.get("version") != 1
            or scene_contract.get("timebase") != "lesson_presentation_ms"
            or not isinstance(request_sha256, str)
            or _SHA256.fullmatch(request_sha256) is None
            or isinstance(duration_ms, bool)
            or not isinstance(duration_ms, int)
            or not 0 < duration_ms <= MAX_PRESENTATION_DURATION_MS
            or not isinstance(visuals, list) or len(visuals) != 1
            or not isinstance(beats, list)
            or not 1 <= len(beats) <= PHASE_SLOT_COUNT):
        raise ValueError("lesson scene handoff exceeds preview adapter bounds")

    visual_record = visuals[0]
    if not isinstance(visual_record, dict):
        raise ValueError("lesson scene handoff visual is invalid")
    definition = visual_record.get("definition")
    visual_id = visual_record.get("id")
    if (not isinstance(definition, dict)
            or visual_record.get("type") != "projectile_motion"
            or definition.get("id") != visual_id
            or definition.get("type") != "projectile_motion"
            or not isinstance(visual_id, str)
            or _IDENTIFIER.fullmatch(visual_id) is None
            or visual_record.get("definition_sha256")
            != _canonical_sha256(definition)):
        raise ValueError(
            "preview adapter supports one intact projectile visual only")
    physics = _bounded_physics(definition)

    durations = []
    previous_end_ms = 0
    labels = []
    seen_segments = set()
    for beat in beats:
        if not isinstance(beat, dict):
            raise ValueError("lesson scene handoff beat is invalid")
        segment_id = beat.get("segment_id")
        beat_type = beat.get("beat_type")
        start_ms = beat.get("presentation_start_ms")
        end_ms = beat.get("presentation_end_ms")
        if (not isinstance(segment_id, str)
                or _IDENTIFIER.fullmatch(segment_id) is None
                or not isinstance(beat_type, str)
                or _IDENTIFIER.fullmatch(beat_type) is None
                or segment_id in seen_segments
                or beat.get("visual_id") != visual_id
                or not isinstance(beat.get("narration_sha256"), str)
                or _SHA256.fullmatch(beat["narration_sha256"]) is None
                or isinstance(start_ms, bool) or not isinstance(start_ms, int)
                or isinstance(end_ms, bool) or not isinstance(end_ms, int)
                or start_ms != previous_end_ms or end_ms <= start_ms
                or end_ms > duration_ms):
            raise ValueError("lesson scene handoff beat timing is invalid")
        seen_segments.add(segment_id)
        previous_end_ms = end_ms
        durations.append(end_ms - start_ms)
        label = beat_type.upper()
        labels.append(label)
    if previous_end_ms != duration_ms:
        raise ValueError("lesson scene handoff timeline does not cover duration")

    slot_counts = _phase_slot_counts(durations)
    phase_labels = []
    phases = []
    slot_start = 0
    for beat, label, slot_count in zip(beats, labels, slot_counts):
        slot_end = slot_start + slot_count
        first_frame = (
            slot_start * ANIMATION_FRAME_COUNT + PHASE_SLOT_COUNT - 1
        ) // PHASE_SLOT_COUNT
        end_frame_exclusive = (
            slot_end * ANIMATION_FRAME_COUNT + PHASE_SLOT_COUNT - 1
        ) // PHASE_SLOT_COUNT
        phases.append({
            "segment_id": beat["segment_id"],
            "lesson_start_ms": beat["presentation_start_ms"],
            "lesson_end_ms": beat["presentation_end_ms"],
            "label": label,
            "phase_slots": slot_count,
            "first_frame": first_frame,
            "last_frame": end_frame_exclusive - 1,
        })
        phase_labels.extend([label] * slot_count)
        slot_start = slot_end

    adapter: dict[str, Any] = {
        "schema_version": 1,
        "kind": "qcos-lesson-preview-adapter",
        "authority": "visual_timing_adapter_only",
        "source_handoff_sha256": receipt_sha256,
        "request_sha256": request_sha256,
        "time_mapping": (
            "Each beat receives at least one of 16 uniform renderer phase "
            "slots; remaining slots use largest-remainder duration weighting "
            "to compress lesson timing into the fixed ten-second preview."
        ),
        "lesson_duration_ms": duration_ms,
        "preview": {
            "duration_ms": 10_000,
            "fps": 12,
            "frame_count": ANIMATION_FRAME_COUNT,
            "phase_slot_count": PHASE_SLOT_COUNT,
        },
        "physics": physics,
        "visual_id": visual_id,
        "phases": phases,
        "phase_labels": phase_labels,
        "narration": "not_consumed",
        "limits": [
            "Beat labels are visual cues, not spoken narration or captions.",
            "Physical-model time remains distinct from lesson presentation time.",
            "This adapter does not validate scientific claims or approve content.",
        ],
    }
    adapter["receipt_sha256"] = _canonical_sha256(adapter)
    return adapter
