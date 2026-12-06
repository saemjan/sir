import struct
import tempfile
import unittest
import wave
from pathlib import Path

from tools.avi_package import package_avi


def _chunks(data, start, end):
    offset = start
    while offset < end:
        tag = data[offset:offset + 4]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        payload_start = offset + 8
        payload_end = payload_start + size
        yield tag, payload_start, payload_end
        offset = payload_end + (size & 1)
    if offset != end:
        raise AssertionError("invalid RIFF alignment")


class AviPackageTests(unittest.TestCase):
    def test_packages_rgb_frames_and_padded_pcm_as_indexed_avi(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / "frames.rgb"
            raw.write_bytes(bytes([
                255, 0, 0, 0, 255, 0,
                0, 0, 255, 255, 255, 255,
            ]))
            narration = root / "voice.wav"
            with wave.open(str(narration), "wb") as audio:
                audio.setnchannels(1)
                audio.setsampwidth(2)
                audio.setframerate(8000)
                audio.writeframes(struct.pack("<h", 1000))
            output = root / "preview.avi"

            receipt = package_avi(
                raw, narration, output, width=2, height=1, fps=2,
                duration_seconds=1,
            )

            data = output.read_bytes()
            self.assertEqual(receipt["format"].split(",")[0], "AVI 1.0")
            self.assertEqual(data[:4], b"RIFF")
            self.assertEqual(struct.unpack_from("<I", data, 4)[0], len(data) - 8)
            self.assertEqual(data[8:12], b"AVI ")
            top = list(_chunks(data, 12, len(data)))
            movi = next(chunk for chunk in top if chunk[0] == b"LIST"
                        and data[chunk[1]:chunk[1] + 4] == b"movi")
            media = list(_chunks(data, movi[1] + 4, movi[2]))
            self.assertEqual([item[0] for item in media],
                             [b"00db", b"01wb", b"00db", b"01wb"])
            self.assertEqual(data[media[0][1]:media[0][2]],
                             bytes([0, 0, 255, 0, 255, 0, 0, 0]))
            self.assertEqual(data[media[2][1]:media[2][2]],
                             bytes([255, 0, 0, 255, 255, 255, 0, 0]))
            self.assertEqual(media[1][2] - media[1][1], 8000)
            self.assertEqual(media[3][2] - media[3][1], 8000)
            index = next(chunk for chunk in top if chunk[0] == b"idx1")
            self.assertEqual(index[2] - index[1], 4 * 16)

    def test_refuses_audio_longer_than_video_without_writing_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / "frames.rgb"
            raw.write_bytes(bytes(3))
            narration = root / "voice.wav"
            with wave.open(str(narration), "wb") as audio:
                audio.setnchannels(1)
                audio.setsampwidth(2)
                audio.setframerate(8000)
                audio.writeframes(bytes(8001 * 2))
            output = root / "preview.avi"

            with self.assertRaisesRegex(ValueError, "longer than"):
                package_avi(
                    raw, narration, output, width=1, height=1, fps=1,
                    duration_seconds=1,
                )

            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
