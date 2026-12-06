import os
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRAME_COUNT = 48
VIDEO_FRAME_BYTES = 320 * 180 * 3
AUDIO_FRAME_BYTES = 2000 * 2


def chunks(data, start, end):
    offset = start
    while offset < end:
        if offset + 8 > end:
            raise AssertionError("truncated AVI chunk header")
        tag = data[offset:offset + 4]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        payload_start = offset + 8
        payload_end = payload_start + size
        if payload_end > end:
            raise AssertionError("AVI chunk exceeds parent boundary")
        yield tag, payload_start, payload_end
        offset = payload_end + (size & 1)
    if offset != end:
        raise AssertionError("invalid AVI chunk alignment")


def list_contents(data, payload_start, payload_end, expected_type):
    if payload_end - payload_start < 4:
        raise AssertionError("truncated AVI LIST type")
    if data[payload_start:payload_start + 4] != expected_type:
        raise AssertionError("unexpected AVI LIST type")
    return list(chunks(data, payload_start + 4, payload_end))


def stream_format(data, stream_list):
    children = list_contents(data, stream_list[1], stream_list[2], b"strl")
    stream_header = next(chunk for chunk in children if chunk[0] == b"strh")
    stream_format_chunk = next(chunk for chunk in children if chunk[0] == b"strf")
    return (
        data[stream_header[1]:stream_header[2]],
        data[stream_format_chunk[1]:stream_format_chunk[2]],
    )


class C17MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configured_demo = os.environ.get("QCOS_MEDIA_DEMO")
        cls.temp_dir = None
        if configured_demo:
            cls.demo = Path(configured_demo)
            return

        compiler = (shutil.which("cc") or shutil.which("gcc") or
                    shutil.which("clang"))
        if not compiler:
            raise unittest.SkipTest("a C compiler is required for media tests")
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="qcos-media-test-")
        cls.demo = Path(cls.temp_dir.name) / "qcos_media_demo"
        subprocess.run(
            [compiler, "-std=c17", "-Wall", "-Wextra", "-Werror", "-pedantic",
             "-I", str(ROOT / "core/c17"),
             str(ROOT / "core/c17/scene.c"),
             str(ROOT / "core/c17/media_demo.c"), "-o", str(cls.demo)],
            check=True, capture_output=True, text=True,
        )

    @classmethod
    def tearDownClass(cls):
        if cls.temp_dir is not None:
            cls.temp_dir.cleanup()

    def test_demo_is_deterministic_video_with_pcm_audio(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            first = Path(temporary_directory) / "first.avi"
            second = Path(temporary_directory) / "second.avi"
            subprocess.run([self.demo, first], check=True, capture_output=True)
            subprocess.run([self.demo, second], check=True, capture_output=True)
            data = first.read_bytes()
            self.assertEqual(data, second.read_bytes())

        self.assertEqual(data[:4], b"RIFF")
        self.assertEqual(struct.unpack_from("<I", data, 4)[0], len(data) - 8)
        self.assertEqual(data[8:12], b"AVI ")
        top_level = list(chunks(data, 12, len(data)))
        header_list = next(chunk for chunk in top_level if chunk[0] == b"LIST")
        header_chunks = list_contents(data, header_list[1], header_list[2], b"hdrl")
        main_header = next(chunk for chunk in header_chunks if chunk[0] == b"avih")
        main_values = struct.unpack(
            "<14I", data[main_header[1]:main_header[2]]
        )
        self.assertEqual(main_values[4], FRAME_COUNT)
        self.assertEqual((main_values[8], main_values[9]), (320, 180))
        self.assertEqual(main_values[6], 2)
        self.assertEqual(main_values[3], 0x110)

        stream_lists = [
            chunk for chunk in header_chunks
            if chunk[0] == b"LIST"
        ]
        self.assertEqual(len(stream_lists), 2)
        video_header, video_format = stream_format(data, stream_lists[0])
        audio_header, audio_format = stream_format(data, stream_lists[1])
        self.assertEqual(video_header[:8], b"vidsDIB ")
        self.assertEqual(struct.unpack_from("<I", video_header, 32)[0], FRAME_COUNT)
        self.assertEqual(
            struct.unpack_from("<IiiHHII", video_format),
            (40, 320, 180, 1, 24, 0, VIDEO_FRAME_BYTES),
        )
        self.assertEqual(audio_header[:4], b"auds")
        self.assertEqual(struct.unpack_from("<I", audio_header, 32)[0],
                         FRAME_COUNT * 2000)
        self.assertEqual(struct.unpack_from("<HHIIHH", audio_format),
                         (1, 1, 48000, 96000, 2, 16))

        movi = next(
            chunk for chunk in top_level
            if chunk[0] == b"LIST" and
            data[chunk[1]:chunk[1] + 4] == b"movi"
        )
        media_chunks = list_contents(data, movi[1], movi[2], b"movi")
        video = [chunk for chunk in media_chunks if chunk[0] == b"00db"]
        audio = [chunk for chunk in media_chunks if chunk[0] == b"01wb"]
        self.assertEqual(len(video), FRAME_COUNT)
        self.assertEqual(len(audio), FRAME_COUNT)
        self.assertTrue(all(chunk[2] - chunk[1] == VIDEO_FRAME_BYTES
                            for chunk in video))
        self.assertTrue(all(chunk[2] - chunk[1] == AUDIO_FRAME_BYTES
                            for chunk in audio))
        self.assertNotEqual(data[video[0][1]:video[0][2]],
                            data[video[-1][1]:video[-1][2]])
        samples = struct.unpack(
            "<2000h", data[audio[0][1]:audio[0][2]]
        )
        self.assertGreater(max(samples), 10000)
        self.assertLess(min(samples), -10000)

        index = next(chunk for chunk in top_level if chunk[0] == b"idx1")
        self.assertEqual(index[2] - index[1], FRAME_COUNT * 2 * 16)
        for index_number, chunk in enumerate(media_chunks):
            entry = struct.unpack_from("<4sIII", data,
                                       index[1] + index_number * 16)
            chunk_header_offset = chunk[1] - 8
            self.assertEqual(entry[0], chunk[0])
            self.assertEqual(entry[2], chunk_header_offset - movi[1])
            self.assertEqual(entry[3], chunk[2] - chunk[1])


if __name__ == "__main__":
    unittest.main()
