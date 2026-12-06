#!/usr/bin/env python3
"""Run a QCOS lesson request through validation, rendering, and review packaging."""
from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import generate_audio
from tools.lesson_request import (
    _load_request,
    _validate_request,
    compile_request,
    is_unreviewed_original_draft,
)
from tools.work_time_matrix import (
    allocate_timeline,
    build_work_time_matrix,
    duration_milliseconds,
)
from tools.unified_space_time_matrix import build_unified_space_time_matrix
from tools.source_evidence import build_source_evidence
from tools.claim_verification import build_claim_verification
from tools.atsw_matrix import build_atsw_matrix
from tools.projectile_witness import build_projectile_witness
from tools.lesson_scene_handoff import build_lesson_scene_handoff


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _timestamp(millis: int) -> str:
    millis = max(0, millis)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def write_captions(manifest: dict, path: Path, duration: float) -> None:
    segments = manifest["segments"]
    timeline = allocate_timeline(
        segments, duration_milliseconds(duration))
    cues = []
    for index, (segment, beat) in enumerate(
            zip(segments, timeline), start=1):
        text = segment["narration"].strip()
        cues.append(
            f"{index}\n{_timestamp(beat['start_ms'])} --> "
            f"{_timestamp(beat['end_ms'])}\n{text}\n"
        )
    path.write_text("\n".join(cues), encoding="utf-8")


def write_review_html(manifest: dict, path: Path,
                      work_time_matrix: dict | None = None,
                      unified_matrix: dict | None = None,
                      source_evidence: dict | None = None,
                      claim_verification: dict | None = None,
                      atsw_matrix: dict | None = None,
                      projectile_witness: dict | None = None,
                      scene_handoff: dict | None = None) -> None:
    source_by_id = {source["id"]: source for source in manifest["sources"]}
    parts = [
        "<!doctype html><html lang=\""
        + html.escape(manifest["language"], quote=True)
        + "\"><meta charset=\"utf-8\">",
        f"<title>{html.escape(manifest['title'])} — QCOS review</title>",
        "<style>body{font:16px/1.55 system-ui;max-width:900px;margin:3rem auto;"
        "padding:0 1rem;color:#17212b}section{border-top:1px solid #ccd5dc;"
        "padding:1rem 0}code{overflow-wrap:anywhere}</style><body>",
        f"<h1>{html.escape(manifest['title'])}</h1>",
        f"<p>{html.escape(manifest['topic'])}</p>",
        f"<p><strong>Status:</strong> {html.escape(manifest['review_status'])}"
        f" · <strong>Style:</strong> {html.escape(manifest['style_profile'])}"
        f" · <strong>Duration:</strong> {manifest['target_duration_sec']:.0f}s</p>",
        "<h2>Sources and assumptions</h2><ul>",
    ]
    for source in manifest["sources"]:
        details = [
            source["title"], source["locator"],
            f"rights: {source['rights_basis']}",
        ]
        if source.get("sha256"):
            details.append(f"SHA-256: {source['sha256']}")
        details.extend(source.get("assumptions", []))
        parts.append("<li>" + "<br>".join(
            html.escape(item) for item in details) + "</li>")
    parts.append("</ul><h2>Model equations</h2><ul>")
    for equation in manifest.get("equations", []):
        parts.append(f"<li><code>{html.escape(equation)}</code></li>")
    parts.append("</ul>")
    if work_time_matrix is not None:
        parts.append("<h2>Work-time matrix (planning only)</h2>")
        parts.append(
            "<p>Lesson timing is estimated from narration word weights. "
            "Scheduled stages are not engine receipts or approval.</p>"
        )
        parts.append(
            "<table><thead><tr><th>Stage</th><th>Engine</th><th>Status</th>"
            "<th>Scope</th></tr></thead><tbody>"
        )
        for stage in work_time_matrix["stages"]:
            parts.append(
                "<tr><td>" + html.escape(stage["id"]) + "</td><td>"
                + html.escape(stage["engine"]) + "</td><td>"
                + html.escape(stage["state"]) + "</td><td>"
                + html.escape(stage["scope"]) + "</td></tr>"
            )
        parts.append("</tbody></table><h3>Lesson timeline</h3>")
        parts.append(
            "<table><thead><tr><th>Start</th><th>End</th><th>Beat</th>"
            "<th>Visual</th></tr></thead><tbody>"
        )
        for beat in work_time_matrix["timeline"]:
            parts.append(
                "<tr><td>" + f"{beat['start_ms'] / 1000:.3f}s</td><td>"
                + f"{beat['end_ms'] / 1000:.3f}s</td><td>"
                + html.escape(beat["beat_type"] or "")
                + "</td><td>" + html.escape(beat["visual_focus"] or "")
                + "</td></tr>"
            )
        parts.append("</tbody></table>")
    if unified_matrix is not None:
        parts.append(
            "<h2>Unified space-time matrix (planning only)</h2>"
            "<p>This is a presentation path, not a physical worldline. "
            "Physical time is unmodeled, imaginary time is symbolic, and "
            "algebra states are illustrative. "
            "<a href=\"unified_space_time_matrix.json\">Open the matrix</a> "
            f"({unified_matrix['dimension_count']} axes).</p>"
        )
    if source_evidence is not None:
        parts.append(
            "<h2>Source-page evidence receipt (draft only)</h2>"
            "<p>Source identity and extracted page text are recorded here, "
            "but claim meaning, quote accuracy, reuse rights, and approval "
            "are not established.</p>"
            "<table><thead><tr><th>Source</th><th>State</th>"
            "<th>Attached pages</th></tr></thead><tbody>"
        )
        for source in source_evidence["sources"]:
            page_count = len(source["pages"])
            parts.append(
                "<tr><td>" + html.escape(source["title"]) + "</td><td>"
                + html.escape(source["state"]) + "</td><td>"
                + str(page_count) + "</td></tr>"
            )
        parts.append(
            "</tbody></table>"
            "<p><a href=\"source_evidence.json\">Open evidence receipt</a></p>"
        )
    if claim_verification is not None:
        parts.append(
            "<h2>Claim verification (pending only)</h2>"
            "<p>These narration segments are not parsed or verified claims. "
            "Every verdict remains PENDING until evidence mapping and human "
            "review; this receipt cannot promote a claim.</p>"
            "<table><thead><tr><th>Segment</th><th>Verdict</th>"
            "<th>Open requirements</th></tr></thead><tbody>"
        )
        for claim in claim_verification["claims"]:
            parts.append(
                "<tr><td>" + html.escape(claim["id"]) + "</td><td>"
                + html.escape(claim["verdict"]) + "</td><td>"
                + html.escape(", ".join(claim["reasons"])) + "</td></tr>"
            )
        parts.append(
            "</tbody></table>"
            "<p><a href=\"claim_verification.json\">Open claim receipt</a></p>"
        )
    if atsw_matrix is not None:
        parts.append(
            "<h2>ATSW projection (planning only)</h2>"
            "<p>This maps workflow actions, presentation time, scene space, "
            "and the lesson presentation path. It is not a physical action, "
            "field volume, observer worldline, or conservation witness. "
            "<a href=\"atsw_matrix.json\">Open ATSW projection</a></p>"
        )
    if projectile_witness is not None:
        parts.append(
            "<h2>Exact projectile model witness (limited)</h2>"
            "<p>This checks exact symbolic model identities and records the "
            "60-sample physical-time to 120-frame illustrative-animation "
            "contract. It does not evaluate trigonometry numerically or "
            "compare rendered frames. SI units are assumed, not validated; "
            "narration, source accuracy, physical assumptions, and claim "
            "approval remain unverified. "
            "<a href=\"projectile_witness.json\">Open exact witness</a></p>"
        )
    if scene_handoff is not None:
        parts.append(
            "<h2>Versioned lesson-to-scene handoff (planning only)</h2>"
            "<p>This binds authored beat timing and visual definitions. The "
            "optional native preview adapter consumes beat labels only; "
            "QCS1 scene geometry remains physics-generated, and narration "
            "audio is not consumed. "
            "<a href=\"lesson_scene_handoff.json\">Open handoff</a></p>"
        )
    parts.append("<h2>Narration and evidence map</h2>")
    for index, segment in enumerate(manifest["segments"], start=1):
        cited = [source_by_id[source_id]["title"]
                 for source_id in segment["source_ids"]]
        parts.extend([
            "<section>",
            f"<h3>{index}. {html.escape(segment['beat_type'])} — "
            f"{html.escape(segment['focus'])}</h3>",
            f"<p>{html.escape(segment['narration'])}</p>",
            "<p><strong>Evidence:</strong> "
            + ", ".join(html.escape(name) for name in cited) + "</p>",
            "</section>",
        ])
    parts.append("</body></html>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_lesson_memory(manifest: dict, path: Path) -> None:
    memory = {
        "schema_version": 1,
        "kind": "lesson-authoring-memory",
        "authority": "draft_only",
        "use_policy": (
            "Context for follow-up authoring only; source evidence and human "
            "review remain authoritative."
        ),
        "video_id": manifest["video_id"],
        "title": manifest["title"],
        "topic": manifest["topic"],
        "question": manifest["question"],
        "request_sha256": manifest["request_sha256"],
        "sources": [
            {
                key: source[key]
                for key in ("id", "title", "locator", "rights_basis", "sha256")
                if key in source
            }
            for source in manifest["sources"]
        ],
        "equations": manifest.get("equations", []),
        "segments": [
            {
                "id": segment["id"],
                "beat_type": segment["beat_type"],
                "narration": segment["narration"],
                "source_ids": segment["source_ids"],
                "visual_focus": segment["focus"],
            }
            for segment in manifest["segments"]
        ],
        "known_gaps": [
            "This authoring memory is not independent evidence or approval.",
            "Confirm source-page locators and rights before production or release.",
            "The media has not been rendered or reviewed.",
        ],
    }
    path.write_text(
        json.dumps(memory, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def render_requirements(external_preview: bool = False) -> list[str]:
    missing = []
    modules = (
        ("PIL", "gtts", "imageio_ffmpeg") if external_preview
        else ("manim", "TTS")
    )
    for module in modules:
        if importlib.util.find_spec(module) is None:
            missing.append(f"Python package {module}")
    if not external_preview and not generate_audio.SPEAKER_WAV.is_file():
        missing.append(f"voice reference {generate_audio.SPEAKER_WAV}")
    if not external_preview:
        for executable in ("ffmpeg", "ffprobe"):
            if shutil.which(executable) is None:
                missing.append(f"executable {executable}")
    return missing


def register_review_artifacts(record: dict, output_dir: Path,
                              csv_path: Path, manifest_path: Path,
                              memory_path: Path,
                              work_time_matrix_path: Path,
                              unified_matrix_path: Path,
                              source_evidence_path: Path,
                              claim_verification_path: Path,
                              atsw_matrix_path: Path,
                              scene_handoff_path: Path,
                              projectile_witness_path: Path | None = None) -> None:
    record["artifacts"].update({
        "csv": {"path": csv_path.name, "sha256": _sha256(csv_path)},
        "manifest": {
            "path": manifest_path.name,
            "sha256": _sha256(manifest_path),
        },
        "memory": {
            "path": memory_path.name,
            "sha256": _sha256(memory_path),
        },
        "work_time_matrix": {
            "path": work_time_matrix_path.name,
            "sha256": _sha256(work_time_matrix_path),
        },
        "unified_space_time_matrix": {
            "path": unified_matrix_path.name,
            "sha256": _sha256(unified_matrix_path),
        },
        "source_evidence": {
            "path": source_evidence_path.name,
            "sha256": _sha256(source_evidence_path),
        },
        "claim_verification": {
            "path": claim_verification_path.name,
            "sha256": _sha256(claim_verification_path),
        },
        "atsw_matrix": {
            "path": atsw_matrix_path.name,
            "sha256": _sha256(atsw_matrix_path),
        },
        "lesson_scene_handoff": {
            "path": scene_handoff_path.name,
            "sha256": _sha256(scene_handoff_path),
        },
        "captions": {
            "path": "captions.srt",
            "sha256": _sha256(output_dir / "captions.srt"),
            "timing": "segment-level estimate; scaled to measured audio when rendered",
        },
        "review": {
            "path": "review.html",
            "sha256": _sha256(output_dir / "review.html"),
        },
    })
    if projectile_witness_path is not None:
        record["artifacts"]["projectile_witness"] = {
            "path": projectile_witness_path.name,
            "sha256": _sha256(projectile_witness_path),
        }


def _run(command: list[str], env: dict[str, str], label: str) -> subprocess.CompletedProcess:
    print(f"[lesson-pipeline] {label}: {' '.join(command)}", flush=True)
    result = subprocess.run(command, cwd=ROOT, env=env, text=True,
                            capture_output=True)
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr,
              end="" if result.stderr.endswith("\n") else "\n")
    if result.returncode:
        raise RuntimeError(f"{label} failed with exit code {result.returncode}")
    return result


def run_pipeline(request_path: Path, output_dir: Path, *, render: bool,
                 production: bool, rights_confirmed: bool,
                 external_preview: bool = False,
                 rtm_resolution: dict | None = None) -> int:
    output_dir = output_dir.resolve()
    if output_dir == ROOT or ROOT not in output_dir.parents:
        raise ValueError("output directory must be inside the repository")
    request, _ = _load_request(request_path)
    metadata, sources, _ = _validate_request(request)
    if (render and not rights_confirmed
            and (external_preview or
                 not is_unreviewed_original_draft(metadata, sources))):
        raise ValueError(
            "rendering this request requires --rights-confirmed; only draft "
            "requests using original_derivation/reference_only sources "
            "without attached source files can render without it")
    if production and external_preview:
        raise ValueError(
            "the external renderer is preview-only; use the Manim renderer "
            "for reviewed production renders")
    if production and (
            metadata["review_status"] != "reviewed"
            or metadata["rights"]["status"] != "authorized"):
        raise ValueError(
            "production rendering requires reviewed content and "
            "rights.status='authorized'")
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "lesson.csv"
    compile_request(request_path, csv_path)
    manifest_path = csv_path.with_suffix(".manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_evidence = build_source_evidence(manifest)
    source_evidence_path = output_dir / "source_evidence.json"
    source_evidence_path.write_text(
        json.dumps(source_evidence, ensure_ascii=False, indent=2,
                   allow_nan=False) + "\n",
        encoding="utf-8",
    )
    claim_verification = build_claim_verification(manifest, source_evidence)
    claim_verification_path = output_dir / "claim_verification.json"
    claim_verification_path.write_text(
        json.dumps(claim_verification, ensure_ascii=False, indent=2,
                   allow_nan=False) + "\n",
        encoding="utf-8",
    )
    projectile_witness = build_projectile_witness(manifest)
    work_time_matrix = build_work_time_matrix(
        manifest, render_requested=render, rtm_resolution=rtm_resolution,
        source_evidence=source_evidence,
        claim_verification=claim_verification,
        projectile_witness=projectile_witness)
    work_time_matrix_path = output_dir / "work_time_matrix.json"
    work_time_matrix_path.write_text(
        json.dumps(work_time_matrix, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    unified_matrix = build_unified_space_time_matrix(
        manifest, work_time_matrix)
    unified_matrix_path = output_dir / "unified_space_time_matrix.json"
    unified_matrix_path.write_text(
        json.dumps(
            unified_matrix, ensure_ascii=False, indent=2, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    atsw_matrix = build_atsw_matrix(manifest, work_time_matrix, unified_matrix)
    atsw_matrix_path = output_dir / "atsw_matrix.json"
    atsw_matrix_path.write_text(
        json.dumps(atsw_matrix, ensure_ascii=False, indent=2, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    scene_handoff = build_lesson_scene_handoff(manifest, work_time_matrix)
    scene_handoff_path = output_dir / "lesson_scene_handoff.json"
    scene_handoff_path.write_text(
        json.dumps(scene_handoff, ensure_ascii=False, indent=2, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    projectile_witness_path = None
    if projectile_witness is not None:
        projectile_witness_path = output_dir / "projectile_witness.json"
        projectile_witness_path.write_text(
            json.dumps(
                projectile_witness, ensure_ascii=False, indent=2,
                allow_nan=False,
            ) + "\n",
            encoding="utf-8",
        )
    topic_resolution_path = None
    if rtm_resolution is not None:
        topic_resolution_path = output_dir / "topic_resolution.json"
        topic_resolution_path.write_text(
            json.dumps(
                rtm_resolution, ensure_ascii=False, indent=2, allow_nan=False)
            + "\n",
            encoding="utf-8",
        )
    write_review_html(
        manifest, output_dir / "review.html", work_time_matrix, unified_matrix,
        source_evidence, claim_verification, atsw_matrix,
        projectile_witness, scene_handoff)
    memory_path = output_dir / "lesson_memory.json"
    write_lesson_memory(manifest, memory_path)
    write_captions(manifest, output_dir / "captions.srt",
                   manifest["target_duration_sec"])

    record = {
        "schema_version": 1,
        "request": Path(request_path).resolve().relative_to(ROOT).as_posix(),
        "request_sha256": manifest["request_sha256"],
        "video_id": manifest["video_id"],
        "state": "validated",
        "render_mode": (
            "external_preview" if external_preview else
            "production" if production else "draft"
        ) if render else "validate_only",
        "rights_confirmed": rights_confirmed if render else False,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "artifacts": {},
    }
    register_review_artifacts(
        record, output_dir, csv_path, manifest_path, memory_path,
        work_time_matrix_path, unified_matrix_path, source_evidence_path,
        claim_verification_path, atsw_matrix_path, scene_handoff_path,
        projectile_witness_path)
    if topic_resolution_path is not None:
        record["artifacts"]["topic_resolution"] = {
            "path": topic_resolution_path.name,
            "sha256": _sha256(topic_resolution_path),
        }
    record_path = output_dir / "pipeline.json"
    record_path.write_text(json.dumps(record, indent=2) + "\n",
                           encoding="utf-8")

    if render:
        missing = render_requirements(external_preview)
        if missing:
            record.update(
                state="blocked",
                error="render prerequisites are unavailable",
                missing_requirements=missing,
                completed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
            record_path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print("[lesson-pipeline] blocked: " + "; ".join(missing),
                  file=sys.stderr)
            return 2
        if external_preview and any(
                item.get("type") != "projectile_motion"
                for item in manifest.get("visuals", [])):
            record.update(
                state="blocked",
                error="external preview currently implements projectile_motion visuals only",
                completed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
            record_path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print("[lesson-pipeline] blocked: external preview only supports "
                  "projectile_motion visuals", file=sys.stderr)
            return 2
        record["state"] = "rendering"
        record_path.write_text(json.dumps(record, indent=2) + "\n",
                               encoding="utf-8")
        ledger_path = output_dir / f"render_ledger-{time.time_ns()}.jsonl"
        render_env = dict(os.environ, SAEM_LEDGER_PATH=str(ledger_path))
        try:
            _run([sys.executable, "tools/build.py", "cli"], render_env,
                 "build current core")
            if external_preview:
                validation_command = [
                    sys.executable, "batch_runner.py", "--csv", str(csv_path),
                    "--only", manifest["video_id"], "--dry-run",
                    "--require-schema", "--require-oracle", "--require-core",
                    "--require-routes", "--require-novelty",
                ]
                _run(validation_command, render_env,
                     "current-core and content gates")
                from tools.external_lesson_preview import render_external_preview

                external_receipt = render_external_preview(manifest, output_dir)
                record.update(state="review-ready",
                              render_receipt=external_receipt)
                record["artifacts"]["video"] = {
                    "path": external_receipt["video"],
                    "sha256": external_receipt["video_sha256"],
                    "bytes": external_receipt["video_bytes"],
                    "backend": external_receipt["backend"],
                }
                captions_path = output_dir / "captions.srt"
                record["artifacts"]["captions"].update({
                    "sha256": _sha256(captions_path),
                    "timing": external_receipt["captions"],
                })
                record["artifacts"]["render_ledger"] = {
                    "path": ledger_path.name,
                    "sha256": _sha256(ledger_path),
                }
                record["completed_at"] = time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                record_path.write_text(
                    json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                print(f"[lesson-pipeline] review-ready: {output_dir}")
                return 0
            command = [
                sys.executable, "batch_runner.py", "--csv", str(csv_path),
                "--only", manifest["video_id"], "--retries", "0",
                "--require-schema", "--require-oracle", "--require-core",
                "--require-routes", "--require-qa", "--require-novelty",
            ]
            if not production:
                command.append("--draft")
            _run(command, render_env, "audio, render, stitch, and QA")
        except RuntimeError as exc:
            record.update(state="failed", error=str(exc))
            if ledger_path.is_file():
                record["artifacts"]["render_ledger"] = {
                    "path": ledger_path.name,
                    "sha256": _sha256(ledger_path),
                }
            record_path.write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8")
            return 1

        entries = []
        if ledger_path.is_file():
            for line in ledger_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    entries.append(json.loads(line))
        matching = [entry for entry in entries
                    if entry.get("video_id") == manifest["video_id"]]
        if not matching or matching[-1].get("status") != "ok":
            record.update(state="failed",
                          error="render completed without a successful ledger receipt")
            if ledger_path.is_file():
                record["artifacts"]["render_ledger"] = {
                    "path": ledger_path.name,
                    "sha256": _sha256(ledger_path),
                }
            record_path.write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8")
            return 1

        receipt = matching[-1]
        video_path = Path(receipt.get("output_file", ""))
        if not video_path.is_file() or video_path.stat().st_size < 1024:
            record.update(state="failed",
                          error="successful render receipt has no valid video file")
            record_path.write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8")
            return 1
        packaged_video = output_dir / f"{manifest['video_id']}.mp4"
        shutil.copyfile(video_path, packaged_video)
        actual_duration = float(receipt.get("duration_sec") or
                                manifest["target_duration_sec"])
        write_captions(manifest, output_dir / "captions.srt", actual_duration)
        record.update(state="review-ready", render_receipt=receipt)
        record["artifacts"]["render_ledger"] = {
            "path": ledger_path.name,
            "sha256": _sha256(ledger_path),
        }
        record["artifacts"]["video"] = {
            "path": packaged_video.name,
            "sha256": _sha256(packaged_video),
            "bytes": packaged_video.stat().st_size,
        }

    record["completed_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    record_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[lesson-pipeline] {record['state']}: {output_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--render", action="store_true",
                        help="render a draft, add audio, and run video QA")
    parser.add_argument(
        "--external-preview", action="store_true",
        help="use Pillow, gTTS (sends narration to Google), and bundled FFmpeg "
             "for a non-production draft video")
    parser.add_argument("--production", action="store_true",
                        help="render at production resolution; requires reviewed content")
    parser.add_argument("--rights-confirmed", action="store_true",
                        help="attest that sources and scripts are authorized; "
                        "not needed for original-derivation drafts")
    args = parser.parse_args(argv)
    if args.external_preview and args.production:
        parser.error("--external-preview cannot be used for production")
    if args.production and not args.render:
        parser.error("--production requires --render")
    if args.production and not args.rights_confirmed:
        parser.error("--production requires --rights-confirmed")
    try:
        request_path = args.request
        if not request_path.is_absolute():
            request_path = ROOT / request_path
        if args.output_dir:
            output_dir = args.output_dir
            if not output_dir.is_absolute():
                output_dir = ROOT / output_dir
        else:
            from tools.lesson_request import _load_request
            from tools.lesson_request import _validate_request
            request, _ = _load_request(request_path)
            metadata, _, _ = _validate_request(request)
            output_dir = ROOT / "outputs" / "lessons" / metadata["video_id"]
        return run_pipeline(
            request_path, output_dir,
            render=args.render or args.external_preview,
            production=args.production, rights_confirmed=args.rights_confirmed,
            external_preview=args.external_preview,
        )
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"[lesson-pipeline] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
