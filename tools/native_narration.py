#!/usr/bin/env python3
"""Synthesize a local narration WAV with eSpeak NG or eSpeak."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

MAX_SCRIPT_CHARS = 5000
MAX_DURATION_SECONDS = 600


def synthesize(script: str, output: Path, *, voice: str = "en",
               speed: int = 175, timeout: int = 120) -> dict:
    if not isinstance(script, str) or not script.strip():
        raise ValueError("narration script must not be empty")
    if len(script) > MAX_SCRIPT_CHARS:
        raise ValueError(f"narration script exceeds {MAX_SCRIPT_CHARS} characters")
    if not isinstance(voice, str) or not re.fullmatch(r"[A-Za-z0-9_-]{2,32}", voice):
        raise ValueError("voice must be a short eSpeak voice identifier")
    if isinstance(speed, bool) or not isinstance(speed, int) or not 80 <= speed <= 450:
        raise ValueError("speech speed must be an integer between 80 and 450")
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout < 1:
        raise ValueError("timeout must be a positive integer")
    executable = shutil.which("espeak-ng") or shutil.which("espeak")
    if not executable:
        raise RuntimeError(
            "local narration requires espeak-ng or espeak; no text is sent "
            "to a hosted service")
    try:
        result = subprocess.run(
            [executable, "-v", voice, "-s", str(speed), "--stdout", "--stdin"],
            input=script.encode("utf-8"),
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"local speech synthesis exceeded {timeout} seconds") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"{Path(executable).name} failed ({result.returncode}): "
            f"{detail[-1000:]}")
    try:
        with wave.open(io.BytesIO(result.stdout), "rb") as audio:
            if (audio.getnchannels(), audio.getsampwidth()) != (1, 2):
                raise ValueError("local speech engine must produce mono PCM16 WAV")
            sample_rate = audio.getframerate()
            frame_count = audio.getnframes()
            if sample_rate < 8000 or sample_rate > 48000 or frame_count < 1:
                raise ValueError("local speech engine produced invalid WAV timing")
            duration = frame_count / sample_rate
            if duration > MAX_DURATION_SECONDS:
                raise ValueError(
                    f"generated narration exceeds {MAX_DURATION_SECONDS} seconds")
    except (wave.Error, EOFError) as exc:
        raise RuntimeError("local speech engine did not produce a valid WAV") from exc

    output = Path(output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    staged_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
                prefix=f".{output.name}.", suffix=".tmp",
                dir=output.parent, delete=False) as staged:
            staged_path = Path(staged.name)
            staged.write(result.stdout)
            staged.flush()
            os.fsync(staged.fileno())
        os.replace(staged_path, output)
    except OSError:
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)
        raise
    return {
        "backend": Path(executable).name,
        "mode": "local_offline",
        "voice": voice,
        "speed": speed,
        "sample_rate": sample_rate,
        "duration_sec": round(duration, 3),
        "sha256": hashlib.sha256(result.stdout).hexdigest(),
        "path": str(output),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--voice", default="en")
    parser.add_argument("--speed", type=int, default=175)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args(argv)
    try:
        script = args.script.read_text(encoding="utf-8")
        print(json.dumps(synthesize(
            script, args.output, voice=args.voice, speed=args.speed,
            timeout=args.timeout,
        ), ensure_ascii=False))
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[narration] {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
