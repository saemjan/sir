#!/usr/bin/env python3
"""Build a deterministic, original procedural soundtrack for the preview."""
from __future__ import annotations

import array
import hashlib
import math
import os
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import sound_design
import soundscape

SAMPLE_RATE = sound_design.SAMPLE_RATE
PEAK_LIMIT = 0.5
DURATION_MS = 10_000


def _read_mono_pcm16(path: Path) -> list[int]:
    with wave.open(str(path), "rb") as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (
                1, 2, SAMPLE_RATE):
            raise RuntimeError(f"generated sound has unexpected WAV format: {path}")
        frames = source.getnframes()
        raw = source.readframes(frames)
    samples = array.array("h")
    samples.frombytes(raw)
    if os.sys.byteorder != "little":
        samples.byteswap()
    return samples.tolist()


def create_preview_soundtrack(
        output: Path, duration_ms: int = 10_000,
        sync_points: tuple[str, str, str] = ("launch", "apex", "ending")) -> dict:
    if duration_ms != DURATION_MS:
        raise ValueError("preview soundtrack duration must be exactly 10 seconds")
    if (len(sync_points) != 3
            or any(not isinstance(point, str) or not point for point in sync_points)):
        raise ValueError("soundtrack requires three non-empty synchronization labels")
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="qcos-audio-", dir=output.parent) as temp:
        temp_dir = Path(temp)
        pad_path = temp_dir / "pad.wav"
        soundscape.create_pad_wav(
            duration_ms / 1000.0, str(pad_path), sample_rate=SAMPLE_RATE, seed=7,
        )
        mixed = array.array("d", [0.0]) * round(SAMPLE_RATE * duration_ms / 1000)
        for index, sample in enumerate(_read_mono_pcm16(pad_path)):
            mixed[index] += sample / 32768.0

        cue_events = [
            {"cue": "whoosh", "offset_ms": 0, "gain": 0.16, "seed": 11,
             "sync_point": sync_points[0]},
            {"cue": "chime", "offset_ms": duration_ms // 2, "gain": 0.12,
             "seed": 23, "sync_point": sync_points[1]},
            {"cue": "chime", "offset_ms": max(0, duration_ms - 750),
             "gain": 0.10, "seed": 37, "sync_point": sync_points[2]},
        ]
        for event in cue_events:
            cue_name = event["cue"]
            cue_path = sound_design.design_cue(
                cue_name, seed=event["seed"], cache_dir=temp_dir / "cues",
            )
            samples = _read_mono_pcm16(cue_path)
            offset = round(SAMPLE_RATE * event["offset_ms"] / 1000)
            for index, sample in enumerate(samples):
                target = offset + index
                if target >= len(mixed):
                    break
                mixed[target] += sample / 32768.0 * event["gain"]

        peak = max((abs(sample) for sample in mixed), default=0.0)
        if not math.isfinite(peak):
            raise RuntimeError("soundtrack mixer produced non-finite samples")
        gain = min(1.0, PEAK_LIMIT / peak) if peak else 1.0
        pcm = array.array(
            "h",
            (max(-32767, min(32767, round(sample * gain * 32767)))
             for sample in mixed),
        )
        if os.sys.byteorder != "little":
            pcm.byteswap()
        staged = temp_dir / "soundtrack.wav"
        with wave.open(str(staged), "wb") as target:
            target.setnchannels(1)
            target.setsampwidth(2)
            target.setframerate(SAMPLE_RATE)
            target.writeframes(pcm.tobytes())
        os.replace(staged, output)

    return {
        "path": str(output),
        "sample_rate": SAMPLE_RATE,
        "channels": 1,
        "duration_ms": duration_ms,
        "format": "PCM16 WAV",
        "pad_seed": 7,
        "cue_events": cue_events,
        "design": "seeded ambient pad with original whoosh and chime cues",
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
