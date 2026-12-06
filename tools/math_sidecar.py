#!/usr/bin/env python3
"""Witness a Fortran projectile calculation against a Python reference."""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

if __package__:
    from tools.engine_paths import FORTRAN_SOURCE
else:
    from engine_paths import FORTRAN_SOURCE


class FortranUnavailable(RuntimeError):
    pass


def projectile_reference(v0: float, angle: float, gravity: float,
                         time_seconds: float) -> float:
    values = (v0, angle, gravity, time_seconds)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("projectile inputs must be finite")
    if v0 < 0 or gravity <= 0 or not 0 <= angle <= 90 or time_seconds < 0:
        raise ValueError("projectile inputs are outside their physical bounds")
    return (v0 * math.sin(math.radians(angle)) * time_seconds
            - 0.5 * gravity * time_seconds**2)


def _build_fortran_library(library_path: Path, compiler: str) -> ctypes.CDLL:
    result = subprocess.run(
        [compiler, "-shared", "-fPIC", "-O2", "-J", str(library_path.parent),
         str(FORTRAN_SOURCE), "-o", str(library_path)],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(f"gfortran build failed:\n{result.stderr[-4000:]}")
    return ctypes.CDLL(str(library_path))


def fortran_projectile(v0: float, angle: float, gravity: float,
                       time_seconds: float) -> float:
    compiler = shutil.which("gfortran")
    if not compiler:
        raise FortranUnavailable("gfortran is unavailable")
    with tempfile.TemporaryDirectory(prefix="qcos-fortran-") as temp_dir:
        library_path = Path(temp_dir) / "libqcos_projectile.so"
        library = _build_fortran_library(library_path, compiler)
        function = library.qcos_projectile_y
        function.argtypes = [ctypes.c_double] * 4
        function.restype = ctypes.c_double
        return function(v0, angle, gravity, time_seconds)


def fortran_projectile_state(
        x0: float, y0: float, v0: float, angle: float, gravity: float,
        time_seconds: float) -> tuple[float, float, float, float]:
    compiler = shutil.which("gfortran")
    if not compiler:
        raise FortranUnavailable("gfortran is unavailable")
    with tempfile.TemporaryDirectory(prefix="qcos-fortran-") as temp_dir:
        library_path = Path(temp_dir) / "libqcos_projectile.so"
        library = _build_fortran_library(library_path, compiler)
        function = library.qcos_projectile_state
        double_pointer = ctypes.POINTER(ctypes.c_double)
        function.argtypes = [
            ctypes.c_double, ctypes.c_double, ctypes.c_double,
            ctypes.c_double, ctypes.c_double, ctypes.c_double,
            double_pointer, double_pointer, double_pointer, double_pointer,
        ]
        function.restype = ctypes.c_int
        x, y, velocity_x, velocity_y = (ctypes.c_double() for _ in range(4))
        status = function(
            x0, y0, v0, angle, gravity, time_seconds,
            ctypes.byref(x), ctypes.byref(y), ctypes.byref(velocity_x),
            ctypes.byref(velocity_y),
        )
        if status != 1:
            raise ValueError("Fortran refused projectile state inputs")
        return x.value, y.value, velocity_x.value, velocity_y.value


def fortran_projectile_samples(
        v0: float, angle: float, gravity: float, flight_time: float,
        sample_count: int) -> list[tuple[float, float]]:
    compiler = shutil.which("gfortran")
    if not compiler:
        raise FortranUnavailable("gfortran is unavailable")
    if sample_count < 2 or sample_count > 60:
        raise ValueError("sample_count must be between 2 and 60")

    with tempfile.TemporaryDirectory(prefix="qcos-fortran-") as temp_dir:
        library_path = Path(temp_dir) / "libqcos_projectile.so"
        library = _build_fortran_library(library_path, compiler)
        function = library.qcos_projectile_samples
        double_array = ctypes.c_double * sample_count
        x_values = double_array()
        y_values = double_array()
        function.argtypes = [
            ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
            ctypes.c_int, ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double),
        ]
        function.restype = ctypes.c_int
        status = function(
            v0, angle, gravity, flight_time, sample_count,
            x_values, y_values,
        )
        if status != 1:
            raise ValueError("Fortran refused projectile sampling inputs")
        return list(zip(x_values, y_values))


def fortran_oscillator_samples(
        amplitude: float, frequency_hz: float, duration_seconds: float,
        sample_count: int) -> list[tuple[float, float]]:
    compiler = shutil.which("gfortran")
    if not compiler:
        raise FortranUnavailable("gfortran is unavailable")
    if sample_count < 2 or sample_count > 60:
        raise ValueError("sample_count must be between 2 and 60")

    with tempfile.TemporaryDirectory(prefix="qcos-fortran-") as temp_dir:
        library_path = Path(temp_dir) / "libqcos_projectile.so"
        library = _build_fortran_library(library_path, compiler)
        function = library.qcos_oscillator_samples
        double_array = ctypes.c_double * sample_count
        x_values = double_array()
        y_values = double_array()
        function.argtypes = [
            ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int,
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ]
        function.restype = ctypes.c_int
        status = function(
            amplitude, frequency_hz, duration_seconds, sample_count,
            x_values, y_values,
        )
        if status != 1:
            raise ValueError("Fortran refused oscillator sampling inputs")
        return list(zip(x_values, y_values))


def projectile_samples_reference(
        v0: float, angle: float, gravity: float, flight_time: float,
        sample_count: int) -> list[tuple[float, float]]:
    values = (v0, angle, gravity, flight_time)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("projectile inputs must be finite")
    if sample_count < 2 or sample_count > 60:
        raise ValueError("sample_count must be between 2 and 60")
    if (v0 <= 0 or gravity <= 0 or not 0 < angle < 90 or
            flight_time <= 0):
        raise ValueError("projectile sampling inputs are outside their bounds")
    angle_radians = math.radians(angle)
    samples = []
    for index in range(sample_count):
        time_seconds = flight_time * index / (sample_count - 1)
        x = v0 * math.cos(angle_radians) * time_seconds
        y = (v0 * math.sin(angle_radians) * time_seconds -
             0.5 * gravity * time_seconds * time_seconds)
        samples.append((x, 0.0 if abs(y) < 1e-12 else y))
    return samples


def oscillator_samples_reference(
        amplitude: float, frequency_hz: float, duration_seconds: float,
        sample_count: int) -> list[tuple[float, float]]:
    values = (amplitude, frequency_hz, duration_seconds)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("oscillator inputs must be finite")
    if (not 0 < amplitude <= 100 or not 0.1 <= frequency_hz <= 1.0 or
            not 0 < duration_seconds <= 60):
        raise ValueError("oscillator inputs are outside their bounds")
    if sample_count < 2 or sample_count > 60:
        raise ValueError("sample_count must be between 2 and 60")
    return [
        (
            amplitude * math.cos(
                2 * math.pi * frequency_hz * duration_seconds * index
                / (sample_count - 1)
            ),
            0.0,
        )
        for index in range(sample_count)
    ]


def calculate(v0: float, angle: float, gravity: float, time_seconds: float,
              require_fortran: bool = False) -> dict:
    reference = projectile_reference(v0, angle, gravity, time_seconds)
    try:
        result = fortran_projectile(v0, angle, gravity, time_seconds)
    except FortranUnavailable as exc:
        if require_fortran:
            raise
        return {
            "value": reference,
            "reference": "python",
            "fortran": "unavailable",
            "reason": str(exc),
        }
    if not math.isclose(result, reference, rel_tol=1e-12, abs_tol=1e-12):
        raise RuntimeError(
            f"Fortran/Python mismatch: {result!r} != {reference!r}")
    return {
        "value": result,
        "reference": "python",
        "fortran": "verified",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v0", type=float)
    parser.add_argument("angle", type=float, help="degrees, 0 to 90")
    parser.add_argument("gravity", type=float)
    parser.add_argument("time", type=float, help="seconds")
    parser.add_argument("--require-fortran", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = calculate(args.v0, args.angle, args.gravity, args.time,
                           args.require_fortran)
    except (ValueError, RuntimeError) as exc:
        parser.exit(2, f"[math] {exc}\n")
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
