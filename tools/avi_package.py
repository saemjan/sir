"""Package Rust-rendered RGB frames and local PCM narration as uncompressed AVI."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import struct
import tempfile
import wave

MAX_VIDEO_BYTES = 64_000_000
MAX_AUDIO_RATE = 48_000


def _chunk(tag: bytes, payload: bytes) -> bytes:
    if len(tag) != 4 or len(payload) > 0xFFFFFFFF:
        raise ValueError("AVI chunk exceeds the supported RIFF bounds")
    return tag + struct.pack("<I", len(payload)) + payload + (
        b"\0" if len(payload) & 1 else b"")


def _list(list_type: bytes, payload: bytes) -> bytes:
    return _chunk(b"LIST", list_type + payload)


def _stream_header(stream_type: bytes, handler: bytes, scale: int, rate: int,
                   length: int, buffer_size: int, sample_size: int,
                   rect: tuple[int, int, int, int] = (0, 0, 0, 0)) -> bytes:
    return struct.pack(
        "<4s4sIHHIIIIIIIIhhhh",
        stream_type, handler, 0, 0, 0, 0, scale, rate, 0, length,
        buffer_size, 0xFFFFFFFF, sample_size, *rect,
    )


def _read_narration(path: Path, duration_seconds: int) -> tuple[int, bytes]:
    try:
        with wave.open(str(path), "rb") as source:
            channels = source.getnchannels()
            sample_width = source.getsampwidth()
            sample_rate = source.getframerate()
            frame_count = source.getnframes()
            payload = source.readframes(frame_count)
    except (OSError, EOFError, wave.Error) as exc:
        raise ValueError(f"cannot read narration WAV: {exc}") from exc
    if channels != 1 or sample_width != 2:
        raise ValueError("narration must be mono PCM16 WAV")
    if not 8_000 <= sample_rate <= MAX_AUDIO_RATE or frame_count < 1:
        raise ValueError("narration WAV has an unsupported sample rate or is empty")
    if len(payload) != frame_count * sample_width:
        raise ValueError("narration WAV ended before its declared audio frames")
    target_frames = sample_rate * duration_seconds
    if frame_count > target_frames:
        raise ValueError(
            f"narration is longer than the {duration_seconds}-second preview")
    return sample_rate, payload + bytes((target_frames - frame_count) * sample_width)


def package_avi(raw_frames: Path, narration_wav: Path, output: Path, *,
                width: int = 480, height: int = 270, fps: int = 12,
                duration_seconds: int = 10) -> dict:
    if (any(isinstance(value, bool) or not isinstance(value, int)
            for value in (width, height, fps, duration_seconds))
            or width < 1 or height < 1 or fps < 1 or duration_seconds < 1
            or width > 1920 or height > 1080 or fps > 60
            or duration_seconds > 600):
        raise ValueError("AVI profile exceeds supported dimensions or duration")
    frame_count = fps * duration_seconds
    rgb_row_bytes = width * 3
    avi_row_bytes = (rgb_row_bytes + 3) & ~3
    frame_bytes = avi_row_bytes * height
    video_bytes = frame_bytes * frame_count
    raw_bytes = rgb_row_bytes * height * frame_count
    if video_bytes > MAX_VIDEO_BYTES:
        raise ValueError(f"uncompressed AVI exceeds the {MAX_VIDEO_BYTES}-byte limit")
    raw_frames = Path(raw_frames)
    if raw_frames.stat().st_size != raw_bytes:
        raise ValueError(
            f"raw renderer output must contain exactly {frame_count} RGB frames")
    frames = raw_frames.read_bytes()
    if len(frames) != raw_bytes:
        raise ValueError("raw renderer output changed while being read")
    sample_rate, audio = _read_narration(Path(narration_wav), duration_seconds)
    total_samples = len(audio) // 2
    max_audio_chunk = (sample_rate + fps - 1) // fps * 2

    video_format = struct.pack(
        "<IiiHHIIiiII",         40, width, height, 1, 24, 0, frame_bytes,
        0, 0, 0, 0,
    )
    audio_format = struct.pack(
        "<HHIIHHH", 1, 1, sample_rate, sample_rate * 2, 2, 16, 0,
    )
    main_header = struct.pack(
        "<14I", 1_000_000 // fps,
        frame_bytes * fps + sample_rate * 2, 0, 0x110, frame_count, 0, 2,
        max(frame_bytes, max_audio_chunk), width, height, 0, 0, 0, 0,
    )
    video_header = _stream_header(
        b"vids", b"DIB ", 1, fps, frame_count, frame_bytes, 0,
        (0, 0, width, height),
    )
    audio_header = _stream_header(
        b"auds", b"\0\0\0\0", 2, sample_rate * 2, total_samples,
        max_audio_chunk, 2,
    )
    video_stream = _list(
        b"strl", _chunk(b"strh", video_header) + _chunk(b"strf", video_format))
    audio_stream = _list(
        b"strl", _chunk(b"strh", audio_header) + _chunk(b"strf", audio_format))
    headers = _list(
        b"hdrl",
        _chunk(b"avih", main_header) + video_stream + audio_stream,
    )

    media_chunks = bytearray()
    index_entries = []
    audio_frame_start = 0
    for frame_index in range(frame_count):
        frame_start = frame_index * rgb_row_bytes * height
        rgb = frames[frame_start:frame_start + rgb_row_bytes * height]
        bgr_bottom_up = bytearray(frame_bytes)
        for row in range(height):
            source_start = (height - 1 - row) * rgb_row_bytes
            target_start = row * avi_row_bytes
            for column in range(width):
                source_offset = source_start + column * 3
                target_offset = target_start + column * 3
                bgr_bottom_up[target_offset:target_offset + 3] = (
                    rgb[source_offset + 2], rgb[source_offset + 1],
                    rgb[source_offset],
                )
        video_payload = bytes(bgr_bottom_up)
        video_offset = 4 + len(media_chunks)
        video_chunk = _chunk(b"00db", video_payload)
        media_chunks.extend(video_chunk)
        index_entries.append((b"00db", 0x10, video_offset, len(video_payload)))

        audio_end = (frame_index + 1) * sample_rate // fps
        audio_payload = audio[audio_frame_start * 2:audio_end * 2]
        audio_offset = 4 + len(media_chunks)
        audio_chunk = _chunk(b"01wb", audio_payload)
        media_chunks.extend(audio_chunk)
        index_entries.append((b"01wb", 0, audio_offset, len(audio_payload)))
        audio_frame_start = audio_end

    movi = _list(b"movi", bytes(media_chunks))
    index_payload = b"".join(
        struct.pack("<4sIII", *entry) for entry in index_entries)
    avi = _chunk(b"RIFF", b"AVI " + headers + movi + _chunk(b"idx1", index_payload))
    output = Path(output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    staged_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
                prefix=f".{output.name}.", suffix=".tmp",
                dir=output.parent, delete=False) as staged:
            staged_path = Path(staged.name)
            staged.write(avi)
            staged.flush()
            os.fsync(staged.fileno())
        os.replace(staged_path, output)
    except OSError:
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)
        raise
    return {
        "format": "AVI 1.0, uncompressed BGR24 and PCM16 mono",
        "width": width,
        "height": height,
        "fps": fps,
        "duration_sec": duration_seconds,
        "audio_sample_rate": sample_rate,
        "bytes": len(avi),
        "sha256": hashlib.sha256(avi).hexdigest(),
    }
