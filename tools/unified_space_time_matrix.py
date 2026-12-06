"""Build a dependency-free, planning-only QCOS space-time matrix."""
from __future__ import annotations

import math
from typing import Any, Sequence


def _real_components(value: Sequence[float], size: int,
                     label: str) -> tuple[float, ...]:
    if not isinstance(value, (list, tuple)) or len(value) != size:
        raise ValueError(f"{label} must contain exactly {size} real values")
    if any(isinstance(item, bool)
           or not isinstance(item, (int, float)) for item in value):
        raise ValueError(f"{label} values must be finite real numbers")
    try:
        result = tuple(float(item) for item in value)
    except OverflowError as exc:
        raise ValueError(f"{label} values must be finite real numbers") from exc
    if any(not math.isfinite(item) for item in result):
        raise ValueError(f"{label} values must be finite real numbers")
    return result


def _conjugate(value: tuple[float, ...]) -> tuple[float, ...]:
    return (value[0],) + tuple(-item for item in value[1:])


def _cayley_dickson_product(
        left: tuple[float, ...],
        right: tuple[float, ...]) -> tuple[float, ...]:
    """Use (a,b)*(c,d) = (a*c-conj(d)*b, d*a+b*conj(c))."""
    if len(left) == 1:
        return (left[0] * right[0],)
    half = len(left) // 2
    a, b = left[:half], left[half:]
    c, d = right[:half], right[half:]
    first = _cayley_dickson_product(a, c)
    conjugate_d_b = _cayley_dickson_product(_conjugate(d), b)
    d_a = _cayley_dickson_product(d, a)
    b_conjugate_c = _cayley_dickson_product(b, _conjugate(c))
    return tuple(x - y for x, y in zip(first, conjugate_d_b)) + tuple(
        x + y for x, y in zip(d_a, b_conjugate_c))


def quaternion_multiply(left: Sequence[float],
                        right: Sequence[float]) -> tuple[float, ...]:
    """Multiply quaternions in the basis (1, i, j, k)."""
    result = _cayley_dickson_product(
        _real_components(left, 4, "left quaternion"),
        _real_components(right, 4, "right quaternion"),
    )
    if any(not math.isfinite(item) for item in result):
        raise ValueError("quaternion product is not finite")
    return result


def octonion_multiply(left: Sequence[float],
                      right: Sequence[float]) -> tuple[float, ...]:
    """Multiply octonions using the documented Cayley-Dickson convention."""
    result = _cayley_dickson_product(
        _real_components(left, 8, "left octonion"),
        _real_components(right, 8, "right octonion"),
    )
    if any(not math.isfinite(item) for item in result):
        raise ValueError("octonion product is not finite")
    return result


def _norm_squared(value: Sequence[float], size: int, label: str) -> float:
    components = _real_components(value, size, label)
    try:
        result = math.fsum(item * item for item in components)
    except OverflowError as exc:
        raise ValueError(f"{label} norm is not finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{label} norm is not finite")
    return result


def quaternion_norm_squared(value: Sequence[float]) -> float:
    return _norm_squared(value, 4, "quaternion")


def octonion_norm_squared(value: Sequence[float]) -> float:
    return _norm_squared(value, 8, "octonion")


def complex_hilbert_inner_product(
        left: Sequence[complex],
        right: Sequence[complex]) -> complex:
    """Return the finite-dimensional inner product, conjugate-linear first."""
    if (not isinstance(left, (list, tuple))
            or not isinstance(right, (list, tuple))
            or not left or len(left) != len(right)):
        raise ValueError("Hilbert vectors must be non-empty and equal length")

    def checked(value: complex) -> complex:
        if (isinstance(value, bool)
                or not isinstance(value, (int, float, complex))):
            raise ValueError("Hilbert amplitudes must be finite complex values")
        try:
            result = complex(value)
        except OverflowError as exc:
            raise ValueError(
                "Hilbert amplitudes must be finite complex values") from exc
        if not math.isfinite(result.real) or not math.isfinite(result.imag):
            raise ValueError("Hilbert amplitudes must be finite complex values")
        return result

    result = sum(
        (checked(a).conjugate() * checked(b)
         for a, b in zip(left, right)),
        0j,
    )
    if not math.isfinite(result.real) or not math.isfinite(result.imag):
        raise ValueError("Hilbert inner product is not finite")
    return result


def _scene_position(visual: dict[str, Any]) -> list[float | None]:
    center = visual.get("center")
    if center is None:
        return [None, None, None]
    return list(_real_components(
        center, 3, f"visual {visual.get('id')!r} center"))


def build_unified_space_time_matrix(
        manifest: dict[str, Any],
        work_time_matrix: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, dict) or not isinstance(work_time_matrix, dict):
        raise ValueError("manifest and work-time matrix must be objects")
    if (isinstance(work_time_matrix.get("schema_version"), bool)
            or work_time_matrix.get("schema_version") != 1
            or work_time_matrix.get("authority") != "planning_only"):
        raise ValueError("work-time matrix must be planning-only schema v1")
    request_sha256 = manifest.get("request_sha256")
    if (isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1
            or not isinstance(request_sha256, str)
            or request_sha256 != work_time_matrix.get("request_sha256")):
        raise ValueError("lesson and work-time matrix identities do not match")

    visuals = manifest.get("visuals")
    segments = manifest.get("segments")
    timeline = work_time_matrix.get("timeline")
    if not isinstance(visuals, list) or not isinstance(segments, list):
        raise ValueError("lesson visuals and segments must be arrays")
    if not isinstance(timeline, list) or len(timeline) != len(segments):
        raise ValueError("timeline must contain one entry per lesson segment")
    duration_ms = work_time_matrix.get("target_duration_ms")
    if (isinstance(duration_ms, bool) or not isinstance(duration_ms, int)
            or duration_ms <= 0):
        raise ValueError("work-time matrix needs a positive target duration")

    visuals_by_id = {}
    for visual in visuals:
        if not isinstance(visual, dict) or not isinstance(
                visual.get("id"), str):
            raise ValueError("each visual must have a string id")
        if visual["id"] in visuals_by_id:
            raise ValueError(f"duplicate visual id: {visual['id']}")
        visuals_by_id[visual["id"]] = visual

    axes = [
        {"id": "scene_x", "kind": "scene_space", "unit": "scene_unit"},
        {"id": "scene_y", "kind": "scene_space", "unit": "scene_unit"},
        {"id": "scene_z", "kind": "scene_space", "unit": "scene_unit"},
        {
            "id": "presentation_time_ms",
            "kind": "presentation_time",
            "unit": "ms",
            "source": "WTM",
        },
        {
            "id": "lesson_step",
            "kind": "discrete_order",
            "unit": "ordinal",
            "source": "lesson_request",
        },
    ]

    points = []
    previous_end_ms = 0
    for index, (segment, timing) in enumerate(zip(segments, timeline)):
        if not isinstance(segment, dict) or not isinstance(timing, dict):
            raise ValueError("segments and timeline entries must be objects")
        segment_id = segment.get("id")
        focus = segment.get("focus")
        if (not isinstance(segment_id, str)
                or timing.get("segment_id") != segment_id):
            raise ValueError("timeline segment identity mismatch")
        if not isinstance(focus, str) or focus not in visuals_by_id:
            raise ValueError(f"segment {segment_id!r} has an unknown visual")

        start_ms = timing.get("start_ms")
        end_ms = timing.get("end_ms")
        if (isinstance(start_ms, bool) or not isinstance(start_ms, int)
                or isinstance(end_ms, bool) or not isinstance(end_ms, int)
                or start_ms != previous_end_ms
                or end_ms <= start_ms or end_ms > duration_ms):
            raise ValueError(
                f"segment {segment_id!r} has invalid presentation boundaries")
        previous_end_ms = end_ms
        position = _scene_position(visuals_by_id[focus])
        progress = start_ms / duration_ms
        phase = 2 * math.pi * progress
        scalar = math.cos(phase)
        imaginary = math.sin(phase)
        quaternion = (scalar,) + (imaginary / math.sqrt(3),) * 3
        octonion = (scalar,) + (imaginary / math.sqrt(7),) * 7
        hilbert_state = (complex(scalar), complex(imaginary))

        points.append({
            "segment_id": segment_id,
            "coordinates": position + [start_ms, index],
            "algebra_demo": {
                "interpretation": "illustrative_only",
                "phase_radians": phase,
                "quaternion": list(quaternion),
                "quaternion_norm_squared": quaternion_norm_squared(
                    quaternion),
                "octonion": list(octonion),
                "octonion_norm_squared": octonion_norm_squared(octonion),
                "complex_hilbert_state": [
                    [value.real, value.imag] for value in hilbert_state
                ],
                "hilbert_norm_squared": complex_hilbert_inner_product(
                    hilbert_state, hilbert_state).real,
            },
        })
    if previous_end_ms != duration_ms:
        raise ValueError("unified timeline does not cover target duration")

    stages = work_time_matrix.get("stages")
    if not isinstance(stages, list):
        raise ValueError("work-time matrix stages must be an array")
    stage_lanes = []
    for order, stage in enumerate(stages):
        if (not isinstance(stage, dict)
                or not isinstance(stage.get("engine"), str)
                or not isinstance(stage.get("state"), str)
                or not isinstance(stage.get("depends_on", []), list)):
            raise ValueError("each engine stage needs engine and state")
        stage_lanes.append({
            "order": order,
            "stage_id": stage.get("id"),
            "engine": stage["engine"],
            "state": stage["state"],
            "depends_on": stage.get("depends_on", []),
            "elapsed_ms": None,
        })

    return {
        "schema_version": 1,
        "kind": "qcos-unified-space-time-matrix",
        "authority": "planning_only",
        "lesson_id": manifest.get("video_id"),
        "request_sha256": request_sha256,
        "rtm_resolution": work_time_matrix.get("rtm_resolution"),
        "dimension_count": len(axes),
        "axes": axes,
        "time_matrices": {
            "lesson_presentation": {
                "source": "WTM",
                "state": "scheduled",
                "unit": "ms",
                "timeline": work_time_matrix["timeline"],
            },
            "engine_work_order": {
                "source": "WTM",
                "state": "planning_only",
                "unit": "ordinal",
                "lanes": stage_lanes,
            },
            "physical_model_time": {
                "state": "not_modeled",
                "unit": None,
                "values": None,
            },
            "imaginary_time": {
                "state": "symbolic_only",
                "notation": "t -> i*tau",
                "unit": None,
                "values": None,
                "physical_claim": False,
            },
        },
        "worldline": {
            "kind": "presentation_path",
            "physical_interpretation": "none",
            "coordinates": [
                axis["id"] for axis in axes
            ],
            "points": points,
        },
        "algebra_contract": {
            "quaternion": {
                "real_dimension": 4,
                "basis": ["1", "i", "j", "k"],
                "interpretation": "illustrative_algebra_channel",
            },
            "octonion": {
                "real_dimension": 8,
                "basis": ["1", "e1", "e2", "e3",
                          "e4", "e5", "e6", "e7"],
                "multiplication": (
                    "Cayley-Dickson: (a,b)*(c,d)="
                    "(a*c-conj(d)*b,d*a+b*conj(c))"
                ),
                "interpretation": "illustrative_algebra_channel",
            },
            "complex_hilbert": {
                "field": "complex",
                "inner_product": "conjugate_linear_first",
                "interpretation": "separate_complex_state_vector",
            },
        },
        "production_ready": False,
    }
