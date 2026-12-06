import json
import tempfile
import unittest
from pathlib import Path

import schema_validator
from tools.lesson_request import ROOT, compile_request


SAMPLE = ROOT / "examples" / "lesson_requests" / "projectile-motion.json"
FEYNMAN_SAMPLE = ROOT / "examples" / "lesson_requests" / \
    "feynman-faraday-induction.json"


class LessonRequestTests(unittest.TestCase):
    def test_sample_compiles_with_citations_style_and_gate_receipt(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output = Path(temp) / "lesson.csv"
            compile_request(SAMPLE, output)

            header, rows = schema_validator.read_rows(output)
            self.assertEqual(len(rows), 1)
            row = rows[0]
            self.assertIn("style_profile", header)
            self.assertEqual(row["style_profile"], "qcos-intuition-v1")
            errors, warnings = schema_validator.validate_row(
                row, header, require_oracle=True, require_routes=True,
                require_schema=True,
            )
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

            receipt = json.loads(output.with_suffix(".manifest.json").read_text(
                encoding="utf-8"))
            self.assertEqual(receipt["review_status"], "draft")
            self.assertEqual(receipt["content_gate"], "passed")
            self.assertEqual(
                receipt["segments"][0]["source_ids"],
                ["ideal-projectile-model"],
            )
            self.assertRegex(receipt["request_sha256"], r"^[0-9a-f]{64}$")

    def test_feynman_lesson_compiles_with_reference_only_source(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            output = Path(temp) / "lesson.csv"
            compile_request(FEYNMAN_SAMPLE, output)

            receipt = json.loads(output.with_suffix(".manifest.json").read_text(
                encoding="utf-8"))
            book = next(source for source in receipt["sources"]
                        if source["id"] == "feynman-induction-reference")
            self.assertEqual(book["rights_basis"], "reference_only")
            self.assertEqual(receipt["review_status"], "draft")
            self.assertEqual(receipt["content_gate"], "passed")
            self.assertEqual(receipt["target_duration_sec"], 180.0)
            visuals = receipt["visuals"]
            self.assertEqual(len(visuals), 6)
            self.assertTrue(all(v["type"] == "faraday_induction"
                                for v in visuals))
            self.assertEqual(
                [v["phase"] for v in visuals],
                ["setup", "flux", "law", "direction", "local", "takeaway"],
            )
            self.assertEqual(
                {v["exclusive_group"] for v in visuals}, {"induction"})

    def test_feynman_lesson_rejects_unknown_visual_phase(self):
        request = json.loads(FEYNMAN_SAMPLE.read_text(encoding="utf-8"))
        request["visuals"][0]["phase"] = "unreviewed"
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            request_path = Path(temp) / "invalid.json"
            request_path.write_text(json.dumps(request), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "phase.*must be one of"):
                compile_request(request_path, Path(temp) / "lesson.csv")

    def test_unknown_citation_fails_before_csv_is_written(self):
        request = json.loads(SAMPLE.read_text(encoding="utf-8"))
        request["segments"][0]["source_ids"] = ["missing-source"]
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            request_path = Path(temp) / "invalid.json"
            output = Path(temp) / "lesson.csv"
            request_path.write_text(json.dumps(request), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "source_ids"):
                compile_request(request_path, output)
            self.assertFalse(output.exists())

    def test_reference_only_is_not_a_lesson_rights_basis(self):
        request = json.loads(SAMPLE.read_text(encoding="utf-8"))
        request["rights"]["basis"] = "reference_only"
        from tools.lesson_request import _validate_request
        with self.assertRaisesRegex(ValueError, "rights.basis"):
            _validate_request(request)

    def test_page_selection_requires_an_attached_source_file(self):
        request = json.loads(SAMPLE.read_text(encoding="utf-8"))
        request["sources"][0]["page_selection"] = "1-3"
        from tools.lesson_request import _validate_request
        with self.assertRaisesRegex(ValueError, "requires an attached path"):
            _validate_request(request)

    def test_request_path_cannot_escape_repository(self):
        with self.assertRaisesRegex(ValueError, "inside the repository"):
            compile_request(Path("../outside.json"), ROOT / "lesson.csv")

    def test_reviewed_request_requires_rights_authorization(self):
        request = json.loads(SAMPLE.read_text(encoding="utf-8"))
        request["review_status"] = "reviewed"
        request["reviewer"] = "reviewer"
        request["reviewed_at"] = "2026-01-01"
        with self.assertRaisesRegex(ValueError, "rights.status"):
            from tools.lesson_request import _validate_request
            _validate_request(request)


if __name__ == "__main__":
    unittest.main()
