import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.lesson_pipeline import (
    ROOT,
    _timestamp,
    render_requirements,
    run_pipeline,
    write_captions,
    write_review_html,
)
from tools.external_lesson_preview import _trajectory
from tools.lesson_request import compile_request


SAMPLE = ROOT / "examples" / "lesson_requests" / "projectile-motion.json"


class LessonPipelineTests(unittest.TestCase):
    def test_validate_only_writes_a_review_package(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output = Path(temp) / "lesson"
            result = run_pipeline(
                SAMPLE, output, render=False, production=False,
                rights_confirmed=False,
            )
            self.assertEqual(result, 0)
            for name in ("lesson.csv", "lesson.manifest.json", "captions.srt",
                         "review.html", "lesson_memory.json",
                         "work_time_matrix.json",
                         "unified_space_time_matrix.json",
                         "source_evidence.json", "claim_verification.json",
                         "atsw_matrix.json", "lesson_scene_handoff.json",
                         "projectile_witness.json",
                         "pipeline.json"):
                self.assertTrue((output / name).is_file(), name)
            record = json.loads((output / "pipeline.json").read_text(
                encoding="utf-8"))
            self.assertEqual(record["state"], "validated")
            memory = json.loads((output / "lesson_memory.json").read_text(
                encoding="utf-8"))
            self.assertEqual(memory["authority"], "draft_only")
            self.assertEqual(memory["request_sha256"],
                             record["request_sha256"])
            self.assertTrue(memory["known_gaps"])
            self.assertIn("memory", record["artifacts"])
            self.assertIn("work_time_matrix", record["artifacts"])
            self.assertIn("unified_space_time_matrix", record["artifacts"])
            self.assertIn("source_evidence", record["artifacts"])
            self.assertIn("claim_verification", record["artifacts"])
            self.assertIn("atsw_matrix", record["artifacts"])
            matrix = json.loads((output / "work_time_matrix.json").read_text(
                encoding="utf-8"))
            self.assertIn("lesson_scene_handoff", record["artifacts"])
            handoff = json.loads(
                (output / "lesson_scene_handoff.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(handoff["kind"], "qcos-lesson-scene-handoff")
            self.assertEqual(handoff["authority"], "planning_only")
            self.assertEqual(handoff["request_sha256"],
                             record["request_sha256"])
            self.assertEqual(len(handoff["beats"]), len(matrix["timeline"]))
            self.assertEqual(
                handoff["beats"][0]["presentation_start_ms"], 0)
            self.assertEqual(
                handoff["beats"][-1]["presentation_end_ms"],
                handoff["duration_ms"])
            self.assertNotIn("narration", handoff["beats"][0])
            self.assertEqual(
                handoff["adapters"]["optional_projectile_preview"],
                "phase_labels_only")
            self.assertEqual(
                record["artifacts"]["lesson_scene_handoff"]["sha256"],
                hashlib.sha256(
                    (output / "lesson_scene_handoff.json").read_bytes()
                ).hexdigest(),
            )
            self.assertEqual(record["artifacts"]["captions"]["timing"],
                             "segment-level estimate; scaled to measured audio when rendered")
            review_html = (output / "review.html").read_text(encoding="utf-8")
            self.assertIn("lesson_scene_handoff.json", review_html)
            self.assertIn("unified_space_time_matrix.json", review_html)
            self.assertIn("not a physical worldline", review_html)
            self.assertIn("claim_verification.json", review_html)
            self.assertIn("atsw_matrix.json", review_html)
            claim_receipt = json.loads(
                (output / "claim_verification.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(
                {claim["verdict"] for claim in claim_receipt["claims"]},
                {"PENDING"},
            )
            self.assertEqual(matrix["request_sha256"],
                             record["request_sha256"])
            stage_states = {
                stage["engine"]: stage["state"]
                for stage in matrix["stages"]
            }
            self.assertEqual(stage_states["RTM"], "not_recorded")
            self.assertEqual(stage_states["FTM"], "integrated_draft_only")
            self.assertEqual(stage_states["VTM"], "integrated_pending_only")
            self.assertEqual(
                stage_states["MTM"], "integrated_limited_projectile_model")
            self.assertEqual(matrix["timeline"][0]["start_ms"], 0)
            self.assertEqual(
                matrix["timeline"][-1]["end_ms"],
                matrix["target_duration_ms"],
            )
            unified = json.loads(
                (output / "unified_space_time_matrix.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(unified["request_sha256"],
                             record["request_sha256"])
            self.assertEqual(unified["dimension_count"], 5)
            self.assertEqual(
                unified["worldline"]["kind"], "presentation_path")
            self.assertEqual(
                unified["time_matrices"]["imaginary_time"]["state"],
                "symbolic_only",
            )
            atsw = json.loads(
                (output / "atsw_matrix.json").read_text(encoding="utf-8"))
            self.assertEqual(
                record["artifacts"]["atsw_matrix"]["sha256"],
                hashlib.sha256(
                    (output / "atsw_matrix.json").read_bytes()).hexdigest(),
            )
            self.assertEqual(atsw["request_sha256"],
                             record["request_sha256"])
            self.assertEqual(atsw["authority"], "planning_only")
            self.assertEqual(atsw["coordinates"]["T"]["physical_model_time"],
                             "not_modeled")
            self.assertFalse(atsw["coordinates"]["W"]["physical_worldline"])
            self.assertEqual(atsw["V"]["state"], "not_modeled")
            witness = json.loads(
                (output / "projectile_witness.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(witness["status"], "verified_exact")
            self.assertEqual(
                witness["witnesses"][0]["launch_components"]
                ["squared_speed_exact"], "400")
            self.assertTrue(
                witness["witnesses"][0]["independent_boundary_case"]
                ["returns_to_launch_height"])
            self.assertEqual(
                witness["witnesses"][0]["gravity_exact"], "981/100")
            self.assertEqual(
                witness["witnesses"][0][
                    "vertical_second_difference_exact"], "-981/100")
            self.assertIn("no numerical trigonometry",
                          " ".join(witness["limits"]).lower())
            self.assertIn(
                "projectile_witness",
                record["artifacts"])
            self.assertEqual(
                record["artifacts"]["projectile_witness"]["sha256"],
                hashlib.sha256(
                    (output / "projectile_witness.json").read_bytes()
                ).hexdigest(),
            )
            self.assertEqual(
                {claim["verdict"] for claim in claim_receipt["claims"]},
                {"PENDING"},
            )
            caption_ranges = [
                line.split(" --> ")
                for line in (output / "captions.srt").read_text(
                    encoding="utf-8").splitlines()
                if " --> " in line
            ]
            self.assertEqual(
                caption_ranges,
                [[_timestamp(beat["start_ms"]), _timestamp(beat["end_ms"])]
                 for beat in matrix["timeline"]],
            )

    def test_captions_cover_the_duration_and_html_escapes_author_text(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            directory = Path(temp)
            compile_request(SAMPLE, directory / "lesson.csv")
            manifest = json.loads((directory / "lesson.manifest.json").read_text(
                encoding="utf-8"))
            caption_path = directory / "captions.srt"
            html_path = directory / "review.html"
            write_captions(manifest, caption_path, 120.0)
            matrix = {
                "stages": [{
                    "id": "test-stage", "engine": "FTM",
                    "state": "not_integrated",
                    "scope": "Source-page checks",
                }],
                "timeline": [{
                    "start_ms": 0, "end_ms": 120_000,
                    "beat_type": "hook", "visual_focus": "opening",
                }],
            }
            write_review_html(manifest, html_path, matrix)

            captions = caption_path.read_text(encoding="utf-8")
            review = html_path.read_text(encoding="utf-8")
            self.assertIn("00:02:00,000", captions)
            self.assertEqual(captions.count(" --> "), len(manifest["segments"]))
            self.assertIn("Evidence:", review)
            self.assertIn("Work-time matrix (planning only)", review)
            self.assertIn("not_integrated", review)

    def test_render_requires_explicit_rights_attestation(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            request = json.loads(SAMPLE.read_text(encoding="utf-8"))
            request["sources"][0]["rights_basis"] = "licensed"
            request_path = Path(temp) / "licensed.json"
            request_path.write_text(json.dumps(request), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "--rights-confirmed"):
                run_pipeline(
                    request_path, Path(temp) / "lesson", render=True,
                    production=False, rights_confirmed=False,
                )

    def test_original_derivation_draft_renders_without_review_attestation(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp, \
                patch("tools.lesson_pipeline.render_requirements",
                      return_value=["Python package manim"]):
            output = Path(temp) / "lesson"
            result = run_pipeline(
                SAMPLE, output, render=True, production=False,
                rights_confirmed=False,
            )
            self.assertEqual(result, 2)
            receipt = json.loads((output / "pipeline.json").read_text(
                encoding="utf-8"))
            self.assertEqual(receipt["state"], "blocked")
            self.assertFalse(receipt["rights_confirmed"])
            self.assertEqual(
                receipt["missing_requirements"], ["Python package manim"])

    def test_attached_source_blocks_unattested_original_draft_render(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            root = Path(temp)
            source_path = root / "source.txt"
            source_path.write_text("source material", encoding="utf-8")
            request = json.loads(SAMPLE.read_text(encoding="utf-8"))
            request["sources"][0]["path"] = source_path.relative_to(
                ROOT).as_posix()
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "--rights-confirmed"):
                run_pipeline(
                    request_path, root / "lesson", render=True,
                    production=False, rights_confirmed=False,
                )

    def test_attached_source_builds_page_evidence_without_claim_verification(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            root = Path(temp)
            source_path = root / "source.txt"
            source_path.write_text(
                "Changing velocity means acceleration.\n"
                "A constant force can change an object's direction.\n",
                encoding="utf-8",
            )
            request = json.loads(SAMPLE.read_text(encoding="utf-8"))
            request["sources"][0]["path"] = source_path.relative_to(
                ROOT).as_posix()
            request["sources"][0]["page_selection"] = "1"
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request), encoding="utf-8")

            output = root / "lesson"
            self.assertEqual(
                run_pipeline(
                    request_path, output, render=False, production=False,
                    rights_confirmed=False,
                ),
                0,
            )
            evidence = json.loads(
                (output / "source_evidence.json").read_text(
                    encoding="utf-8"))
            self.assertEqual(evidence["kind"], "source-page-evidence")
            self.assertEqual(evidence["authority"], "draft_only")
            self.assertEqual(evidence["attached_source_count"], 1)
            source = evidence["sources"][0]
            self.assertEqual(
                source["state"], "source_identity_and_pages_resolved")
            self.assertTrue(source["pages"])
            self.assertEqual(source["claim_check"], "not_performed")
            self.assertEqual(source["reuse_rights_check"], "not_performed")
            self.assertEqual(source["approval"], "not_granted")

    def test_missing_render_prerequisites_are_receipted_as_blocked(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output = Path(temp) / "lesson"
            with patch("tools.lesson_pipeline.render_requirements",
                       return_value=["Python package manim"]):
                result = run_pipeline(
                    SAMPLE, output, render=True, production=False,
                    rights_confirmed=True,
                )
            self.assertEqual(result, 2)
            receipt = json.loads((output / "pipeline.json").read_text(
                encoding="utf-8"))
            self.assertEqual(receipt["state"], "blocked")
            self.assertEqual(
                receipt["missing_requirements"], ["Python package manim"])
            self.assertIn("csv", receipt["artifacts"])

    def test_external_renderer_reports_missing_libraries_without_native_stack(self):
        with patch("tools.lesson_pipeline.importlib.util.find_spec",
                   side_effect=lambda module: object() if module == "PIL"
                   else None):
            missing = render_requirements(external_preview=True)
        self.assertIn("Python package gtts", missing)
        self.assertIn("Python package imageio_ffmpeg", missing)
        self.assertFalse(any("Manim" in item or "TTS" in item
                             or "voice reference" in item
                             for item in missing))

    def test_external_preview_cannot_claim_production(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            with self.assertRaisesRegex(ValueError, "preview-only"):
                run_pipeline(
                    SAMPLE, Path(temp) / "lesson", render=True,
                    production=True, rights_confirmed=True,
                    external_preview=True,
                )

    def test_external_preview_still_requires_explicit_attestation(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            with self.assertRaisesRegex(ValueError, "--rights-confirmed"):
                run_pipeline(
                    SAMPLE, Path(temp) / "lesson", render=True,
                    production=False, rights_confirmed=False,
                    external_preview=True,
                )

    def test_external_projectile_preview_math_matches_level_flight(self):
        distance, height, duration = _trajectory({
            "visuals": [{"type": "projectile_motion", "v0": 20,
                         "angle": 45, "g": 9.81}],
        })
        self.assertAlmostEqual(distance, 20**2 / 9.81, places=6)
        self.assertAlmostEqual(height, 20**2 / (4 * 9.81), places=6)
        self.assertAlmostEqual(duration, 2 * 20 / (9.81 * 2**0.5), places=6)


if __name__ == "__main__":
    unittest.main()
