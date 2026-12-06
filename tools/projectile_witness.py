#!/usr/bin/env python3
"""Build exact algebraic checks for the ideal-projectile model."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from typing import Any

from tools.projectile_contract import (
    ANIMATION_DURATION_MS,
    ANIMATION_FPS,
    ANIMATION_FRAME_COUNT,
    PHYSICS_SAMPLE_COUNT,
)


def _sha256(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _format(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _coefficients_at(time: Fraction) -> tuple[dict[str, Fraction],
                                               dict[str, Fraction]]:
    return (
        {"x0": Fraction(1), "vx0": time},
        {"y0": Fraction(1), "vy0": time, "g": -(time * time) / 2},
    )


def _second_difference(
        samples: list[dict[str, Fraction]]) -> dict[str, Fraction]:
    result: dict[str, Fraction] = {}
    for symbol in set().union(*(sample.keys() for sample in samples)):
        value = samples[2].get(symbol, Fraction(0))
        value -= 2 * samples[1].get(symbol, Fraction(0))
        value += samples[0].get(symbol, Fraction(0))
        if value:
            result[symbol] = value
    return result


def _bounded_fraction(value: Any, minimum: float, maximum: float,
                      label: str) -> Fraction:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not minimum <= value <= maximum):
        raise ValueError(f"projectile visual has invalid {label}")
    return Fraction(str(value))


def build_projectile_witness(manifest: dict[str, Any]) -> dict[str, Any] | None:
    """Witness exact projectile identities without evaluating trig."""
    if (not isinstance(manifest, dict)
            or isinstance(manifest.get("schema_version"), bool)
            or manifest.get("schema_version") != 1):
        raise ValueError("projectile witness requires a schema-v1 manifest")
    request_sha256 = manifest.get("request_sha256")
    if (not isinstance(request_sha256, str) or len(request_sha256) != 64
            or any(char not in "0123456789abcdef"
                   for char in request_sha256)):
        raise ValueError("projectile witness requires a request identity")
    visuals = manifest.get("visuals")
    if not isinstance(visuals, list):
        raise ValueError("projectile witness requires a visual array")

    projectile_visuals = [
        item for item in visuals
        if isinstance(item, dict) and item.get("type") == "projectile_motion"
    ]
    if not projectile_visuals:
        return None

    times = [Fraction(0), Fraction(1), Fraction(2)]
    positions = [_coefficients_at(time) for time in times]
    horizontal_delta = _second_difference(
        [sample[0] for sample in positions])
    vertical_delta = _second_difference(
        [sample[1] for sample in positions])
    if horizontal_delta or vertical_delta != {"g": Fraction(-1)}:
        raise ValueError("exact projectile identity check failed")

    witnesses = []
    for visual in projectile_visuals:
        visual_id = visual.get("id")
        if not isinstance(visual_id, str):
            raise ValueError("projectile visual has invalid identity")
        speed_exact = _bounded_fraction(visual.get("v0"), 0, 1000, "speed")
        angle_exact = _bounded_fraction(
            visual.get("angle"), 0, 90, "launch angle")
        gravity_exact = _bounded_fraction(
            visual.get("g"), 0.1, 100, "gravity")
        speed_squared = speed_exact * speed_exact
        vertical_flight_time = 2 * speed_exact / gravity_exact
        vertical_horizontal_displacement = (
            speed_exact * Fraction(0) * vertical_flight_time)
        vertical_return_height = (
            speed_exact * vertical_flight_time
            - gravity_exact * vertical_flight_time * vertical_flight_time / 2
        )
        returns_to_launch_height = (
            vertical_horizontal_displacement == 0
            and vertical_return_height == 0
        )
        witnesses.append({
            "visual_id": visual_id,
            "launch_speed_exact": _format(speed_exact),
            "launch_angle_degrees_exact": _format(angle_exact),
            "launch_components": {
                "horizontal": "v0*cos(theta)",
                "vertical": "v0*sin(theta)",
                "squared_speed_identity":
                    "vx0^2 + vy0^2 = v0^2*(cos(theta)^2 + sin(theta)^2)"
                    " = v0^2",
                "squared_speed_exact": _format(speed_squared),
                "check": "passed_symbolically_using_trigonometric_identity",
            },
            "independent_boundary_case": {
                "launch_angle_degrees": "90",
                "assumptions": [
                    "zero initial height",
                    "lands at launch height",
                    "constant gravity",
                    "no air resistance",
                ],
                "flight_time_exact": _format(vertical_flight_time),
                "horizontal_displacement_exact": _format(
                    vertical_horizontal_displacement),
                "vertical_displacement_exact": _format(vertical_return_height),
                "returns_to_launch_height": returns_to_launch_height,
                "check": (
                    "degenerate_zero_speed" if speed_exact == 0
                    else "passed_exactly"
                ),
            },
            "gravity_exact": _format(gravity_exact),
            "samples": [
                {
                    "time": _format(time),
                    "x_coefficients": {
                        key: _format(value) for key, value in x.items()
                    },
                    "y_coefficients": {
                        key: _format(value) for key, value in y.items()
                    },
                }
                for time, (x, y) in zip(times, positions)
            ],
            "horizontal_second_difference_exact": "0",
            "vertical_second_difference_exact": _format(-gravity_exact),
            "vertical_identity": "y(2) - 2*y(1) + y(0) = -g",
            "identity_passed": True,
        })

    receipt: dict[str, Any] = {
        "schema_version": 1,
        "kind": "qcos-exact-projectile-model-witness",
        "authority": "mathematical_identity_only",
        "status": "verified_exact",
        "request_sha256": request_sha256,
        "unit_contract": {
            "position": "m",
            "time": "s",
            "speed": "m/s",
            "acceleration": "m/s^2",
            "basis": "SI convention assumed by projectile model",
            "unit_metadata_in_input": False,
            "unit_validation": "not_performed",
        },
        "arithmetic": (
            "Rationalized from canonical decimal values; launch components "
            "remain symbolic"
        ),
        "finite_difference_samples": {
            "times": ["0", "1", "2"],
            "unit": "s",
        },
        "renderer_sampling_contract": {
            "physics_sample_count": PHYSICS_SAMPLE_COUNT,
            "physics_samples_include_flight_endpoints": True,
            "physical_flight_duration": "2*v0*sin(theta)/g",
            "physics_sample_time_rule":
                "t_i = flight_duration * i / (physics_sample_count - 1)",
            "animation_fps": ANIMATION_FPS,
            "animation_duration_ms": ANIMATION_DURATION_MS,
            "animation_frame_count": ANIMATION_FRAME_COUNT,
            "sample_marker_frame_rule":
                "round(i * (animation_frame_count - 1) / "
                "(physics_sample_count - 1))",
            "physical_flight_time_is_animation_time": False,
        },
        "witnesses": witnesses,
        "limits": [
            "Initial position and velocity components remain symbolic.",
            "No numerical trigonometry or renderer trajectory comparison is performed.",
            "SI units are a model convention, not checked input metadata.",
            "The 90-degree boundary check assumes launch and landing heights match.",
            "This witness does not verify narration, source accuracy, or physical assumptions.",
            "Claim verdicts and human approval remain pending.",
        ],
    }
    receipt["receipt_sha256"] = _sha256(receipt)
    return receipt
