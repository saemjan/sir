import hashlib
import json
import unittest

from tools.atsw_matrix import build_atsw_matrix
from tools.unified_space_time_matrix import build_unified_space_time_matrix
from tools.work_time_matrix import build_work_time_matrix


def sample_inputs():
    manifest = {
        "schema_version": 1,
        "request_sha256": "a" * 64,
        "video_id": "atsw-sample",
        "target_duration_sec": 120,
        "content_gate": "passed",
        "review_status": "draft",
        "equations": ["x(t) = v t"],
        "visuals": [
            {"id": "opening", "center": [0, 0, 0]},
            {"id": "closing", "center": [1, 0, 0]},
        ],
        "segments": [
            {
                "id": "one",
                "narration": "Opening segment.",
                "focus": "opening",
                "beat_type": "hook",
                "source_ids": ["source-one"],
            },
            {
                "id": "two",
                "narration": "Closing segment.",
                "focus": "closing",
                "beat_type": "law",
                "source_ids": ["source-one"],
            },
        ],
    }
    work_time = build_work_time_matrix(
        manifest, render_requested=False)
    unified = build_unified_space_time_matrix(manifest, work_time)
    return manifest, work_time, unified


class AtswMatrixTests(unittest.TestCase):
    def test_builds_planning_projection_without_physical_claims(self):
        manifest, work_time, unified = sample_inputs()

        matrix = build_atsw_matrix(manifest, work_time, unified)

        self.assertEqual(matrix["kind"], "qcos-atsw-projection")
        self.assertEqual(matrix["authority"], "planning_only")
        self.assertEqual(matrix["coordinates"]["A"]["kind"],
                         "workflow_action_schedule")
        self.assertTrue(all(
            not event["execution_receipt"]
            for event in matrix["coordinates"]["A"]["events"]))
        self.assertEqual(
            matrix["coordinates"]["T"]["intervals"],
            [{
                "segment_id": beat["segment_id"],
                "start_ms": beat["start_ms"],
                "end_ms": beat["end_ms"],
                "duration_ms": beat["duration_ms"],
            } for beat in work_time["timeline"]],
        )
        self.assertEqual(
            matrix["coordinates"]["S"]["positions"][1]["coordinates"],
            [1.0, 0.0, 0.0],
        )
        self.assertFalse(matrix["coordinates"]["W"]["physical_worldline"])
        self.assertEqual(matrix["V"]["state"], "not_modeled")
        self.assertEqual(matrix["M"]["state"], "declared_unverified")
        self.assertEqual(matrix["C"]["numeric_witness"], "not_received")
        self.assertEqual(matrix["algebra_channels"]["R"]["state"],
                         "present_not_integrated")

        receipt_hash = matrix.pop("receipt_sha256")
        encoded = json.dumps(
            matrix, ensure_ascii=False, allow_nan=False, sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), receipt_hash)

    def test_rejects_mismatched_identity_and_mutated_path(self):
        manifest, work_time, unified = sample_inputs()
        changed = dict(unified, request_sha256="b" * 64)
        with self.assertRaisesRegex(ValueError, "identities"):
            build_atsw_matrix(manifest, work_time, changed)

        broken = json.loads(json.dumps(unified))
        broken["worldline"]["points"][1]["coordinates"][3] += 1
        with self.assertRaisesRegex(ValueError, "does not match its timeline"):
            build_atsw_matrix(manifest, work_time, broken)

    def test_rejects_gapped_presentation_timeline(self):
        manifest, work_time, unified = sample_inputs()
        broken_work_time = json.loads(json.dumps(work_time))
        broken_work_time["timeline"][1]["start_ms"] += 1
        with self.assertRaisesRegex(ValueError, "not contiguous"):
            build_atsw_matrix(manifest, broken_work_time, unified)

    def test_rejects_malformed_workflow_dependencies(self):
        manifest, work_time, unified = sample_inputs()
        broken_work_time = json.loads(json.dumps(work_time))
        broken_work_time["stages"][0]["depends_on"] = [{}]
        with self.assertRaisesRegex(ValueError, "complete record"):
            build_atsw_matrix(manifest, broken_work_time, unified)


if __name__ == "__main__":
    unittest.main()
