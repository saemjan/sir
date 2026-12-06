from contextlib import redirect_stdout
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.topic_to_video import ROOT, resolve_topic, run_topic


class TopicToVideoTests(unittest.TestCase):
    def test_alias_resolves_to_curated_faraday_lesson(self):
        entry = resolve_topic("Faraday's law of induction")
        self.assertEqual(entry.key, "faraday_induction")
        self.assertEqual(entry.video_id, "feynman-faraday-induction")

    def test_alias_resolves_to_projectile_lesson(self):
        entry = resolve_topic("parabolic trajectory")
        self.assertEqual(entry.key, "projectile_motion")
        self.assertEqual(entry.video_id, "qcos-projectile-motion-lesson")

    def test_uncovered_topic_fails_with_available_topic(self):
        with self.assertRaisesRegex(
                ValueError, "not in the local RTM index.*Faraday"):
            resolve_topic("quantum entanglement")

    def test_topic_builds_a_provenance_linked_draft_bundle(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output_dir = Path(temp) / "bundle"
            self.assertEqual(
                run_topic("electromagnetic induction", output_dir=output_dir),
                0,
            )

            receipt = json.loads(
                (output_dir / "lesson.manifest.json").read_text(
                    encoding="utf-8"))
            pipeline = json.loads(
                (output_dir / "pipeline.json").read_text(encoding="utf-8"))
            resolution = json.loads(
                (output_dir / "topic_resolution.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(receipt["video_id"], "feynman-faraday-induction")
            self.assertEqual(receipt["review_status"], "draft")
            self.assertEqual(receipt["content_gate"], "passed")
            self.assertFalse(pipeline["rights_confirmed"])
            self.assertEqual(pipeline["state"], "validated")
            self.assertEqual(resolution["rtm_entry"], "faraday_induction")
            self.assertEqual(
                resolution["match_mode"], "exact_normalized_alias")
            self.assertRegex(resolution["rtm_index"]["sha256"], r"^[0-9a-f]{64}$")
            topic_artifact = pipeline["artifacts"]["topic_resolution"]
            self.assertEqual(topic_artifact["path"], "topic_resolution.json")
            self.assertEqual(
                topic_artifact["sha256"],
                hashlib.sha256(
                    (output_dir / "topic_resolution.json").read_bytes()
                ).hexdigest(),
            )
            work_matrix = json.loads(
                (output_dir / "work_time_matrix.json").read_text(
                    encoding="utf-8"))
            rtm_stage = next(
                stage for stage in work_matrix["stages"]
                if stage["engine"] == "RTM")
            self.assertEqual(rtm_stage["state"], "resolved")
            unified_matrix = json.loads(
                (output_dir / "unified_space_time_matrix.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(
                unified_matrix["rtm_resolution"]["rtm_entry"],
                "faraday_induction",
            )

    def test_projectile_topic_builds_integrated_draft_review_package(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output_dir = Path(temp) / "projectile"
            self.assertEqual(
                run_topic("projectile motion", output_dir=output_dir), 0)

            pipeline = json.loads(
                (output_dir / "pipeline.json").read_text(encoding="utf-8"))
            witness = json.loads(
                (output_dir / "projectile_witness.json").read_text(
                    encoding="utf-8"))
            claims = json.loads(
                (output_dir / "claim_verification.json").read_text(
                    encoding="utf-8"))
            resolution = json.loads(
                (output_dir / "topic_resolution.json").read_text(
                    encoding="utf-8"))

            self.assertEqual(pipeline["state"], "validated")
            self.assertEqual(pipeline["render_mode"], "validate_only")
            self.assertEqual(resolution["rtm_entry"], "projectile_motion")
            self.assertIn("projectile_witness", pipeline["artifacts"])
            self.assertEqual(witness["request_sha256"],
                             pipeline["request_sha256"])
            self.assertTrue(all(
                claim["verdict"] == "PENDING"
                for claim in claims["claims"]))

    def test_rendered_topic_prints_review_and_video_locations(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output_dir = Path(temp) / "projectile"

            def fake_pipeline(_request, destination, **_options):
                destination.mkdir(parents=True)
                (destination / "review.html").write_text(
                    "<p>review</p>", encoding="utf-8")
                video_name = "qcos-projectile-motion-lesson.mp4"
                (destination / video_name).write_bytes(b"draft")
                (destination / "pipeline.json").write_text(
                    json.dumps({
                        "state": "review-ready",
                        "artifacts": {"video": {"path": video_name}},
                    }),
                    encoding="utf-8",
                )
                return 0

            output = io.StringIO()
            with patch(
                    "tools.lesson_pipeline.run_pipeline",
                    side_effect=fake_pipeline), redirect_stdout(output):
                result = run_topic(
                    "projectile motion", output_dir=output_dir, render=True)

            self.assertEqual(result, 0)
            self.assertIn(str(output_dir / "review.html"), output.getvalue())
            self.assertIn(
                str(output_dir / "qcos-projectile-motion-lesson.mp4"),
                output.getvalue(),
            )

    def test_topic_catalog_rejects_non_original_draft_requests(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            temporary = Path(temp)
            request = json.loads(
                (ROOT / "examples/lesson_requests/"
                 "feynman-faraday-induction.json").read_text(encoding="utf-8"))
            request["rights"]["basis"] = "licensed"
            request_path = temporary / "licensed.json"
            request_path.write_text(json.dumps(request), encoding="utf-8")
            catalog_path = temporary / "catalog.json"
            catalog_path.write_text(json.dumps({
                "schema_version": 1,
                "topics": [{
                    "id": "test_topic",
                    "title": "Test topic",
                    "aliases": ["test topic"],
                    "request": request_path.relative_to(ROOT).as_posix(),
                    "video_id": "feynman-faraday-induction",
                    "source_status": "test",
                }],
            }), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "not eligible"):
                resolve_topic("test topic", catalog_path=catalog_path)


if __name__ == "__main__":
    unittest.main()
