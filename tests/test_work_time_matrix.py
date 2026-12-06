import unittest

from tools.work_time_matrix import (
    allocate_timeline,
    build_work_time_matrix,
    duration_milliseconds,
    timeline_beats,
)


class WorkTimeMatrixTests(unittest.TestCase):
    def test_timeline_is_contiguous_and_covers_duration_exactly(self):
        segments = [
            {
                "id": "one",
                "narration": "A short beat.",
                "focus": "visual-one",
                "beat_type": "hook",
                "source_ids": ["source-one"],
            },
            {
                "id": "two",
                "narration": "A much longer explanation with several words.",
                "focus": "visual-two",
                "beat_type": "law",
                "source_ids": ["source-one"],
            },
            {
                "id": "three",
                "narration": "Finish.",
                "focus": "visual-three",
                "beat_type": "recap",
                "source_ids": ["source-one"],
            },
        ]

        timeline = allocate_timeline(segments, 10_001)

        self.assertEqual(timeline[0]["start_ms"], 0)
        self.assertEqual(timeline[-1]["end_ms"], 10_001)
        self.assertTrue(all(item["duration_ms"] > 0 for item in timeline))
        self.assertTrue(all(
            left["end_ms"] == right["start_ms"]
            for left, right in zip(timeline, timeline[1:])
        ))
        self.assertEqual(
            sum(item["duration_ms"] for item in timeline), 10_001)
        self.assertEqual(
            [beat["time"] for beat in timeline_beats(segments, 10_001)],
            [round(item["start_ms"] / 1000, 3) for item in timeline],
        )

    def test_duration_rounding_and_invalid_values(self):
        self.assertEqual(duration_milliseconds(90.0005), 90_001)
        for value in (True, float("inf"), 0, -1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                duration_milliseconds(value)

    def test_matrix_keeps_unavailable_engine_adapters_explicit(self):
        manifest = {
            "schema_version": 1,
            "request_sha256": "a" * 64,
            "video_id": "sample-lesson",
            "target_duration_sec": 120,
            "content_gate": "passed",
            "review_status": "draft",
            "segments": [{
                "id": "opening",
                "narration": "A concise opening explanation.",
                "focus": "opening-visual",
                "beat_type": "hook",
                "source_ids": ["book-source"],
            }],
        }

        matrix = build_work_time_matrix(
            manifest, render_requested=False)
        states = {stage["engine"]: stage["state"]
                  for stage in matrix["stages"]}

        self.assertEqual(matrix["authority"], "planning_only")
        self.assertFalse(matrix["production_ready"])
        self.assertEqual(matrix["target_duration_ms"], 120_000)
        self.assertEqual(states["RTM"], "not_recorded")
        self.assertEqual(states["FTM"], "not_integrated")
        self.assertEqual(states["VTM"], "not_integrated")
        self.assertEqual(states["MTM"], "not_integrated")
        self.assertEqual(states["PTM"], "not_requested")
        self.assertEqual(states["WTM"], "draft_layout")
        self.assertEqual(states["Manim"], "not_requested")
        self.assertEqual(states["human"], "pending")


if __name__ == "__main__":
    unittest.main()
