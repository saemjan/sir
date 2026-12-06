import unittest

from tools.projectile_witness import build_projectile_witness


class ProjectileWitnessTests(unittest.TestCase):
    def test_exact_launch_and_motion_identities_without_approximate_trig(self):
        witness = build_projectile_witness({
            "schema_version": 1,
            "request_sha256": "a" * 64,
            "visuals": [{
                "id": "trajectory",
                "type": "projectile_motion",
                "v0": 20,
                "angle": 45,
                "g": 9.81,
            }],
        })

        model = witness["witnesses"][0]
        self.assertEqual(model["launch_speed_exact"], "20")
        self.assertEqual(model["launch_angle_degrees_exact"], "45")
        self.assertEqual(
            model["launch_components"]["squared_speed_exact"], "400")
        self.assertEqual(
            model["launch_components"]["check"],
            "passed_symbolically_using_trigonometric_identity")
        self.assertEqual(
            model["independent_boundary_case"]["flight_time_exact"],
            "4000/981")
        self.assertEqual(
            model["independent_boundary_case"]["vertical_displacement_exact"],
            "0")
        self.assertTrue(
            model["independent_boundary_case"]["returns_to_launch_height"])
        self.assertEqual(model["gravity_exact"], "981/100")
        self.assertEqual(model["horizontal_second_difference_exact"], "0")
        self.assertEqual(model["vertical_second_difference_exact"], "-981/100")
        self.assertEqual(
            model["samples"][2]["y_coefficients"],
            {"g": "-2", "vy0": "2", "y0": "1"},
        )
        self.assertEqual(witness["status"], "verified_exact")
        self.assertEqual(witness["unit_contract"]["speed"], "m/s")
        self.assertEqual(witness["unit_contract"]["unit_validation"],
                         "not_performed")
        self.assertEqual(
            witness["renderer_sampling_contract"]["physics_sample_count"], 60)
        self.assertEqual(
            witness["renderer_sampling_contract"]["animation_frame_count"],
            120)
        self.assertFalse(
            witness["renderer_sampling_contract"]
            ["physical_flight_time_is_animation_time"])
        self.assertIn("No numerical trigonometry",
                      " ".join(witness["limits"]))

    def test_ignores_non_projectile_lessons(self):
        self.assertIsNone(build_projectile_witness({
            "schema_version": 1,
            "request_sha256": "a" * 64,
            "visuals": [{"id": "diagram", "type": "line"}],
        }))

    def test_refuses_invalid_gravity(self):
        with self.assertRaisesRegex(ValueError, "invalid gravity"):
            build_projectile_witness({
                "schema_version": 1,
                "request_sha256": "a" * 64,
                "visuals": [{
                    "id": "trajectory",
                    "type": "projectile_motion",
                    "v0": 20,
                    "angle": 45,
                    "g": float("nan"),
                }],
            })

    def test_refuses_invalid_launch_inputs(self):
        for field, value, message in (
                ("v0", True, "invalid speed"),
                ("angle", 91, "invalid launch angle"),
                ("g", 101, "invalid gravity")):
            with self.subTest(field=field):
                visual = {
                    "id": "trajectory",
                    "type": "projectile_motion",
                    "v0": 20,
                    "angle": 45,
                    "g": 9.81,
                }
                visual[field] = value
                with self.assertRaisesRegex(ValueError, message):
                    build_projectile_witness({
                        "schema_version": 1,
                        "request_sha256": "a" * 64,
                        "visuals": [visual],
                    })

    def test_marks_zero_speed_boundary_as_degenerate(self):
        witness = build_projectile_witness({
            "schema_version": 1,
            "request_sha256": "a" * 64,
            "visuals": [{
                "id": "trajectory",
                "type": "projectile_motion",
                "v0": 0,
                "angle": 90,
                "g": 9.81,
            }],
        })

        boundary = witness["witnesses"][0]["independent_boundary_case"]
        self.assertEqual(boundary["check"], "degenerate_zero_speed")
        self.assertEqual(boundary["flight_time_exact"], "0")


if __name__ == "__main__":
    unittest.main()
