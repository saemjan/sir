import json
import math
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tools import math_sidecar, preview_audio, projectile_video


ANIMATION_INPUT = (
    projectile_video.ROOT / "examples" / "animations" / "projectile.json"
)
OSCILLATOR_INPUT = (
    projectile_video.ROOT / "examples" / "animations"
    / "harmonic-oscillator.json"
)


class ProjectileVideoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = (shutil.which("cc") or shutil.which("gcc") or
                    shutil.which("clang"))
        if not compiler:
            raise unittest.SkipTest("a C compiler is required for QCS1 tests")
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="qcos-scene-test-")
        cls.library = Path(cls.temp_dir.name) / "libqcos_scene.so"
        subprocess.run(
            [compiler, "-std=c17", "-Wall", "-Wextra", "-Werror", "-fPIC",
             "-shared", str(projectile_video.ROOT / "core/c17/scene.c"),
             "-o", str(cls.library)],
            check=True, capture_output=True, text=True,
        )

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "temp_dir"):
            cls.temp_dir.cleanup()

    def test_python_trajectory_has_expected_bounds_and_peak(self):
        samples = math_sidecar.projectile_samples_reference(
            20.0, 45.0, 9.81, 2 * 20 * math.sin(math.pi / 4) / 9.81, 60,
        )
        self.assertEqual(len(samples), 60)
        self.assertEqual(samples[0], (0.0, 0.0))
        self.assertAlmostEqual(samples[-1][1], 0.0)
        maximum_height = max(y for _, y in samples)
        self.assertAlmostEqual(maximum_height, 20.0**2 / (4 * 9.81), places=2)

    def test_c17_encodes_fixed_capacity_scene_as_qcs1(self):
        flight_time = 2 * 20 * math.sin(math.pi / 4) / 9.81
        samples = math_sidecar.projectile_samples_reference(
            20.0, 45.0, 9.81, flight_time, 60,
        )
        horizontal_range = samples[-1][0]
        maximum_height = 20.0**2 / (4 * 9.81)
        encoded = projectile_video.encode_scene(
            samples, horizontal_range, maximum_height, self.library,
        )
        self.assertEqual(encoded[:4], b"QCS1")
        self.assertEqual(len(encoded), 28 + 120 * 44)
        self.assertEqual(int.from_bytes(encoded[4:8], "little"), 480)
        self.assertEqual(int.from_bytes(encoded[8:12], "little"), 270)
        self.assertEqual(int.from_bytes(encoded[24:28], "little"), 120)
        apex_index = max(range(len(samples)), key=lambda index: samples[index][1])
        apex_offset = 28 + apex_index * 44
        apex_y = int.from_bytes(encoded[apex_offset + 20:apex_offset + 24], "little")
        self.assertGreaterEqual(apex_y * 270 // 1_000_000, 63)

    def test_c17_encodes_oscillation_samples_as_bounded_qcs1(self):
        samples = math_sidecar.oscillator_samples_reference(
            1.0, 0.5, 10.0, 60,
        )
        encoded = projectile_video.encode_scene(
            samples, 2.0, 1.0, self.library,
            model="harmonic_oscillator",
        )
        self.assertEqual(encoded[:4], b"QCS1")
        self.assertEqual(len(encoded), 28 + 120 * 44)
        xs = [
            int.from_bytes(encoded[28 + index * 44 + 16:
                                   28 + index * 44 + 20], "little")
            for index in range(60)
        ]
        self.assertLess(min(xs), 72_000)
        self.assertGreater(max(xs), 928_000)

    def test_scene_refuses_non_finite_samples(self):
        samples = [(float("nan"), 0.0)] * 60
        with self.assertRaisesRegex(RuntimeError, "non-finite sample"):
            projectile_video.encode_scene(samples, 10.0, 10.0, self.library)

    def test_reference_refuses_invalid_sampling_bounds(self):
        with self.assertRaisesRegex(ValueError, "outside their bounds"):
            math_sidecar.projectile_samples_reference(
                20.0, 0.0, 9.81, 2.0, 60,
            )
        with self.assertRaisesRegex(ValueError, "between 2 and 60"):
            math_sidecar.projectile_samples_reference(
                20.0, 45.0, 9.81, 2.0, 61,
            )

    def test_projectile_sample_frame_schedule_covers_animation(self):
        self.assertEqual(
            projectile_video.animation_frame_for_sample(0), 0)
        self.assertEqual(
            projectile_video.animation_frame_for_sample(
                projectile_video.SAMPLE_COUNT - 1),
            projectile_video.FRAME_COUNT - 1,
        )
        self.assertEqual(
            len({
                projectile_video.animation_frame_for_sample(index)
                for index in range(projectile_video.SAMPLE_COUNT)
            }),
            projectile_video.SAMPLE_COUNT,
        )
        with self.assertRaisesRegex(ValueError, "outside the sampling contract"):
            projectile_video.animation_frame_for_sample(
                projectile_video.SAMPLE_COUNT)

    def test_fortran_oscillator_samples_match_independent_reference(self):
        if not shutil.which("gfortran"):
            self.skipTest("gfortran is unavailable")
        observed = math_sidecar.fortran_oscillator_samples(1.0, 0.5, 10.0, 60)
        expected = math_sidecar.oscillator_samples_reference(
            1.0, 0.5, 10.0, 60,
        )
        self.assertEqual(len(observed), 60)
        for actual, reference in zip(observed, expected):
            self.assertTrue(math.isclose(actual[0], reference[0],
                                         rel_tol=1e-12, abs_tol=1e-12))
            self.assertEqual(actual[1], 0.0)
        self.assertAlmostEqual(max(x for x, _ in observed), 1.0, delta=0.002)
        self.assertAlmostEqual(min(x for x, _ in observed), -1.0, delta=0.002)
        with self.assertRaisesRegex(ValueError, "refused"):
            math_sidecar.fortran_oscillator_samples(1.0, 2.0, 10.0, 60)

    def test_oscillator_input_selects_only_oscillator_fields(self):
        settings = projectile_video._load_animation_input(OSCILLATOR_INPUT)
        self.assertEqual(settings["model"], "harmonic_oscillator")
        self.assertEqual(settings["amplitude_m"], 1.0)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid.json"
            path.write_text(
                '{"model":"harmonic_oscillator","speed_m_s":20}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(RuntimeError, "unsupported.*speed_m_s"):
                projectile_video._load_animation_input(path)

    def test_video_probe_requires_exact_video_and_audio_metadata(self):
        video_stream = {
            "codec_type": "video",
            "codec_name": "mpeg4",
            "width": 480,
            "height": 270,
            "avg_frame_rate": "12/1",
            "duration": "10.000000",
            "nb_read_frames": "120",
        }
        audio_stream = {
            "codec_type": "audio",
            "codec_name": "aac",
            "sample_rate": "44100",
            "channels": 1,
            "duration": "10.000000",
        }
        response = SimpleNamespace(stdout=json.dumps(
            {"streams": [video_stream, audio_stream]},
        ))
        with patch.object(projectile_video, "_checked", return_value=response):
            result = projectile_video._probe_video(
                "ffprobe", Path("preview.mp4"),
            )
        self.assertEqual(result, {"video": video_stream, "audio": audio_stream})

        with patch.object(
                projectile_video, "_checked",
                return_value=SimpleNamespace(stdout=json.dumps(
                    {"streams": [video_stream]},
                ))):
            with self.assertRaisesRegex(RuntimeError, "one video and one audio"):
                projectile_video._probe_video("ffprobe", Path("preview.mp4"))
        audio_stream["sample_rate"] = "22050"
        with patch.object(
                projectile_video, "_checked",
                return_value=SimpleNamespace(stdout=json.dumps(
                    {"streams": [video_stream, audio_stream]},
                ))):
            with self.assertRaisesRegex(RuntimeError, "audio does not meet"):
                projectile_video._probe_video("ffprobe", Path("preview.mp4"))

    def test_procedural_soundtrack_is_repeatable_and_valid_pcm(self):
        with tempfile.TemporaryDirectory() as temp:
            first = Path(temp) / "first.wav"
            second = Path(temp) / "second.wav"
            first_info = preview_audio.create_preview_soundtrack(first)
            second_info = preview_audio.create_preview_soundtrack(second)
            oscillator_info = preview_audio.create_preview_soundtrack(
                Path(temp) / "oscillator.wav",
                sync_points=("start", "midpoint", "end"),
            )
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(first_info["sha256"], second_info["sha256"])
            self.assertEqual(
                [event["sync_point"] for event in first_info["cue_events"]],
                ["launch", "apex", "ending"],
            )
            self.assertEqual(
                [event["sync_point"] for event in oscillator_info["cue_events"]],
                ["start", "midpoint", "end"],
            )
            with wave.open(str(first), "rb") as soundtrack:
                self.assertEqual(
                    (soundtrack.getnchannels(), soundtrack.getsampwidth(),
                     soundtrack.getframerate(), soundtrack.getnframes()),
                    (1, 2, 44_100, 441_000),
                )
                self.assertTrue(any(soundtrack.readframes(1_000)))
            with self.assertRaisesRegex(ValueError, "exactly 10 seconds"):
                preview_audio.create_preview_soundtrack(
                    Path(temp) / "wrong-duration.wav", 60_000,
                )

    def test_create_preview_rejects_out_of_contract_inputs_early(self):
        with self.assertRaisesRegex(RuntimeError, "speed in"):
            projectile_video.create_preview(Path("preview.mp4"), speed=1001)
        with self.assertRaisesRegex(RuntimeError, "extension"):
            projectile_video.create_preview(Path("preview.avi"))

    def test_simple_animation_input_loads_and_rejects_unknown_fields(self):
        settings = projectile_video._load_animation_input(ANIMATION_INPUT)
        self.assertEqual(settings["title"], "Projectile Motion")
        self.assertEqual(settings["speed_m_s"], 20)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid.json"
            path.write_text('{"speed_m_s": 20, "script": "unsafe"}',
                            encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "unsupported.*script"):
                projectile_video._load_animation_input(path)
            for content, message in (
                    ('{"speed_m_s": 1, "speed_m_s": 2}', "duplicate"),
                    ('{"speed_m_s": NaN}', "non-finite")):
                path.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, message):
                    projectile_video._load_animation_input(path)

    def test_missing_citation_beat_is_not_presented_as_cited(self):
        labels = projectile_video._phase_labels(
            ["question", "citations"],
        )
        self.assertEqual(labels, "question|CITATIONS: NONE")

    def test_fortran_sampling_matches_python_reference_when_available(self):
        if not shutil.which("gfortran"):
            self.skipTest("gfortran is unavailable")
        flight_time = 2 * 20 * math.sin(math.pi / 4) / 9.81
        actual = math_sidecar.fortran_projectile_samples(
            20.0, 45.0, 9.81, flight_time, 60,
        )
        expected = math_sidecar.projectile_samples_reference(
            20.0, 45.0, 9.81, flight_time, 60,
        )
        for observed, reference in zip(actual, expected):
            self.assertTrue(math.isclose(observed[0], reference[0],
                                         rel_tol=1e-12, abs_tol=1e-12))
            self.assertTrue(math.isclose(observed[1], reference[1],
                                         rel_tol=1e-12, abs_tol=1e-12))

    def test_fortran_projectile_state_matches_apex_witness(self):
        if not shutil.which("gfortran"):
            self.skipTest("gfortran is unavailable")
        speed, angle, gravity = 20.0, 45.0, 9.81
        apex_time = speed * math.sin(math.radians(angle)) / gravity
        x, y, velocity_x, velocity_y = math_sidecar.fortran_projectile_state(
            0.0, 0.0, speed, angle, gravity, apex_time,
        )
        self.assertAlmostEqual(x, speed**2 / (2 * gravity), places=12)
        self.assertAlmostEqual(y, speed**2 / (4 * gravity), places=12)
        self.assertAlmostEqual(velocity_x, speed / math.sqrt(2), places=12)
        self.assertAlmostEqual(velocity_y, 0.0, places=12)
        with self.assertRaisesRegex(ValueError, "refused"):
            math_sidecar.fortran_projectile_state(
                0.0, 0.0, 20.0, 45.0, 9.81, 601.0,
            )


if __name__ == "__main__":
    unittest.main()
