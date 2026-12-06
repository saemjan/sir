#!/usr/bin/env python3
"""Compile a versioned, cited lesson request into the existing batch CSV."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import schema_validator
from tools.book_to_video import CSV_FIELDS
from tools.work_time_matrix import duration_milliseconds, timeline_beats

MAX_REQUEST_BYTES = 1_000_000
MAX_SOURCE_BYTES = 25_000_000
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
STYLE_PROFILES = {"qcos-intuition-v1"}
RIGHTS_BASES = {
    "original_derivation", "public_domain", "licensed", "user_permission",
}
SOURCE_RIGHTS_BASES = RIGHTS_BASES | {"reference_only"}
REVIEW_STATUSES = {"draft", "reviewed"}
RIGHTS_STATUSES = {"review_pending", "authorized"}
BEAT_TYPES = {
    "hook", "promise", "law", "experiment", "emphasis", "midpoint",
    "punchline", "cta", "quiz",
}


def _fail(message: str) -> None:
    raise ValueError(message)


def _required_string(obj: dict, key: str, where: str,
                     max_length: int = 500) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        _fail(f"{where}.{key} must be a non-empty string")
    value = value.strip()
    if len(value) > max_length:
        _fail(f"{where}.{key} exceeds {max_length} characters")
    return value


def _reject_unknown(obj: dict, allowed: set[str], where: str) -> None:
    unknown = set(obj) - allowed
    if unknown:
        _fail(f"{where} contains unsupported field(s): "
              + ", ".join(sorted(unknown)))


def _inside_root(path: Path, label: str) -> Path:
    resolved = path.resolve()
    if resolved == ROOT or ROOT not in resolved.parents:
        _fail(f"{label} must resolve to a file inside the repository")
    return resolved


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_request(path: Path) -> tuple[dict, str]:
    request_path = _inside_root(path if path.is_absolute() else ROOT / path,
                                "lesson request")
    if request_path.suffix.lower() != ".json" or not request_path.is_file():
        _fail("lesson request must be an existing .json file")
    if request_path.stat().st_size > MAX_REQUEST_BYTES:
        _fail(f"lesson request exceeds {MAX_REQUEST_BYTES} bytes")
    raw = request_path.read_bytes()
    try:
        request = json.loads(
            raw.decode("utf-8"),
            parse_constant=lambda value: _fail(
                f"non-finite JSON number is not allowed: {value}"),
            object_pairs_hook=_unique_object,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        _fail(f"invalid UTF-8 JSON request: {exc}")
    if not isinstance(request, dict):
        _fail("lesson request root must be a JSON object")
    return request, hashlib.sha256(raw).hexdigest()


def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
    obj = {}
    for key, value in pairs:
        if key in obj:
            _fail(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _validate_request(request: dict) -> tuple[dict, list[dict], list[dict]]:
    _reject_unknown(request, {
        "schema_version", "video_id", "title", "topic", "audience",
        "language", "orientation", "target_duration_sec", "review_status",
        "reviewer", "reviewed_at", "style_profile", "tagline", "question",
        "rights", "sources", "equations", "visuals", "segments",
    }, "request")
    if (isinstance(request.get("schema_version"), bool)
            or request.get("schema_version") != 1):
        _fail("schema_version must be 1")
    video_id = _required_string(request, "video_id", "request", 64)
    if not ID_PATTERN.fullmatch(video_id):
        _fail("video_id must contain only lowercase letters, digits, '_' or '-'")
    title = _required_string(request, "title", "request", 100)
    topic = _required_string(request, "topic", "request", 240)
    audience = _required_string(request, "audience", "request", 120)
    language = _required_string(request, "language", "request", 32)
    profile = _required_string(request, "style_profile", "request", 64)
    if profile not in STYLE_PROFILES:
        _fail(f"style_profile must be one of {sorted(STYLE_PROFILES)}")
    review_status = request.get("review_status")
    if not isinstance(review_status, str) or review_status not in REVIEW_STATUSES:
        _fail(f"review_status must be one of {sorted(REVIEW_STATUSES)}")
    orientation = request.get("orientation", "vertical")
    if (not isinstance(orientation, str)
            or orientation not in schema_validator.ORIENTATIONS):
        _fail(f"orientation must be one of {sorted(schema_validator.ORIENTATIONS)}")
    duration = request.get("target_duration_sec")
    if (isinstance(duration, bool) or not isinstance(duration, (int, float))
            or not math.isfinite(duration)):
        _fail("target_duration_sec must be a number")
    if not 90 < duration <= 600:
        _fail("lesson request duration must be greater than 90 and at most 600 seconds")

    rights = request.get("rights")
    if not isinstance(rights, dict):
        _fail("rights must be an object")
    _reject_unknown(rights, {"basis", "status"}, "rights")
    rights_basis = _required_string(rights, "basis", "rights", 64)
    if rights_basis not in RIGHTS_BASES:
        _fail(f"rights.basis must be one of {sorted(RIGHTS_BASES)}")
    rights_status = _required_string(rights, "status", "rights", 40)
    if rights_status not in RIGHTS_STATUSES:
        _fail(f"rights.status must be one of {sorted(RIGHTS_STATUSES)}")
    if review_status == "reviewed":
        if rights_status != "authorized":
            _fail("reviewed requests require rights.status='authorized'")
        _required_string(request, "reviewer", "request", 120)
        _required_string(request, "reviewed_at", "request", 40)

    sources = request.get("sources")
    if not isinstance(sources, list) or not sources or len(sources) > 32:
        _fail("sources must contain 1 to 32 source objects")
    source_ids = set()
    normalized_sources = []
    for index, source in enumerate(sources):
        where = f"sources[{index}]"
        if not isinstance(source, dict):
            _fail(f"{where} must be an object")
        _reject_unknown(source, {
            "id", "kind", "title", "locator", "rights_basis", "assumptions",
            "path", "page_selection",
        }, where)
        source_id = _required_string(source, "id", where, 64)
        if not ID_PATTERN.fullmatch(source_id) or source_id in source_ids:
            _fail(f"{where}.id must be unique and path-safe")
        source_ids.add(source_id)
        kind = _required_string(source, "kind", where, 40)
        if kind not in {"book", "web", "dataset", "original_derivation"}:
            _fail(f"{where}.kind is unsupported")
        basis = _required_string(source, "rights_basis", where, 64)
        if basis not in SOURCE_RIGHTS_BASES:
            _fail(f"{where}.rights_basis is unsupported")
        normalized = {
            "id": source_id,
            "kind": kind,
            "title": _required_string(source, "title", where, 240),
            "locator": _required_string(source, "locator", where, 500),
            "rights_basis": basis,
        }
        assumptions = source.get("assumptions", [])
        if not isinstance(assumptions, list) or any(
                not isinstance(item, str) or not item.strip()
                for item in assumptions):
            _fail(f"{where}.assumptions must be an array of non-empty strings")
        normalized["assumptions"] = assumptions
        source_path = source.get("path")
        if source_path is not None:
            if not isinstance(source_path, str) or not source_path.strip():
                _fail(f"{where}.path must be a repository-relative path")
            resolved = _inside_root(ROOT / source_path, f"{where}.path")
            if not resolved.is_file() or resolved.stat().st_size > MAX_SOURCE_BYTES:
                _fail(f"{where}.path must be a file no larger than "
                      f"{MAX_SOURCE_BYTES} bytes")
            normalized["path"] = resolved.relative_to(ROOT).as_posix()
            normalized["sha256"] = _sha256(resolved)
        page_selection = source.get("page_selection")
        if page_selection is not None:
            if not isinstance(page_selection, str) or not page_selection.strip():
                _fail(f"{where}.page_selection must be a non-empty string")
            if source_path is None:
                _fail(f"{where}.page_selection requires an attached path")
            if len(page_selection) > 500:
                _fail(f"{where}.page_selection exceeds 500 characters")
            normalized["page_selection"] = page_selection.strip()
        normalized_sources.append(normalized)

    visuals = request.get("visuals")
    if not isinstance(visuals, list) or not visuals or len(visuals) > 32:
        _fail("visuals must contain 1 to 32 visual objects")
    visual_ids = set()
    for index, visual in enumerate(visuals):
        where = f"visuals[{index}]"
        if not isinstance(visual, dict):
            _fail(f"{where} must be an object")
        visual_id = _required_string(visual, "id", where, 64)
        if not ID_PATTERN.fullmatch(visual_id) or visual_id in visual_ids:
            _fail(f"{where}.id must be unique and path-safe")
        visual_ids.add(visual_id)
        visual_type = visual.get("type")
        if (not isinstance(visual_type, str)
                or visual_type not in schema_validator.KNOWN_PRIMITIVES):
            _fail(f"{where}.type is not a known QCOS primitive")

    segments = request.get("segments")
    if not isinstance(segments, list) or not 3 <= len(segments) <= 16:
        _fail("segments must contain 3 to 16 narration segments")
    segment_ids = set()
    normalized_segments = []
    for index, segment in enumerate(segments):
        where = f"segments[{index}]"
        if not isinstance(segment, dict):
            _fail(f"{where} must be an object")
        _reject_unknown(segment, {
            "id", "narration", "source_ids", "focus", "beat_type",
        }, where)
        segment_id = _required_string(segment, "id", where, 64)
        if not ID_PATTERN.fullmatch(segment_id) or segment_id in segment_ids:
            _fail(f"{where}.id must be unique and path-safe")
        segment_ids.add(segment_id)
        narration = _required_string(segment, "narration", where, 5000)
        citation_ids = segment.get("source_ids")
        if (not isinstance(citation_ids, list) or not citation_ids
                or any(not isinstance(item, str) or item not in source_ids
                       for item in citation_ids)):
            _fail(f"{where}.source_ids must cite known source IDs")
        focus = _required_string(segment, "focus", where, 64)
        if focus not in visual_ids:
            _fail(f"{where}.focus must match a visual id")
        beat_type = segment.get("beat_type")
        if not isinstance(beat_type, str) or beat_type not in BEAT_TYPES:
            _fail(f"{where}.beat_type is not a supported lesson beat")
        normalized_segments.append({
            "id": segment_id,
            "narration": narration,
            "source_ids": citation_ids,
            "focus": focus,
            "beat_type": beat_type,
        })

    equations = request.get("equations", [])
    if (not isinstance(equations, list)
            or any(not isinstance(item, str) or not item.strip()
                   for item in equations)):
        _fail("equations must be an array of non-empty strings")
    if len(equations) > schema_validator.MAX_EQUATIONS:
        _fail(f"equations may contain at most {schema_validator.MAX_EQUATIONS} items")
    if sum(len(item) for item in equations) > 720:
        _fail("combined equation text exceeds 720 characters")

    return {
        "video_id": video_id,
        "title": title,
        "topic": topic,
        "audience": audience,
        "language": language,
        "style_profile": profile,
        "review_status": review_status,
        "orientation": orientation,
        "duration": float(duration),
        "rights": {"basis": rights_basis, "status": rights_status},
        "tagline": _required_string(request, "tagline", "request", 200),
        "question": _required_string(request, "question", "request", 500),
        "equations": equations,
        "visuals": visuals,
    }, normalized_sources, normalized_segments


def is_unreviewed_original_draft(metadata: dict,
                                 sources: list[dict]) -> bool:
    return (
        metadata["review_status"] == "draft"
        and metadata["rights"]["status"] == "review_pending"
        and metadata["rights"]["basis"] == "original_derivation"
        and bool(sources)
        and all(
            source["rights_basis"] in {"original_derivation", "reference_only"}
            and "path" not in source
            for source in sources
        )
    )


def compile_request(request_path: Path, output_path: Path) -> Path:
    request, request_hash = _load_request(Path(request_path))
    metadata, sources, segments = _validate_request(request)
    script = " ".join(segment["narration"] for segment in segments)
    words = schema_validator.spoken_words(script)
    duration = metadata["duration"]
    low, high = (schema_validator.WORDS_PER_SEC[0] * duration,
                 schema_validator.WORDS_PER_SEC[1] * duration)
    if not low <= words <= high:
        _fail(f"{words} spoken words are outside the {low:.0f}-{high:.0f} "
              f"word band for {duration:.0f} seconds")

    beats = timeline_beats(segments, duration_milliseconds(duration))

    fields = list(CSV_FIELDS)
    for field in ("style_profile", "audience"):
        if field not in fields:
            fields.append(field)
    row = {
        "video_id": metadata["video_id"],
        "concept_type": "GENERIC",
        "header_title": metadata["title"],
        "tagline": metadata["tagline"],
        "question_text": "",
        "option_a": "",
        "option_b": "",
        "option_c": "",
        "option_d": "",
        "correct_answer": "",
        "equations_json": json.dumps(metadata["equations"], ensure_ascii=False),
        "visual_data_json": json.dumps(metadata["visuals"], ensure_ascii=False),
        "audio_script": script,
        "orientation": metadata["orientation"],
        "beats_json": json.dumps(beats, ensure_ascii=False),
        "target_duration_sec": str(duration),
        "style_profile": metadata["style_profile"],
        "audience": metadata["audience"],
        "language": metadata["language"],
    }
    errors, warnings = schema_validator.validate_row(
        row, fields, require_oracle=True, require_routes=True,
        require_schema=True,
    )
    if errors:
        _fail("compiled lesson failed QCOS content gates: " + "; ".join(errors))
    if warnings:
        _fail("compiled lesson has blocking route/content warnings: "
              + "; ".join(warnings))

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        writer.writerow(row)

    manifest_path = output_path.with_suffix(".manifest.json")
    manifest = {
        "schema_version": 1,
        "request_sha256": request_hash,
        "video_id": metadata["video_id"],
        "title": metadata["title"],
        "topic": metadata["topic"],
        "question": metadata["question"],
        "tagline": metadata["tagline"],
        "audience": metadata["audience"],
        "language": metadata["language"],
        "style_profile": metadata["style_profile"],
        "orientation": metadata["orientation"],
        "equations": metadata["equations"],
        "visuals": metadata["visuals"],
        "review_status": metadata["review_status"],
        "rights": metadata["rights"],
        "sources": sources,
        "segments": segments,
        "narration_sha256": hashlib.sha256(
            script.encode("utf-8")).hexdigest(),
        "narration_word_count": words,
        "target_duration_sec": duration,
        "content_gate": "passed",
        "csv_path": output_path.as_posix(),
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = compile_request(args.request, args.output)
    except (OSError, ValueError, TypeError) as exc:
        print(f"[lesson-request] {exc}", file=sys.stderr)
        return 2
    print(f"[lesson-request] compiled {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
