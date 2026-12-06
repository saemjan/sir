#!/usr/bin/env python3
"""Resolve a simple topic through the local RTM index and build its lesson."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "knowledge_base" / "rtm_topics.json"
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

sys.path.insert(0, str(ROOT))

from tools.lesson_request import (  # noqa: E402
    _load_request,
    _validate_request,
    is_unreviewed_original_draft,
)


@dataclass(frozen=True)
class TopicEntry:
    key: str
    title: str
    request_path: Path
    video_id: str
    source_status: str


def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key in RTM topic index: {key}")
        result[key] = value
    return result


def _normalize(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


def _load_entries(catalog_path: Path) -> list[tuple[TopicEntry, list[str]]]:
    try:
        data = json.loads(
            catalog_path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read RTM topic index: {exc}") from exc
    if not isinstance(data, dict) or set(data) != {"schema_version", "topics"}:
        raise ValueError("RTM topic index must contain schema_version and topics")
    if isinstance(data["schema_version"], bool) or data["schema_version"] != 1:
        raise ValueError("unsupported RTM topic index schema_version")
    topics = data["topics"]
    if not isinstance(topics, list) or not topics or len(topics) > 100:
        raise ValueError("RTM topic index must contain 1 to 100 topics")

    entries = []
    aliases_seen: dict[str, str] = {}
    allowed_fields = {
        "id", "title", "aliases", "request", "video_id", "source_status",
    }
    for index, item in enumerate(topics):
        where = f"topics[{index}]"
        if not isinstance(item, dict) or set(item) != allowed_fields:
            raise ValueError(f"{where} has an invalid shape")
        key, title, video_id = item["id"], item["title"], item["video_id"]
        if (not isinstance(key, str) or not ID_PATTERN.fullmatch(key)
                or not isinstance(video_id, str)
                or not ID_PATTERN.fullmatch(video_id)):
            raise ValueError(f"{where} IDs must be lowercase and path-safe")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"{where}.title must be a non-empty string")
        if not isinstance(item["request"], str) or not item["request"].strip():
            raise ValueError(f"{where}.request must be a repository-relative path")
        if (not isinstance(item["source_status"], str)
                or not item["source_status"].strip()):
            raise ValueError(f"{where}.source_status must be non-empty")
        aliases = item["aliases"]
        if (not isinstance(aliases, list) or not aliases
                or any(not isinstance(alias, str) or not alias.strip()
                       for alias in aliases)):
            raise ValueError(f"{where}.aliases must contain non-empty strings")

        entry = TopicEntry(
            key=key,
            title=title.strip(),
            request_path=ROOT / item["request"],
            video_id=video_id,
            source_status=item["source_status"].strip(),
        )
        for alias in [key, title, *aliases]:
            normalized = _normalize(alias)
            if not normalized:
                raise ValueError(f"{where} contains an empty topic alias")
            previous = aliases_seen.get(normalized)
            if previous is not None and previous != key:
                raise ValueError(
                    f"topic alias {alias!r} is shared by {previous!r} and {key!r}"
                )
            aliases_seen[normalized] = key
        entries.append((entry, aliases))
    return entries


def resolve_topic(query: str,
                  catalog_path: Path = CATALOG) -> TopicEntry:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("enter a topic from the local RTM index")
    normalized_query = _normalize(query)
    if not normalized_query:
        raise ValueError("topic must contain letters or numbers")

    entries = _load_entries(catalog_path)
    matches = [
        entry for entry, aliases in entries
        if normalized_query in {
            _normalize(entry.key), _normalize(entry.title),
            *(_normalize(alias) for alias in aliases),
        }
    ]
    if not matches:
        available = ", ".join(entry.title for entry, _ in entries)
        raise ValueError(
            f"topic {query.strip()!r} is not in the local RTM index; "
            f"available: {available}"
        )
    if len(matches) != 1:
        raise ValueError(f"topic {query.strip()!r} is ambiguous in the RTM index")

    entry = matches[0]
    request, _ = _load_request(entry.request_path)
    metadata, sources, _ = _validate_request(request)
    if metadata["video_id"] != entry.video_id:
        raise ValueError(f"RTM topic {entry.key!r} points to the wrong lesson")
    if not is_unreviewed_original_draft(metadata, sources):
        raise ValueError(
            f"RTM topic {entry.key!r} is not eligible for an unreviewed "
            "draft render"
        )
    return entry


def run_topic(topic: str, *, output_dir: Path | None = None,
              render: bool = False) -> int:
    entry = resolve_topic(topic)
    _, request_sha256 = _load_request(entry.request_path)
    catalog_sha256 = hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    resolution = {
        "schema_version": 1,
        "match_mode": "exact_normalized_alias",
        "query": topic,
        "rtm_entry": entry.key,
        "title": entry.title,
        "state": "draft",
        "source_status": entry.source_status,
        "rtm_index": {
            "path": CATALOG.relative_to(ROOT).as_posix(),
            "sha256": catalog_sha256,
        },
        "lesson_request": {
            "path": entry.request_path.relative_to(ROOT).as_posix(),
            "sha256": request_sha256,
        },
    }
    from tools.lesson_pipeline import run_pipeline

    destination = (output_dir or
                   ROOT / "outputs" / "lessons" / entry.video_id).resolve()
    result = run_pipeline(
        entry.request_path,
        destination,
        render=render,
        production=False,
        rights_confirmed=False,
        rtm_resolution=resolution,
    )
    if result != 0:
        return result

    review_path = destination / "review.html"
    if not review_path.is_file():
        raise RuntimeError("topic workflow completed without review.html")
    print(f"[topic-to-video] review: {review_path}")
    if render:
        pipeline_path = destination / "pipeline.json"
        record = json.loads(pipeline_path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise RuntimeError("topic pipeline receipt must be an object")
        artifacts = record.get("artifacts")
        video_artifact = (
            artifacts.get("video") if isinstance(artifacts, dict) else None
        )
        if record.get("state") != "review-ready" or not isinstance(
                video_artifact, dict
        ) or not isinstance(video_artifact.get("path"), str):
            raise RuntimeError(
                "topic render completed without a review-ready video receipt")
        video_path = (destination / video_artifact["path"]).resolve()
        if destination not in video_path.parents or not video_path.is_file():
            raise RuntimeError(
                "topic video receipt does not point to a packaged video")
        print(f"[topic-to-video] video: {video_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", nargs="?")
    parser.add_argument("--list-topics", action="store_true")
    parser.add_argument("--render", action="store_true",
                        help="render a local Manim/XTTS draft MP4 and run QA")
    parser.add_argument("--output-dir", type=Path,
                        help="review bundle directory inside the repository")
    args = parser.parse_args(argv)
    if args.list_topics:
        try:
            for entry, _ in _load_entries(CATALOG):
                print(f"{entry.key}: {entry.title} ({entry.source_status})")
            return 0
        except ValueError as exc:
            print(f"[topic-to-video] {exc}", file=sys.stderr)
            return 2
    if not args.topic:
        parser.error("provide a topic or use --list-topics")
    try:
        return run_topic(args.topic, output_dir=args.output_dir,
                         render=args.render)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[topic-to-video] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
