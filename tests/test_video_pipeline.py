import argparse
import json
import tempfile
import unittest
import csv
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import batch_runner
import generate_audio
import schema_validator
from tools.batch_selection import select_rows


class VideoPipelineTests(unittest.TestCase):
    def test_render_workflow_passes_selected_lesson_renderer(self):
        workflow = (batch_runner.ROOT / ".github" / "workflows"
                    / "render_shorts.yml").read_text(encoding="utf-8")
        self.assertIn(
            "LESSON_RENDERER: ${{ needs.phase-0-bootstrap.outputs.lesson_renderer }}",
            workflow,
        )

    def test_batch_selection_filters_lectures_and_rejects_missing_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "batch.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(
                    stream, fieldnames=["video_id", "target_duration_sec"],
                )
                writer.writeheader()
                writer.writerows([
                    {"video_id": "short-one", "target_duration_sec": "45"},
                    {"video_id": "lecture-one", "target_duration_sec": "120"},
                ])

            header, lectures = select_rows(path, batch_format="lecture")
            self.assertEqual(header, ["video_id", "target_duration_sec"])
            self.assertEqual([row["video_id"] for row in lectures], ["lecture-one"])
            with self.assertRaisesRegex(ValueError, "unknown video_id"):
                select_rows(path, only="missing")
            with self.assertRaisesRegex(ValueError, "one of"):
                select_rows(path, batch_format="invalid")

    def test_empty_lecture_batch_fails_instead_of_succeeding(self):
        result = subprocess.run(
            [sys.executable, "batch_runner.py", "--format", "lecture", "--dry-run"],
            cwd=batch_runner.ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("no rows match", result.stdout)

    def test_dry_run_stops_before_audio_and_render(self):
        header, rows = schema_validator.read_rows(
            batch_runner.ROOT / "content_batch.csv")
        row = next(r for r in rows
                   if r["video_id"] == "feynman_v1_concept_energy")
        args = argparse.Namespace(
            require_routes=True, require_schema=True, require_oracle=True,
            require_core=True, dry_run=True)
        core = {"body": "same-source-id", "tree": "same-source-id",
                "mismatch": False}

        with patch.object(batch_runner.generate_audio, "synthesize") as synth, \
                patch.object(batch_runner, "render_row") as render:
            result = batch_runner.process_row(row, header, args, core)

        self.assertEqual(result["status"], "dry-run")
        self.assertEqual([g["gate"] for g in result["gates"]],
                         ["schema", "oracle", "core"])
        synth.assert_not_called()
        render.assert_not_called()

    def test_required_routes_reject_degraded_render_output(self):
        args = argparse.Namespace(
            draft=True, dry_run=False, retries=0, require_schema=True,
            require_oracle=True, require_core=True, require_qa=True,
            require_routes=True, require_novelty=True,
        )
        core = {"body": "source-id", "tree": "source-id", "mismatch": False}
        with patch.object(schema_validator, "validate_row",
                          return_value=([], [])), \
                patch.object(batch_runner, "oracle_validate",
                             return_value=(True, [])), \
                patch.object(batch_runner.generate_audio, "synthesize",
                             return_value={"duration": 120, "lufs": -16,
                                           "mastered": True}), \
                patch.object(batch_runner, "render_row",
                             return_value=(Path("silent.mp4"), {
                                 "primitive_count": 1,
                                 "failed_primitives": ["broken-visual"],
                             })), \
                patch.object(batch_runner, "stitch") as stitch:
            result = batch_runner.process_row(
                {"video_id": "degraded"}, ["video_id"], args, core)

        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["error"], "renderer-primitives")
        stitch.assert_not_called()

    def test_artifact_key_is_path_safe_and_distinguishes_ids(self):
        first = generate_audio.artifact_key("../lesson/one")
        second = generate_audio.artifact_key("../lesson/two")
        self.assertNotIn("/", first)
        self.assertNotIn("..", first)
        self.assertNotEqual(first, second)

    def test_stale_media_and_report_cannot_satisfy_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            jobs, reports, media = (root / "jobs", root / "reports",
                                    root / "media")
            row = {"video_id": "stale-output", "concept_type": "GENERIC",
                   "orientation": "vertical"}
            artifact = generate_audio.artifact_key(row["video_id"])
            media_dir = media / artifact
            stale_mp4 = media_dir / "old" / "UniversalPhysicsScene.mp4"
            stale_report = reports / f"{artifact}.json"
            stale_mp4.parent.mkdir(parents=True)
            reports.mkdir(parents=True)
            stale_mp4.write_bytes(b"old video")
            stale_report.write_text('{"old": true}', encoding="utf-8")
            args = SimpleNamespace(draft=True)

            with patch.multiple(batch_runner, JOBS=jobs, REPORTS=reports,
                                MEDIA=media), \
                    patch("batch_runner.subprocess.run",
                          return_value=SimpleNamespace(returncode=0, stderr="")):
                with self.assertRaisesRegex(RuntimeError, "produced no mp4"):
                    batch_runner.render_row(
                        row, {"voice": "voice.wav", "pad": "pad.wav",
                              "duration": 1.0}, args, "")

            self.assertFalse(stale_mp4.exists())
            self.assertFalse(stale_report.exists())

    def test_old_report_cannot_mask_missing_current_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            jobs, reports, media = (root / "jobs", root / "reports",
                                    root / "media")
            row = {"video_id": "stale-report", "concept_type": "GENERIC",
                   "orientation": "vertical"}
            artifact = generate_audio.artifact_key(row["video_id"])
            stale_report = reports / f"{artifact}.json"
            reports.mkdir(parents=True)
            stale_report.write_text('{"old": true}', encoding="utf-8")

            def render_without_report(command, **_kwargs):
                media_dir = Path(command[command.index("--media_dir") + 1])
                (media_dir / "new").mkdir(parents=True)
                (media_dir / "new" / "UniversalPhysicsScene.mp4").write_bytes(
                    b"new video")
                return SimpleNamespace(returncode=0, stderr="")

            with patch.multiple(batch_runner, JOBS=jobs, REPORTS=reports,
                                MEDIA=media), \
                    patch("batch_runner.subprocess.run",
                          side_effect=render_without_report):
                with self.assertRaisesRegex(RuntimeError,
                                            "produced no render report"):
                    batch_runner.render_row(
                        row, {"voice": "voice.wav", "pad": "pad.wav",
                              "duration": 1.0}, SimpleNamespace(draft=True), "")

            self.assertFalse(stale_report.exists())

    def test_render_returns_the_current_video_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            jobs, reports, media = (root / "jobs", root / "reports",
                                    root / "media")
            row = {"video_id": "fresh-render", "concept_type": "GENERIC",
                   "orientation": "vertical"}

            def render_with_report(command, env, **_kwargs):
                media_dir = Path(command[command.index("--media_dir") + 1])
                (media_dir / "new").mkdir(parents=True)
                output = media_dir / "new" / "UniversalPhysicsScene.mp4"
                output.write_bytes(b"fresh video")
                job = json.loads(Path(env["SAEM_JOB"]).read_text(
                    encoding="utf-8"))
                Path(job["report_path"]).write_text(
                    '{"primitive_count": 1}', encoding="utf-8")
                return SimpleNamespace(returncode=0, stderr="")

            with patch.multiple(batch_runner, JOBS=jobs, REPORTS=reports,
                                MEDIA=media), \
                    patch("batch_runner.subprocess.run",
                          side_effect=render_with_report):
                output, report = batch_runner.render_row(
                    row, {"voice": "voice.wav", "pad": "pad.wav",
                          "duration": 1.0}, SimpleNamespace(draft=True), "")

            self.assertEqual(output.read_bytes(), b"fresh video")
            self.assertEqual(report, {"primitive_count": 1})


if __name__ == "__main__":
    unittest.main()
