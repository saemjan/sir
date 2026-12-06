#!/usr/bin/env python3
"""Build a bounded, multi-language physics video preview."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if __package__:
    from tools import math_sidecar, preview_audio
    from tools.engine_paths import (
        LISP_PLANNER, RUST_BINARY, RUST_MANIFEST, RUST_ROOT,
    )
    from tools.projectile_contract import (
        ANIMATION_DURATION_MS, ANIMATION_FPS, ANIMATION_FRAME_COUNT,
        PHYSICS_SAMPLE_COUNT, animation_frame_for_sample,
    )
    from tools.lesson_preview_adapter import (
        adapt_lesson_scene_handoff, load_lesson_scene_handoff,
    )
else:
    import math_sidecar
    import preview_audio
    from engine_paths import LISP_PLANNER, RUST_BINARY, RUST_MANIFEST, RUST_ROOT
    from projectile_contract import (
        ANIMATION_DURATION_MS, ANIMATION_FPS, ANIMATION_FRAME_COUNT,
        PHYSICS_SAMPLE_COUNT, animation_frame_for_sample,
    )
    from lesson_preview_adapter import (
        adapt_lesson_scene_handoff, load_lesson_scene_handoff,
    )

ROOT = Path(__file__).resolve().parents[1]
WIDTH = 480
HEIGHT = 270
FPS = ANIMATION_FPS
DURATION_MS = ANIMATION_DURATION_MS
FRAME_COUNT = ANIMATION_FRAME_COUNT
SAMPLE_COUNT = PHYSICS_SAMPLE_COUNT
MAX_OBJECTS = 128
WIRE_HEADER_SIZE = 28
WIRE_OBJECT_SIZE = 44
PROJECTILE_BASELINE = 830_000
PROJECTILE_PLOT_HEIGHT = 500_000
TITLE_CHARACTERS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 =-/.:()"
)


class SceneObject(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_uint32),
        ("primitive", ctypes.c_int),
        ("first_frame", ctypes.c_uint32),
        ("last_frame", ctypes.c_uint32),
        ("x_from", ctypes.c_int32),
        ("y_from", ctypes.c_int32),
        ("x_to", ctypes.c_int32),
        ("y_to", ctypes.c_int32),
        ("extent_x", ctypes.c_int32),
        ("extent_y", ctypes.c_int32),
        ("rgba", ctypes.c_uint32),
    ]


class Scene(ctypes.Structure):
    _fields_ = [
        ("width", ctypes.c_uint32),
        ("height", ctypes.c_uint32),
        ("fps", ctypes.c_uint32),
        ("duration_ms", ctypes.c_uint32),
        ("frame_count", ctypes.c_uint32),
        ("object_count", ctypes.c_uint32),
        ("objects", SceneObject * MAX_OBJECTS),
    ]


class PipelineError(RuntimeError):
    pass


def _valid_title(title: object) -> bool:
    return (
        isinstance(title, str)
        and bool(title.strip())
        and len(title) <= 40
        and title.isascii()
        and all(character in TITLE_CHARACTERS for character in title)
    )


def _reject_json_constant(value: str) -> None:
    raise PipelineError(f"non-finite JSON value is not allowed: {value}")


def _load_animation_input(path: Path) -> dict:
    try:
        if path.stat().st_size > 16_384:
            raise PipelineError("animation input must not exceed 16384 bytes")
        raw = path.read_text(encoding="utf-8")

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise PipelineError(f"duplicate animation input field: {key}")
                result[key] = value
            return result
        data = json.loads(
            raw,
            object_pairs_hook=unique_object,
            parse_constant=_reject_json_constant,
        )
    except OSError as error:
        raise PipelineError(f"cannot read animation input {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise PipelineError(f"invalid animation input JSON: {error}") from error
    if not isinstance(data, dict):
        raise PipelineError("animation input must be a JSON object")
    model = data.get("model", "projectile")
    if not isinstance(model, str) or model not in {
            "projectile", "harmonic_oscillator"}:
        raise PipelineError(
            "model must be 'projectile' or 'harmonic_oscillator'"
        )
    allowed = {
        "title", "model",
        *(
            {"speed_m_s", "angle_degrees", "gravity_m_s2"}
            if model == "projectile"
            else {"amplitude_m", "frequency_hz"}
        ),
    }
    unknown = set(data) - allowed
    if unknown:
        raise PipelineError(
            "unsupported animation input field(s): " + ", ".join(sorted(unknown))
        )
    if "title" in data and not _valid_title(data["title"]):
        raise PipelineError(
            "title must be 1 to 40 ASCII letters, numbers, spaces, or =-/.:()"
        )
    model_fields = (
        ("speed_m_s", "angle_degrees", "gravity_m_s2")
        if model == "projectile" else ("amplitude_m", "frequency_hz")
    )
    for key in model_fields:
        if key in data and (
                isinstance(data[key], bool)
                or not isinstance(data[key], (int, float))
                or not math.isfinite(data[key])):
            raise PipelineError(f"{key} must be a finite number")
    data["model"] = model
    return data


def _checked(command: list[str], *, cwd: Path = ROOT,
             env: dict[str, str] | None = None,
             timeout: int = 180) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command, cwd=cwd, env=env, capture_output=True, text=True,
        timeout=timeout,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise PipelineError(
            f"command failed ({result.returncode}): {' '.join(command)}\n{detail[-5000:]}"
        )
    return result


def _require_tools() -> dict[str, str]:
    names = {
        "C compiler": ("cc", "gcc", "clang"),
        "C++ compiler": ("c++", "g++", "clang++"),
        ".NET SDK": ("dotnet",),
        "SBCL": ("sbcl",),
        "Fortran compiler": ("gfortran",),
        "Rust Cargo": ("cargo",),
        "FFmpeg": ("ffmpeg",),
        "FFprobe": ("ffprobe",),
    }
    found: dict[str, str] = {}
    missing = []
    for label, candidates in names.items():
        path = next((shutil.which(candidate) for candidate in candidates
                     if shutil.which(candidate)), None)
        if path:
            found[label] = path
        else:
            missing.append(f"{label} ({'/'.join(candidates)})")
    if missing:
        raise PipelineError("missing required tools: " + ", ".join(missing))
    return found


def _boot_cpp_and_csharp(dotnet: str) -> dict:
    _checked([sys.executable, "tools/build.py", "cli"])
    env = os.environ.copy()
    env["SAEM_CLI"] = str(ROOT / "build" / "saem_cli")
    env["DOTNET_ROLL_FORWARD"] = "Major"
    result = _checked([
        dotnet, "run", "--project",
        str(ROOT / "SaemQcos" / "VideoPreflight" / "VideoPreflight.csproj"),
        "--configuration", "Release", "--no-launch-profile",
    ], env=env)
    lines = [line for line in result.stdout.splitlines()
             if line.lstrip().startswith("{")]
    if len(lines) != 1:
        raise PipelineError("C# preflight did not emit exactly one JSON result")
    try:
        boot = json.loads(lines[0])
    except json.JSONDecodeError as error:
        raise PipelineError(f"C# preflight emitted invalid JSON: {error}") from error
    if (not isinstance(boot, dict) or boot.get("status") != "OK" or
            not isinstance(boot.get("hash"), str) or
            not re.fullmatch(r"[0-9a-f]{64}", boot["hash"])):
        raise PipelineError("C# preflight did not verify the C++ core boot")
    return boot


def _lesson_plan(sbcl: str, kind: str = "animation") -> dict:
    result = _checked([
        sbcl, "--script",
        str(LISP_PLANNER),
        kind,
    ])
    lines = [line for line in result.stdout.splitlines() if line.startswith("{")]
    if len(lines) != 1:
        raise PipelineError("Lisp lesson planner did not emit exactly one JSON plan")
    try:
        plan = json.loads(lines[0])
    except json.JSONDecodeError as error:
        raise PipelineError(f"Lisp lesson planner emitted invalid JSON: {error}") from error
    if (not isinstance(plan, dict) or
            plan.get("schema_version") != 1 or plan.get("planner") != "symbolic-lisp" or
            plan.get("kind") != kind or
            not isinstance(plan.get("beats"), list) or not plan["beats"] or
            len(plan["beats"]) > 16 or
            not all(isinstance(beat, str) and beat for beat in plan["beats"])):
        raise PipelineError("Lisp lesson plan violates the preview contract")
    return plan


def _phase_labels(beats: list[str]) -> str:
    labels = []
    for beat in beats:
        if beat.casefold() == "citations":
            labels.append("CITATIONS: NONE")
        else:
            labels.append(re.sub(r"[^A-Za-z0-9 .:/()=-]", " ", beat))
    return "|".join(labels)


def _preview_phase_labels(plan: dict, lesson_preview: dict | None) -> str:
    if lesson_preview is not None:
        return "|".join(lesson_preview["phase_labels"])
    return _phase_labels(plan["beats"])


def _compile_scene_validator(cc: str, output: Path) -> None:
    _checked([
        cc, "-std=c17", "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared",
        str(ROOT / "core" / "c17" / "scene.c"), "-o", str(output),
    ])


def encode_scene(samples: list[tuple[float, float]], horizontal_range: float,
                 maximum_height: float, library_path: Path,
                 model: str = "projectile") -> bytes:
    if len(samples) != SAMPLE_COUNT:
        raise PipelineError(f"expected {SAMPLE_COUNT} physics samples")
    if not (math.isfinite(horizontal_range) and horizontal_range > 0 and
            math.isfinite(maximum_height) and maximum_height > 0):
        raise PipelineError("scene extents must be positive and finite")
    if model not in {"projectile", "harmonic_oscillator"}:
        raise PipelineError(f"unsupported scene model: {model}")

    library = ctypes.CDLL(str(library_path))
    library.qcos_scene_init.argtypes = [
        ctypes.POINTER(Scene), ctypes.c_uint32, ctypes.c_uint32,
        ctypes.c_uint32, ctypes.c_uint32,
    ]
    library.qcos_scene_init.restype = ctypes.c_int
    library.qcos_scene_add.argtypes = [
        ctypes.POINTER(Scene), ctypes.POINTER(SceneObject),
    ]
    library.qcos_scene_add.restype = ctypes.c_int
    library.qcos_scene_validate.argtypes = [ctypes.POINTER(Scene)]
    library.qcos_scene_validate.restype = ctypes.c_int
    library.qcos_scene_encode_wire.argtypes = [
        ctypes.POINTER(Scene), ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
    ]
    library.qcos_scene_encode_wire.restype = ctypes.c_int

    scene = Scene()
    status = library.qcos_scene_init(
        ctypes.byref(scene), WIDTH, HEIGHT, FPS, DURATION_MS,
    )
    if status != 0:
        raise PipelineError(f"C17 scene initialization failed with status {status}")

    def add_circle(object_id: int, x: int, y: int, first: int, last: int,
                   color: int) -> None:
        item = SceneObject(
            object_id, 2, first, last, x, y, x, y, 8_000, 0, color,
        )
        result = library.qcos_scene_add(ctypes.byref(scene), ctypes.byref(item))
        if result != 0:
            raise PipelineError(
                f"C17 refused scene object {object_id} with status {result}"
            )

    for index, (x_m, y_m) in enumerate(samples):
        if not (math.isfinite(x_m) and math.isfinite(y_m)):
            raise PipelineError(f"Fortran produced a non-finite sample at {index}")
        if model == "projectile":
            if (x_m < -1e-9 or x_m > horizontal_range + 1e-9 or
                    y_m < -1e-9 or y_m > maximum_height + 1e-9):
                raise PipelineError(
                    f"Fortran sample {index} lies outside the model bounds"
                )
            x_progress = max(0.0, min(1.0, x_m / horizontal_range))
            y_progress = max(0.0, min(1.0, y_m / maximum_height))
            y = PROJECTILE_BASELINE - round(y_progress * PROJECTILE_PLOT_HEIGHT)
        else:
            amplitude = horizontal_range / 2
            if abs(x_m) > amplitude + 1e-9 or abs(y_m) > 1e-9:
                raise PipelineError(
                    f"Fortran oscillator sample {index} lies outside the model bounds"
                )
            x_progress = max(0.0, min(1.0, (x_m + amplitude) / horizontal_range))
            y = 520_000
        x = 70_000 + round(x_progress * 860_000)
        add_circle(index + 1, x, y, 0, FRAME_COUNT - 1, 0x3FBF9CFF)
        first_frame = animation_frame_for_sample(index)
        add_circle(1001 + index, x, y, first_frame,
                   min(first_frame + 1, FRAME_COUNT - 1), 0xFFC857FF)

    status = library.qcos_scene_validate(ctypes.byref(scene))
    if status != 0:
        raise PipelineError(f"C17 scene validation failed with status {status}")
    output = (ctypes.c_uint8 * (WIRE_HEADER_SIZE +
                                MAX_OBJECTS * WIRE_OBJECT_SIZE))()
    written = ctypes.c_uint32()
    status = library.qcos_scene_encode_wire(
        ctypes.byref(scene), output, len(output), ctypes.byref(written),
    )
    if status != 0:
        raise PipelineError(f"C17 QCS1 encoding failed with status {status}")
    expected_size = WIRE_HEADER_SIZE + SAMPLE_COUNT * 2 * WIRE_OBJECT_SIZE
    if written.value != expected_size:
        raise PipelineError(
            f"C17 encoded {written.value} bytes; expected {expected_size}"
        )
    return bytes(output[:written.value])


def _probe_video(ffprobe: str, video: Path) -> dict:
    result = _checked([
        ffprobe, "-v", "error", "-count_frames",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,avg_frame_rate,duration,nb_read_frames,sample_rate,channels",
        "-of", "json", str(video),
    ])
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise PipelineError(f"FFprobe emitted invalid JSON: {error}") from error
    if not isinstance(data, dict):
        raise PipelineError("FFprobe returned an invalid stream document")
    streams = data.get("streams", [])
    if not isinstance(streams, list) or len(streams) != 2:
        raise PipelineError("preview must contain exactly one video and one audio stream")
    video_streams = [stream for stream in streams
                     if isinstance(stream, dict) and stream.get("codec_type") == "video"]
    audio_streams = [stream for stream in streams
                     if isinstance(stream, dict) and stream.get("codec_type") == "audio"]
    if len(video_streams) != 1 or len(audio_streams) != 1:
        raise PipelineError("preview must contain exactly one video and one audio stream")
    video_stream, audio_stream = video_streams[0], audio_streams[0]
    try:
        frame_count = int(video_stream.get("nb_read_frames", -1))
        video_duration = float(video_stream.get("duration", 0))
        audio_duration = float(audio_stream.get("duration", 0))
    except (TypeError, ValueError) as error:
        raise PipelineError(
            "FFprobe omitted valid audio/video duration or frame metadata"
        ) from error
    if (video_stream.get("codec_name") != "mpeg4" or
            video_stream.get("width") != WIDTH or video_stream.get("height") != HEIGHT or
            video_stream.get("avg_frame_rate") != f"{FPS}/1" or
            frame_count != FRAME_COUNT or
            not math.isclose(video_duration, 10.0, rel_tol=0.0, abs_tol=0.05)):
        raise PipelineError(
            f"rendered video does not meet the 10-second contract: {video_stream}"
        )
    if (audio_stream.get("codec_name") != "aac" or
            audio_stream.get("sample_rate") != str(preview_audio.SAMPLE_RATE) or
            audio_stream.get("channels") != 1 or
            not math.isclose(audio_duration, 10.0, rel_tol=0.0, abs_tol=0.1)):
        raise PipelineError(
            f"rendered audio does not meet the 10-second mono AAC contract: "
            f"{audio_stream}"
        )
    return {"video": video_stream, "audio": audio_stream}


def create_preview(output: Path, speed: float = 20.0, angle: float = 45.0,
                   gravity: float = 9.81,
                   title: str | None = None, model: str = "projectile",
                   amplitude: float = 1.0, frequency_hz: float = 0.5,
                   lesson_handoff: dict | None = None) -> dict:
    lesson_preview = (
        adapt_lesson_scene_handoff(lesson_handoff)
        if lesson_handoff is not None else None
    )
    if lesson_preview is not None:
        if model != "projectile":
            raise PipelineError(
                "lesson scene handoff preview supports projectile motion only"
            )
        expected = lesson_preview["physics"]
        if (speed != expected["speed_m_s"]
                or angle != expected["angle_degrees"]
                or gravity != expected["gravity_m_s2"]):
            raise PipelineError(
                "projectile parameters must match the lesson scene handoff"
            )
    if model == "projectile":
        if (not all(math.isfinite(value) for value in (speed, angle, gravity)) or
                not 0 < speed <= 1000 or not 0 < angle < 90 or
                not 0.1 <= gravity <= 100):
            raise PipelineError(
                "use finite speed in (0, 1000] m/s, angle in (0, 90) degrees, "
                "and gravity in [0.1, 100] m/s^2"
            )
    elif model == "harmonic_oscillator":
        if (not math.isfinite(amplitude) or not math.isfinite(frequency_hz)
                or not 0 < amplitude <= 100
                or not 0.1 <= frequency_hz <= 1.0):
            raise PipelineError(
                "use finite amplitude in (0, 100] m and frequency in [0.1, 1] Hz"
            )
    else:
        raise PipelineError("model must be 'projectile' or 'harmonic_oscillator'")
    if title is None:
        title = "IDEAL PROJECTILE" if model == "projectile" else "IDEAL OSCILLATOR"
    if not _valid_title(title):
        raise PipelineError("title must be 1 to 40 supported ASCII characters")
    if output.suffix.lower() != ".mp4":
        raise PipelineError("output path must have an .mp4 extension")
    tools = _require_tools()

    boot = _boot_cpp_and_csharp(tools[".NET SDK"])
    is_projectile = model == "projectile"
    plan = _lesson_plan(
        tools["SBCL"], "animation" if is_projectile else "harmonic_oscillator",
    )
    if is_projectile:
        flight_time = 2 * speed * math.sin(math.radians(angle)) / gravity
        samples = math_sidecar.fortran_projectile_samples(
            speed, angle, gravity, flight_time, SAMPLE_COUNT,
        )
        reference = math_sidecar.projectile_samples_reference(
            speed, angle, gravity, flight_time, SAMPLE_COUNT,
        )
        horizontal_range = samples[-1][0]
        vertical_extent = speed**2 * math.sin(math.radians(angle))**2 / (2 * gravity)
    else:
        samples = math_sidecar.fortran_oscillator_samples(
            amplitude, frequency_hz, DURATION_MS / 1000, SAMPLE_COUNT,
        )
        reference = math_sidecar.oscillator_samples_reference(
            amplitude, frequency_hz, DURATION_MS / 1000, SAMPLE_COUNT,
        )
        horizontal_range = 2 * amplitude
        vertical_extent = amplitude
    if len(samples) != len(reference):
        raise PipelineError("Fortran/Python produced different sample counts")
    if any(not (math.isclose(actual[0], expected[0], rel_tol=1e-12, abs_tol=1e-12)
                    and math.isclose(actual[1], expected[1], rel_tol=1e-12, abs_tol=1e-12))
           for actual, expected in zip(samples, reference)):
        raise PipelineError("Fortran/Python trajectory samples do not agree")
    if is_projectile and (horizontal_range <= 0 or vertical_extent <= 0):
        raise PipelineError("sampled trajectory does not have positive range and height")
    physics = {"model": model}
    if is_projectile:
        apex_time = speed * math.sin(math.radians(angle)) / gravity
        apex_state = math_sidecar.fortran_projectile_state(
            0.0, 0.0, speed, angle, gravity, apex_time,
        )
        expected_apex = (
            horizontal_range / 2,
            vertical_extent,
            speed * math.cos(math.radians(angle)),
            0.0,
        )
        if any(not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
               for actual, expected in zip(apex_state, expected_apex)):
            raise PipelineError(
                "Fortran projectile apex state does not match the analytic "
                f"witness: {apex_state!r} != {expected_apex!r}"
            )
        physics.update(
            model="ideal projectile; no air resistance; level launch and landing",
            animation_timing="10-second illustrative timing; not physical flight time",
            speed_m_s=speed,
            angle_degrees=angle,
            gravity_m_s2=gravity,
            flight_time_s=flight_time,
            apex_state={
                "time_s": apex_time,
                "x_m": apex_state[0],
                "y_m": apex_state[1],
                "velocity_x_m_s": apex_state[2],
                "velocity_y_m_s": apex_state[3],
            },
            cross_check="Fortran samples and apex state matched analytic witnesses",
        )
        equation = "X = V COS(THETA) T   Y = V SIN(THETA) T - 1/2 G T^2"
    else:
        if any(not math.isclose(actual[0], expected[0], rel_tol=1e-12, abs_tol=1e-12)
               for actual, expected in zip(samples, reference)):
            raise PipelineError(
                "Fortran oscillator samples do not match the analytic witness"
            )
        physics.update(
            model="ideal undamped simple harmonic motion",
            animation_timing="10-second illustration; frequency controls cycles",
            amplitude_m=amplitude,
            frequency_hz=frequency_hz,
            period_s=1 / frequency_hz,
            angular_frequency_rad_s=2 * math.pi * frequency_hz,
            cross_check="Fortran oscillator samples matched analytic cosine samples",
        )
        equation = "X = A COS(2 PI F T)"

    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qcos-preview-", dir=output.parent) as temp:
        temp_dir = Path(temp)
        validator = temp_dir / "libqcos_scene.so"
        _compile_scene_validator(tools["C compiler"], validator)
        scene_wire = encode_scene(
            samples, horizontal_range, vertical_extent, validator,
            model=model,
        )
        scene_path = temp_dir / "projectile.qcs1"
        scene_path.write_bytes(scene_wire)
        soundtrack_path = temp_dir / "projectile-soundtrack.wav"
        audio_info = preview_audio.create_preview_soundtrack(
            soundtrack_path, DURATION_MS,
            ("launch", "apex", "landing") if is_projectile
            else ("start", "midpoint", "end"),
        )

        _checked([
            tools["Rust Cargo"], "build", "--release", "--manifest-path",
            str(RUST_MANIFEST),
        ])
        raw_path = temp_dir / "frames.rgb"
        labels = _preview_phase_labels(plan, lesson_preview)
        _checked([
            str(RUST_BINARY), "--raw", str(scene_path), str(raw_path), title,
            equation, labels,
        ])
        expected_raw_size = FRAME_COUNT * WIDTH * HEIGHT * 3
        if raw_path.stat().st_size != expected_raw_size:
            raise PipelineError(
                f"Rust renderer wrote {raw_path.stat().st_size} bytes; "
                f"expected {expected_raw_size}"
            )

        staged_video = temp_dir / "projectile-preview.mp4"
        _checked([
            tools["FFmpeg"], "-y", "-nostdin", "-hide_banner", "-loglevel",
            "error", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size",
            f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS), "-i", str(raw_path),
            "-i", str(soundtrack_path), "-frames:v", str(FRAME_COUNT),
            "-c:v", "mpeg4", "-q:v", "3", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k", "-ar", str(preview_audio.SAMPLE_RATE),
            "-ac", "1", "-shortest", "-movflags", "+faststart",
            str(staged_video),
        ])
        stream = _probe_video(tools["FFprobe"], staged_video)
        os.replace(staged_video, output)

    manifest = {
        "title": title,
        "status": "UNREVIEWED PREVIEW",
        "reviewed": False,
        "narration": None,
        "claim_status": (
            "The equation is model-derived and cross-checked; no source-page "
            "citations or teacher review are included."
        ),
        "video": str(output),
        "video_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "video_stream": stream["video"],
        "audio_stream": stream["audio"],
        "audio": {key: value for key, value in audio_info.items() if key != "path"},
        "build_sources_sha256": {
            "cpp_core_source_id": boot["hash"],
            "fortran_projectile": hashlib.sha256(
                math_sidecar.FORTRAN_SOURCE.read_bytes(),
            ).hexdigest(),
            "lisp_lesson_planner": hashlib.sha256(
                LISP_PLANNER.read_bytes(),
            ).hexdigest(),
            "rust_frame_renderer": hashlib.sha256(
                (RUST_ROOT / "src/main.rs").read_bytes(),
            ).hexdigest(),
            "rust_animation_library": hashlib.sha256(
                (RUST_ROOT / "src/lib.rs").read_bytes()
                + (RUST_ROOT / "src/animation.rs").read_bytes(),
            ).hexdigest(),
            "procedural_sound_design": hashlib.sha256(
                (ROOT / "sound_design.py").read_bytes(),
            ).hexdigest(),
            "procedural_soundscape": hashlib.sha256(
                (ROOT / "soundscape.py").read_bytes(),
            ).hexdigest(),
            "preview_audio": hashlib.sha256(
                Path(preview_audio.__file__).read_bytes(),
            ).hexdigest(),
            "c17_scene_contract": hashlib.sha256(
                (ROOT / "core/c17/scene.c").read_bytes(),
            ).hexdigest(),
            "python_orchestration": hashlib.sha256(
                Path(__file__).read_bytes(),
            ).hexdigest(),
            "lesson_preview_adapter": hashlib.sha256(
                Path(
                    __file__).with_name("lesson_preview_adapter.py"
                ).read_bytes(),
            ).hexdigest(),
        },
        "scene": {
            "width": WIDTH,
            "height": HEIGHT,
            "fps": FPS,
            "duration_ms": DURATION_MS,
            "frames": FRAME_COUNT,
            "objects": SAMPLE_COUNT * 2,
            "qcs1_sha256": hashlib.sha256(scene_wire).hexdigest(),
        },
        "physics": physics,
        "lesson_scene_adapter": lesson_preview,
        "language_gates": {
            "cpp_core": boot["status"],
            "csharp_facade": "verified",
            "common_lisp_lesson_plan": plan["planner"],
            "fortran_math": physics["cross_check"],
            "c17_scene_contract": "validated and encoded as QCS1",
            "rust_animation_library": "verified by exact raw-frame byte count",
            "procedural_audio": "original seeded pad and sound cues generated",
            "python_orchestration": "completed",
            "lesson_scene_handoff_adapter": (
                "bounded visual timing only"
                if lesson_preview is not None else "not_requested"
            ),
        },
        "lesson_plan": plan,
    }
    manifest_path = output.with_suffix(".manifest.json")
    temporary_manifest = manifest_path.with_suffix(
        manifest_path.suffix + ".tmp",
    )
    temporary_manifest.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary_manifest, manifest_path)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path,
        help="small JSON animation input (fields depend on the selected model)",
    )
    parser.add_argument(
        "--lesson-handoff", type=Path,
        help="optional lesson_scene_handoff.json for duration-weighted beat labels",
    )
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "build" / "video" / "projectile-preview.mp4",
    )
    parser.add_argument("--speed", type=float, help="m/s")
    parser.add_argument("--angle", type=float, help="degrees")
    parser.add_argument("--gravity", type=float, help="m/s^2")
    parser.add_argument(
        "--model", choices=("projectile", "harmonic_oscillator"),
        help="physics model in the input file",
    )
    parser.add_argument("--amplitude", type=float, help="oscillator amplitude in m")
    parser.add_argument("--frequency", type=float, help="oscillator frequency in Hz")
    args = parser.parse_args(argv)
    try:
        settings = _load_animation_input(args.input) if args.input else {}
        model = args.model if args.model is not None else settings.get(
            "model", "projectile",
        )
        lesson_handoff = None
        if args.lesson_handoff is not None:
            lesson_handoff = load_lesson_scene_handoff(args.lesson_handoff)
            lesson_preview = adapt_lesson_scene_handoff(lesson_handoff)
            if model != "projectile":
                raise PipelineError(
                    "--lesson-handoff supports projectile motion only"
                )
            expected = lesson_preview["physics"]
            supplied = {
                "speed_m_s": args.speed if args.speed is not None
                else settings.get("speed_m_s"),
                "angle_degrees": args.angle if args.angle is not None
                else settings.get("angle_degrees"),
                "gravity_m_s2": args.gravity if args.gravity is not None
                else settings.get("gravity_m_s2"),
            }
            if any(value is not None and value != expected[key]
                   for key, value in supplied.items()):
                raise PipelineError(
                    "input or command-line projectile parameters conflict "
                    "with the lesson scene handoff"
                )
            settings["speed_m_s"] = expected["speed_m_s"]
            settings["angle_degrees"] = expected["angle_degrees"]
            settings["gravity_m_s2"] = expected["gravity_m_s2"]
        if model == "harmonic_oscillator" and any(
                value is not None for value in (args.speed, args.angle, args.gravity)):
            raise PipelineError(
                "--speed, --angle, and --gravity apply only to projectile models"
            )
        if model == "projectile" and any(
                value is not None for value in (args.amplitude, args.frequency)):
            raise PipelineError(
                "--amplitude and --frequency apply only to harmonic oscillators"
            )
        manifest = create_preview(
            args.output,
            args.speed if args.speed is not None else settings.get("speed_m_s", 20.0),
            args.angle if args.angle is not None else settings.get("angle_degrees", 45.0),
            args.gravity if args.gravity is not None else settings.get("gravity_m_s2", 9.81),
            settings.get("title"),
            model,
            args.amplitude if args.amplitude is not None else settings.get("amplitude_m", 1.0),
            args.frequency if args.frequency is not None else settings.get("frequency_hz", 0.5),
            lesson_handoff,
        )
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(2, f"[projectile-video] {error}\n")
    print(json.dumps({
        "status": manifest["status"],
        "video": manifest["video"],
        "manifest": str(Path(manifest["video"]).with_suffix(".manifest.json")),
        "frames": FRAME_COUNT,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
