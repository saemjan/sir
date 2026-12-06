from contextlib import redirect_stderr
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.lesson_pipeline import ROOT
from tools.lesson_preview_adapter import (
    MAX_HANDOFF_BYTES,
    adapt_lesson_scene_handoff,
    load_lesson_scene_handoff,
)
from tools.lesson_request import compile_request
from tools.lesson_scene_handoff import build_lesson_scene_handoff
from tools.projectile_video import (
    PipelineError,
    _preview_phase_labels,
    create_preview,
    main as projectile_video_main,
)
from tools.work_time_matrix import build_work_time_matrix


SAMPLE = ROOT / "examples" / "lesson_requests" / "projectile-motion.json"


class LessonPreviewAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        directory = Path(self.temp.name)
        compile_request(SAMPLE, directory / "lesson.csv")
        manifest = json.loads(
            (directory / "lesson.manifest.json").read_text(encoding="utf-8"))
        matrix = build_work_time_matrix(manifest, render_requested=False)
        self.handoff = build_lesson_scene_handoff(manifest, matrix)

    def tearDown(self):
        self.temp.cleanup()

    def test_maps_beats_to_bounded_contiguous_preview_phases(self):
        adapter = adapt_lesson_scene_handoff(self.handoff)
        self.assertEqual(adapter["request_sha256"],
                         self.handoff["request_sha256"])
        self.assertEqual(adapter["source_handoff_sha256"],
                         self.handoff["receipt_sha256"])
        self.assertEqual(len(adapter["phase_labels"]), 16)
        self.assertEqual(
            [phase["label"] for phase in adapter["phases"]],
            [beat["beat_type"].upper() for beat in self.handoff["beats"]],
        )
        self.assertEqual(
            [(phase["lesson_start_ms"], phase["lesson_end_ms"])
             for phase in adapter["phases"]],
            [(beat["presentation_start_ms"], beat["presentation_end_ms"])
             for beat in self.handoff["beats"]],
        )
        self.assertEqual(sum(
            phase["phase_slots"] for phase in adapter["phases"]), 16)
        self.assertTrue(all(
            phase["phase_slots"] >= 1 for phase in adapter["phases"]))

        next_frame = 0
        for phase in adapter["phases"]:
            self.assertEqual(phase["first_frame"], next_frame)
            self.assertGreaterEqual(phase["last_frame"], phase["first_frame"])
            next_frame = phase["last_frame"] + 1
        self.assertEqual(next_frame, adapter["preview"]["frame_count"])

        labels = _preview_phase_labels({"beats": ["LISP"]}, adapter)
        self.assertEqual(labels.split("|"), adapter["phase_labels"])
        self.assertEqual(adapter["narration"], "not_consumed")
        canonical = dict(adapter)
        digest = canonical.pop("receipt_sha256")
        encoded = json.dumps(
            canonical, ensure_ascii=False, allow_nan=False, sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), digest)

    def test_rejects_modified_handoff(self):
        modified = json.loads(json.dumps(self.handoff))
        modified["beats"][0]["beat_type"] = "law"
        with self.assertRaisesRegex(ValueError, "receipt is invalid"):
            adapt_lesson_scene_handoff(modified)

    def test_handoff_loader_rejects_oversize_and_duplicate_fields(self):
        path = Path(self.temp.name) / "handoff.json"
        path.write_bytes(b" " * (MAX_HANDOFF_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "must not exceed"):
            load_lesson_scene_handoff(path)
        path.write_text(
            '{"schema_version":1,"schema_version":1}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate handoff field"):
            load_lesson_scene_handoff(path)

    def test_native_preview_rejects_conflicting_projectile_parameters(self):
        with self.assertRaisesRegex(PipelineError, "must match"):
            create_preview(
                Path(self.temp.name) / "preview.mp4",
                speed=21.0,
                angle=45.0,
                gravity=9.81,
                lesson_handoff=self.handoff,
            )

    def test_cli_consumes_handoff_before_reporting_missing_native_tools(self):
        handoff_path = Path(self.temp.name) / "lesson_scene_handoff.json"
        handoff_path.write_text(
            json.dumps(self.handoff), encoding="utf-8")
        error_output = io.StringIO()
        with patch(
                "tools.projectile_video._require_tools",
                side_effect=PipelineError("native tools unavailable")), \
                redirect_stderr(error_output), \
                self.assertRaises(SystemExit) as raised:
            projectile_video_main([
                "--lesson-handoff", str(handoff_path),
                "--output", str(Path(self.temp.name) / "preview.mp4"),
            ])
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("native tools unavailable", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()
