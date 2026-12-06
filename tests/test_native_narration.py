import io
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tools.native_narration import synthesize


def _wav_bytes():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(22050)
        audio.writeframes(b"\x01\x00" * 2205)
    return buffer.getvalue()


class NativeNarrationTests(unittest.TestCase):
    def test_synthesizes_locally_and_writes_validated_wav(self):
        payload = _wav_bytes()
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "voice.wav"
            with patch("tools.native_narration.shutil.which",
                       side_effect=lambda name: "/usr/bin/espeak-ng"
                       if name == "espeak-ng" else None), \
                    patch("tools.native_narration.subprocess.run",
                          return_value=SimpleNamespace(
                              stdout=payload, stderr=b"", returncode=0)) as run:
                receipt = synthesize("A local lesson.", output)

            self.assertEqual(receipt["mode"], "local_offline")
            self.assertEqual(receipt["duration_sec"], 0.1)
            self.assertEqual(output.read_bytes(), payload)
            self.assertEqual(run.call_args.kwargs["input"], b"A local lesson.")
            self.assertIn("--stdin", run.call_args.args[0])

    def test_missing_local_engine_fails_without_creating_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "voice.wav"
            with patch("tools.native_narration.shutil.which", return_value=None):
                with self.assertRaisesRegex(RuntimeError, "requires espeak"):
                    synthesize("Local words.", output)
            self.assertFalse(output.exists())

    def test_rejects_non_mono_pcm16_engine_output(self):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as audio:
            audio.setnchannels(2)
            audio.setsampwidth(2)
            audio.setframerate(22050)
            audio.writeframes(b"\0\0\0\0")
        with tempfile.TemporaryDirectory() as temporary, \
                patch("tools.native_narration.shutil.which",
                      return_value="/usr/bin/espeak"), \
                patch("tools.native_narration.subprocess.run",
                      return_value=SimpleNamespace(
                          stdout=buffer.getvalue(), stderr=b"", returncode=0)):
            with self.assertRaisesRegex(ValueError, "mono PCM16"):
                synthesize("Local words.", Path(temporary) / "voice.wav")
