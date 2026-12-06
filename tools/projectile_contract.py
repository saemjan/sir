"""Shared projectile model-to-preview sampling contract."""
from __future__ import annotations

PHYSICS_SAMPLE_COUNT = 60
ANIMATION_FPS = 12
ANIMATION_DURATION_MS = 10_000
ANIMATION_FRAME_COUNT = ANIMATION_FPS * ANIMATION_DURATION_MS // 1000


def animation_frame_for_sample(sample_index: int) -> int:
    if (isinstance(sample_index, bool) or not isinstance(sample_index, int)
            or not 0 <= sample_index < PHYSICS_SAMPLE_COUNT):
        raise ValueError("projectile sample index is outside the sampling contract")
    return round(
        sample_index * (ANIMATION_FRAME_COUNT - 1)
        / (PHYSICS_SAMPLE_COUNT - 1)
    )
