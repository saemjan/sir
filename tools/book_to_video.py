#!/usr/bin/env python3
"""Create a cited, review-first video authoring pack from selected book sections."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.engine_paths import LISP_PLANNER, RUST_BINARY, RUST_MANIFEST

ASSET_ROOT = ROOT / "outputs" / "lesson_assets"
CSV_FIELDS = [
    "video_id", "concept_type", "header_title", "tagline", "question_text",
    "option_a", "option_b", "option_c", "option_d", "correct_answer",
    "equations_json", "visual_data_json", "audio_script", "orientation",
    "beats_json", "target_duration_sec", "style_profile", "audience",
    "language",
]
LESSON_KINDS = {"concept", "derivation", "worked_example"}


def safe_slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48]
    return slug or "lesson"


def _lesson_id(topic: str, source_hash: str) -> str:
    suffix = hashlib.sha256(f"{topic}\0{source_hash}".encode()).hexdigest()[:10]
    return f"{safe_slug(topic)}-{suffix}"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def symbolic_plan(kind: str) -> dict:
    executable = shutil.which("sbcl")
    if not executable:
        raise RuntimeError(
            "SBCL is required for the Lisp lesson planner; install SBCL")
    result = subprocess.run(
        [executable, "--script", str(LISP_PLANNER), kind],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode:
        raise RuntimeError(f"Lisp planner failed:\n{result.stderr[-2000:]}")
    try:
        plan = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Lisp planner returned invalid JSON") from exc
    if plan.get("planner") != "symbolic-lisp" or not isinstance(
            plan.get("beats"), list) or not plan["beats"]:
        raise RuntimeError("Lisp planner output failed its schema")
    return plan


def source_map_svg(title: str, pages: list[int]) -> str:
    cargo = shutil.which("cargo")
    if not cargo:
        raise RuntimeError(
            "Cargo is required for Rust graphics; install Rust and Cargo")
    result = subprocess.run(
        [cargo, "build", "--release", "--manifest-path", str(RUST_MANIFEST)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if result.returncode:
        raise RuntimeError(f"Rust graphic build failed:\n{result.stderr[-3000:]}")
    rendered = subprocess.run(
        [str(RUST_BINARY), title, ",".join(map(str, pages))],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if rendered.returncode:
        raise RuntimeError(f"Rust graphic failed:\n{rendered.stderr[-2000:]}")
    if not rendered.stdout.lstrip().startswith("<svg"):
        raise RuntimeError("Rust graphic did not return an SVG document")
    return rendered.stdout


def render_native_preview(title: str, plan: dict, script: str,
                          output_dir: Path, *, voice: str = "en",
                          speed: int = 175) -> dict:
    if not title.isascii() or not 1 <= len(title) <= 40:
        raise ValueError("renderer title must contain 1 to 40 ASCII characters")
    phases = plan["beats"]
    if not 1 <= len(phases) <= 16:
        raise ValueError("renderer requires 1 to 16 planned lesson beats")

    from tools.avi_package import package_avi
    from tools.native_narration import synthesize

    output_dir.mkdir(parents=True, exist_ok=True)
    narration_path = output_dir / "narration.wav"
    narration_receipt = synthesize(
        script, narration_path, voice=voice, speed=speed)
    preview_path = output_dir / "lesson.avi"
    with tempfile.TemporaryDirectory(
            prefix="qcos-book-render-", dir=output_dir) as temporary:
        temp_dir = Path(temporary)
        scene_path = temp_dir / "scene.qcs1"
        raw_path = temp_dir / "frames.rgb"
        scene_path.write_bytes(struct.pack(
            "<4s6I", b"QCS1", 480, 270, 12, 10_000, 120, 0,
        ))
        result = subprocess.run(
            [
                str(RUST_BINARY), "--raw", str(scene_path), str(raw_path),
                title, "UNREVIEWED PREVIEW",
                "|".join(f"SECTION_{index:02}"
                         for index in range(1, len(phases) + 1)),
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if result.returncode:
            raise RuntimeError(
                f"Rust renderer failed:\n{result.stderr[-3000:]}")
        if not raw_path.is_file():
            raise RuntimeError("Rust renderer produced no raw RGB frames")
        render_receipt = package_avi(
            raw_path, narration_path, preview_path,
            width=480, height=270, fps=12, duration_seconds=10,
        )
    return {
        "state": "unreviewed_preview",
        "video": preview_path.name,
        "narration": narration_path.name,
        "narration_receipt": narration_receipt,
        "render_receipt": render_receipt,
        "notice": (
            "Draft-only 10-second preview. Source claims, rights, "
            "calculations, and human approval remain unverified."
        ),
    }


def _beats(plan: dict, duration: float) -> list[dict]:
    names = plan["beats"]
    return [
        {"time": round(duration * index / len(names), 2), "focus": name}
        for index, name in enumerate(names)
    ]


def create_pack(book: Path, topic: str, pages: str | None, kind: str,
                duration: float, output_dir: Path,
                script_file: Path | None = None,
                projectile: tuple[float, float, float, float] | None = None,
                render: bool = False, rights_confirmed: bool = False,
                voice: str = "en", speed: int = 175) -> Path:
    from tools.ingest_book import extract_book
    from tools.ingest_pdf import write_extraction
    from tools.math_sidecar import calculate

    if kind not in LESSON_KINDS:
        raise ValueError(f"kind must be one of {sorted(LESSON_KINDS)}")
    if not topic.strip():
        raise ValueError("topic must not be empty")
    if duration < 4 or duration > 600:
        raise ValueError("duration must be between 4 and 600 seconds")
    if render and not rights_confirmed:
        raise ValueError(
            "book preview rendering requires --rights-confirmed; the output "
            "remains unreviewed and this flag is not a rights determination")
    if render and script_file is None:
        raise ValueError("book preview rendering requires an authored --script-file")
    extraction = extract_book(book, pages)
    plan = symbolic_plan(kind)
    lesson_id = _lesson_id(topic, extraction["source"]["sha256"])
    output_dir.mkdir(parents=True, exist_ok=True)
    write_extraction(extraction, output_dir)

    math_check = None
    equations = []
    if projectile:
        v0, angle, gravity, time_seconds = projectile
        math_check = calculate(v0, angle, gravity, time_seconds)
        equations.append("y(t) = v_0 sin(theta) t - (1/2) g t^2")
        plan["math_check"] = {
            "inputs": {
                "v0_m_per_s": v0,
                "angle_degrees": angle,
                "gravity_m_per_s2": gravity,
                "time_seconds": time_seconds,
            },
            "result_height_m": math_check["value"],
            "fortran_status": math_check["fortran"],
        }

    ASSET_ROOT.mkdir(parents=True, exist_ok=True)
    asset_path = ASSET_ROOT / f"{lesson_id}.svg"
    svg = source_map_svg(extraction["source"]["filename"],
                         extraction["selection"])
    asset_path.write_text(svg, encoding="utf-8")
    asset_ref = asset_path.relative_to(ROOT).as_posix()

    script = ""
    if script_file:
        script = script_file.read_text(encoding="utf-8").strip()
    row = {
        "video_id": lesson_id,
        "concept_type": "GENERIC",
        "header_title": topic,
        "tagline": ", ".join(
            f"Source {page}" for page in extraction["selection"]),
        "question_text": "",
        "option_a": "",
        "option_b": "",
        "option_c": "",
        "option_d": "",
        "correct_answer": "",
        "equations_json": json.dumps(equations, ensure_ascii=False),
        "visual_data_json": json.dumps(
            [{"type": "svg", "asset": asset_ref}], ensure_ascii=False),
        "audio_script": script,
        "orientation": "vertical",
        "beats_json": json.dumps(_beats(plan, duration), ensure_ascii=False),
        "target_duration_sec": str(duration),
        "language": "en",
    }
    csv_path = output_dir / "content.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerow(row)
    (output_dir / "lesson_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if render:
        preview = render_native_preview(
            topic, plan, script, output_dir, voice=voice, speed=speed)
        preview["source_sha256"] = extraction["source"]["sha256"]
        preview["rights_confirmed"] = True
        (output_dir / "preview_receipt.json").write_text(
            json.dumps(preview, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"[book] wrote unreviewed preview: {output_dir / preview['video']}")
    print(f"[book] authoring pack: {output_dir}")
    print(f"[book] CSV for the existing batch runner: {csv_path}")
    if not script:
        print("[book] narration is intentionally blank: review the page notes, "
              "write/fact-check narration in content.csv, then render")
    if math_check and math_check["fortran"] != "verified":
        print("[book] Fortran compiler unavailable; used the Python reference",
              file=sys.stderr)
    return csv_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("book", type=Path,
                        help="local PDF, EPUB, TXT, or Markdown book")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--pages", help="1-based page/chapter/section ranges")
    parser.add_argument("--kind", choices=sorted(LESSON_KINDS), default="concept")
    parser.add_argument("--duration", type=float, default=30)
    parser.add_argument("--script-file", type=Path)
    parser.add_argument(
        "--render", action="store_true",
        help="create a local, unreviewed 10-second AVI preview",
    )
    parser.add_argument(
        "--rights-confirmed", action="store_true",
        help="attest that you are authorized to render the selected source",
    )
    parser.add_argument("--voice", default="en",
                        help="local eSpeak voice identifier (default: en)")
    parser.add_argument("--speed", type=int, default=175,
                        help="local narration speed, 80-450 words/minute")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--projectile", nargs=4, type=float, metavar=("V0", "ANGLE", "G", "TIME"),
        help="include a Fortran-witnessed projectile calculation",
    )
    args = parser.parse_args(argv)
    try:
        lesson_id = _lesson_id(args.topic, _file_sha256(args.book))
    except OSError as exc:
        print(f"[book] {exc}", file=sys.stderr)
        return 2
    output_dir = args.output or ROOT / "outputs" / "lessons" / (
        lesson_id)
    try:
        create_pack(args.book, args.topic, args.pages, args.kind, args.duration,
                    output_dir, args.script_file,
                    tuple(args.projectile) if args.projectile else None,
                    render=args.render,
                    rights_confirmed=args.rights_confirmed,
                    voice=args.voice, speed=args.speed)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"[book] {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
