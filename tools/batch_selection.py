"""Shared CSV, ID, duration, and chunk selection for render batches."""
from __future__ import annotations

from pathlib import Path

import schema_validator

FORMATS = {"all", "short", "lecture"}


def select_rows(csv_path: Path, *, only: str = "", batch_format: str = "all",
                chunk: int = 0, total_chunks: int = 1) -> tuple[list[str], list[dict]]:
    if batch_format not in FORMATS:
        raise ValueError(f"batch format must be one of {sorted(FORMATS)}")
    if total_chunks < 1 or chunk < 0 or chunk >= total_chunks:
        raise ValueError("chunk must be in [0, total_chunks)")

    header, rows = schema_validator.read_rows(csv_path)
    if only:
        requested = {item.strip() for item in only.split(",") if item.strip()}
        available = {row.get("video_id") for row in rows}
        missing = requested - available
        if missing:
            raise ValueError(f"unknown video_id(s): {', '.join(sorted(missing))}")
        rows = [row for row in rows if row.get("video_id") in requested]

    if total_chunks > 1:
        rows = rows[chunk::total_chunks]

    if batch_format != "all":
        def is_short(row: dict) -> bool:
            try:
                return float(row.get("target_duration_sec", 180)) <= 90
            except (TypeError, ValueError):
                return False

        rows = [
            row for row in rows
            if (is_short(row) if batch_format == "short" else not is_short(row))
        ]
    return header, rows
