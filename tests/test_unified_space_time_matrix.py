import math
import unittest

from tools.unified_space_time_matrix import (
    build_unified_space_time_matrix,
    complex_hilbert_inner_product,
    octonion_multiply,
    octonion_norm_squared,
    quaternion_multiply,
    quaternion_norm_squared,
)
from tools.work_time_matrix import build_work_time_matrix


def sample_manifest():
    return {
        "schema_version": 1,
        "request_sha256": "a" * 64,
        "video_id": "matrix-demo",
        "target_duration_sec": 10,
        "content_gate": "passed",
        "review_status": "draft",
        "visuals": [
            {"id": "origin", "center": [0, 0, 0]},
            {"id": "right", "center": [1, 0, 0]},
            {"id": "top", "center": [0, 1, 0]},
        ],
        "segments": [
            {
                "id": "start",
                "narration": "Begin the demonstration.",
                "focus": "origin",
                "beat_type": "hook",
                "source_ids": ["source"],
            },
            {
                "id": "middle",
                "narration": "Follow a second illustrative state.",
                "focus": "right",
                "beat_type": "law",
                "source_ids": ["source"],
            },
            {
                "id": "end",
                "narration": "Return to the starting state.",
                "focus": "top",
                "beat_type": "recap",
                "source_ids": ["source"],
            },
        ],
    }


class HypercomplexTests(unittest.TestCase):
    def test_quaternion_basis_and_norm(self):
        i = (0, 1, 0, 0)
        j = (0, 0, 1, 0)
        self.assertEqual(quaternion_multiply(i, j), (0.0, 0.0, 0.0, 1.0))
        self.assertEqual(quaternion_multiply(j, i), (0.0, 0.0, 0.0, -1.0))
        product = quaternion_multiply((1, 2, 3, 4), (2, 1, 0, -1))
        self.assertAlmostEqual(
            quaternion_norm_squared(product),
            quaternion_norm_squared((1, 2, 3, 4))
            * quaternion_norm_squared((2, 1, 0, -1)),
        )

    def test_octonion_basis_norm_and_nonassociativity(self):
        e1 = (0, 1, 0, 0, 0, 0, 0, 0)
        e2 = (0, 0, 1, 0, 0, 0, 0, 0)
        e4 = (0, 0, 0, 0, 1, 0, 0, 0)
        e3 = octonion_multiply(e1, e2)
        self.assertEqual(e3, (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0))
        left_associated = octonion_multiply(e3, e4)
        right_associated = octonion_multiply(
            e1, octonion_multiply(e2, e4))
        self.assertNotEqual(left_associated, right_associated)
        value = (1, 2, 3, 4, 5, 6, 7, 8)
        other = (8, 7, 6, 5, 4, 3, 2, 1)
        product = octonion_multiply(value, other)
        self.assertAlmostEqual(
            octonion_norm_squared(product),
            octonion_norm_squared(value) * octonion_norm_squared(other),
        )

    def test_complex_hilbert_inner_product_conjugates_first_argument(self):
        left = (1 + 2j, 3 - 1j)
        right = (2 - 1j, 4j)
        actual = complex_hilbert_inner_product(left, right)
        expected = sum(a.conjugate() * b for a, b in zip(left, right))
        self.assertEqual(actual, expected)
        self.assertAlmostEqual(
            complex_hilbert_inner_product(left, left).real,
            sum(abs(value) ** 2 for value in left),
        )


class UnifiedSpaceTimeMatrixTests(unittest.TestCase):
    def test_builds_bounded_presentation_path_without_physics_claims(self):
        manifest = sample_manifest()
        work_time = build_work_time_matrix(
            manifest, render_requested=False)
        matrix = build_unified_space_time_matrix(manifest, work_time)

        self.assertEqual(matrix["dimension_count"], len(matrix["axes"]))
        self.assertEqual(matrix["dimension_count"], 5)
        self.assertEqual(matrix["authority"], "planning_only")
        self.assertFalse(matrix["production_ready"])
        self.assertEqual(
            matrix["time_matrices"]["physical_model_time"]["values"], None)
        self.assertEqual(
            matrix["time_matrices"]["imaginary_time"]["state"],
            "symbolic_only",
        )
        self.assertFalse(
            matrix["time_matrices"]["imaginary_time"]["physical_claim"])

        points = matrix["worldline"]["points"]
        self.assertEqual(len(points), len(manifest["segments"]))
        self.assertTrue(all(
            len(point["coordinates"]) == matrix["dimension_count"]
            for point in points
        ))
        self.assertEqual(points[1]["coordinates"][:3], [1.0, 0.0, 0.0])
        self.assertEqual(points[-1]["coordinates"][3],
                         work_time["timeline"][-1]["start_ms"])
        for point in points:
            demo = point["algebra_demo"]
            self.assertEqual(demo["interpretation"], "illustrative_only")
            self.assertAlmostEqual(demo["quaternion_norm_squared"], 1.0)
            self.assertAlmostEqual(demo["octonion_norm_squared"], 1.0)
            self.assertAlmostEqual(demo["hilbert_norm_squared"], 1.0)

        engines = {
            lane["engine"]
            for lane in matrix["time_matrices"]["engine_work_order"]["lanes"]
        }
        self.assertTrue({"RTM", "FTM", "VTM", "MTM", "PTM", "WTM"} <= engines)
        self.assertTrue(all(
            lane["elapsed_ms"] is None
            for lane in matrix["time_matrices"]["engine_work_order"]["lanes"]
        ))
        order_by_id = {
            lane["stage_id"]: lane["order"]
            for lane in matrix["time_matrices"]["engine_work_order"]["lanes"]
        }
        for lane in matrix["time_matrices"]["engine_work_order"]["lanes"]:
            self.assertTrue(all(
                order_by_id[dependency] < lane["order"]
                for dependency in lane["depends_on"]
            ))

    def test_rejects_mismatched_hash_and_invalid_scene_coordinates(self):
        manifest = sample_manifest()
        work_time = build_work_time_matrix(
            manifest, render_requested=False)
        changed = dict(manifest, request_sha256="b" * 64)
        with self.assertRaisesRegex(ValueError, "identities"):
            build_unified_space_time_matrix(changed, work_time)

        manifest["visuals"][0]["center"] = [math.nan, 0, 0]
        with self.assertRaisesRegex(ValueError, "finite"):
            build_unified_space_time_matrix(
                manifest, build_work_time_matrix(
                    manifest, render_requested=False))

    def test_rejects_nonfinite_algebra_values(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            quaternion_norm_squared((1, 0, math.inf, 0))
        with self.assertRaisesRegex(ValueError, "finite"):
            complex_hilbert_inner_product((complex(math.nan, 0),), (1,))


if __name__ == "__main__":
    unittest.main()
