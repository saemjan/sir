import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.lesson_pipeline import ROOT
from tools.lesson_request import compile_request
from tools.lesson_scene_handoff import build_lesson_scene_handoff
from tools.work_time_matrix import build_work_time_matrix


SAMPLE = ROOT / "examples" / "lesson_requests" / "projectile-motion.json"


class LessonSceneHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        directory = Path(self.temp.name)
        compile_request(SAMPLE, directory / "lesson.csv")
        self.manifest = json.loads(
            (directory / "lesson.manifest.json").read_text(encoding="utf-8"))
        self.matrix = build_work_time_matrix(
            self.manifest, render_requested=False)

    def tearDown(self):
        self.temp.cleanup()

    def test_handoff_binds_authored_beats_and_visuals_without_narration(self):
        handoff = build_lesson_scene_handoff(self.manifest, self.matrix)
        digest = handoff.pop("receipt_sha256")
        canonical = json.dumps(
            handoff, ensure_ascii=False, allow_nan=False, sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), digest)
        self.assertEqual(len(handoff["beats"]), len(self.manifest["segments"]))
        for beat, segment, timing in zip(
                handoff["beats"], self.manifest["segments"],
                self.matrix["timeline"]):
            self.assertEqual(beat["segment_id"], segment["id"])
            self.assertEqual(beat["visual_id"], segment["focus"])
            self.assertEqual(beat["presentation_start_ms"], timing["start_ms"])
            self.assertEqual(beat["presentation_end_ms"], timing["end_ms"])
            self.assertNotIn("narration", beat)
            self.assertIn("narration_sha256", beat)
        self.assertEqual(handoff["adapters"]["qcs1_encoding"], "not_consumed")

    def test_rejects_mismatched_request_identity(self):
        matrix = dict(self.matrix, request_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "identities do not match"):
            build_lesson_scene_handoff(self.manifest, matrix)

    def test_rejects_gapped_timeline(self):
        matrix = json.loads(json.dumps(self.matrix))
        matrix["timeline"][1]["start_ms"] += 1
        with self.assertRaisesRegex(ValueError, "does not match timeline"):
            build_lesson_scene_handoff(self.manifest, matrix)


if __name__ == "__main__":
    unittest.main()
