#!/usr/bin/env python3
"""Temporary third-party renderer for QCOS lesson previews."""
from __future__ import annotations

import hashlib
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

WIDTH = 480
HEIGHT = 854
FPS = 12
AUDIO_RATE = 22050
BACKGROUND = (12, 19, 34)
GRID = (35, 49, 68)
MINT = (86, 230, 190)
GOLD = (255, 204, 102)
WHITE = (238, 243, 250)
MUTED = (155, 172, 190)

INSIGHTS = (
    "One object. Two motions.",
    "Same clock. Separate axes.",
    "Horizontal speed stays constant.",
    "Gravity bends the vertical motion.",
    "Remove time: the path is a parabola.",
    "A useful model has useful limits.",
)


def _font(size: int, bold: bool = False):
    from PIL import ImageFont

    candidates = (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
         if bold else
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _text(draw, xy, text, font, fill, anchor=None):
    draw.text(xy, text, font=font, fill=fill, anchor=anchor)


def _fit_font(draw, text: str, size: int, max_width: int, *, bold: bool,
              minimum: int = 12):
    font = _font(size, bold)
    while draw.textbbox((0, 0), text, font=font)[2] > max_width and size > minimum:
        size -= 1
        font = _font(size, bold)
    return font


def _trajectory(manifest: dict) -> tuple[float, float, float]:
    visual = next(
        (item for item in manifest.get("visuals", [])
         if item.get("type") == "projectile_motion"),
        {},
    )
    speed = float(visual.get("v0", 20))
    angle = math.radians(float(visual.get("angle", 45)))
    gravity = float(visual.get("g", 9.81))
    if (not all(math.isfinite(value) for value in (speed, angle, gravity))
            or speed <= 0 or gravity <= 0 or not 0 < angle < math.pi / 2):
        raise ValueError("projectile preview needs v0>0, g>0, and 0<angle<90")
    flight = 2 * speed * math.sin(angle) / gravity
    distance = speed * speed * math.sin(2 * angle) / gravity
    height = speed * speed * math.sin(angle) ** 2 / (2 * gravity)
    return distance, height, flight


def _draw_frame(manifest: dict, segment_index: int, segment_progress: float,
                overall_progress: float, frame_index: int):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    title_font = _fit_font(draw, manifest["title"], 28, WIDTH - 64, bold=True,
                           minimum=17)
    body_font = _font(16)
    label_font = _font(13, bold=True)

    _text(draw, (32, 30), "QCOS  /  PHYSICS", label_font, MINT)
    _text(draw, (32, 58), manifest["title"], title_font, WHITE)
    tagline_font = _fit_font(draw, manifest["tagline"], 16, WIDTH - 64,
                             bold=False, minimum=12)
    _text(draw, (32, 103), manifest["tagline"], tagline_font, MUTED)
    draw.line((32, 140, WIDTH - 32, 140), fill=GRID, width=2)

    index = min(segment_index, len(INSIGHTS) - 1)
    _text(draw, (32, 165), f"IDEA {index + 1:02d}", label_font, GOLD)
    section_font = _fit_font(draw, INSIGHTS[index], 25, WIDTH - 64,
                             bold=True, minimum=16)
    _text(draw, (32, 193), INSIGHTS[index], section_font, WHITE)

    x0, y0, x1, y1 = 56, 292, WIDTH - 48, 654
    for tick in range(5):
        x = x0 + (x1 - x0) * tick / 4
        draw.line((x, y0, x, y1), fill=GRID, width=1)
        y = y0 + (y1 - y0) * tick / 4
        draw.line((x0, y, x1, y), fill=GRID, width=1)
    draw.line((x0, y1, x1, y1), fill=MUTED, width=2)
    draw.line((x0, y1, x0, y0), fill=MUTED, width=2)

    distance, height, flight = _trajectory(manifest)
    scale_height = max(height * 1.3, 0.1)
    path = []
    for sample in range(81):
        fraction = sample / 80
        x = distance * fraction
        y = max(0.0, 4 * height * fraction * (1 - fraction))
        px = x0 + (x / distance) * (x1 - x0)
        py = y1 - (y / scale_height) * (y1 - y0)
        path.append((round(px), round(py)))

    visible_fraction = min(
        1.0,
        (segment_index + segment_progress) / max(1, len(manifest["segments"])),
        max(0.16, overall_progress * 1.1),
    )
    visible_count = max(2, round(visible_fraction * (len(path) - 1)))
    draw.line(path[:visible_count], fill=MINT, width=5, joint="curve")
    particle_progress = visible_fraction
    particle = path[round(particle_progress * (len(path) - 1))]
    radius = 11 + round(2 * math.sin(frame_index / 7))
    draw.ellipse(
        (particle[0] - radius, particle[1] - radius,
         particle[0] + radius, particle[1] + radius),
        fill=GOLD, outline=WHITE, width=2,
    )
    draw.ellipse((x0 - 4, y1 - 4, x0 + 4, y1 + 4), fill=WHITE)
    _text(draw, (x0, y1 + 13), "launch", label_font, MUTED)
    _text(draw, (x1, y1 + 13), "range", label_font, MUTED, anchor="ra")
    _text(draw, (x0 + 3, y0 - 22), "height", label_font, MUTED)

    card_top, card_bottom = 705, 812
    draw.rounded_rectangle(
        (30, card_top, WIDTH - 30, card_bottom),
        radius=16, fill=(23, 34, 52), outline=GRID, width=2,
    )
    equation_lines = (
        ["x(t) = v0 cos(theta) t"]
        if index == 2 else
        ["y(t) = y0 + v0 sin(theta)t - 1/2 gt^2"]
        if index == 3 else
        ["x(t) and y(t) share the same t"]
        if index == 1 else
        ["y(x) = x tan(theta) -", "g x^2 / (2 v0^2 cos^2(theta))"]
        if index == 4 else
        ["Ideal model: uniform g, no air drag"]
        if index == 5 else
        ["horizontal + vertical = one trajectory"]
    )
    equation_size = 17 if len(equation_lines) == 1 else 14
    for line_index, line in enumerate(equation_lines):
        equation_font = _fit_font(
            draw, line, equation_size, WIDTH - 84, bold=True, minimum=11)
        _text(draw, (WIDTH // 2, card_top + 20 + line_index * 22), line,
              equation_font, MINT, anchor="ma")
    phase = manifest["segments"][min(segment_index,
                                      len(manifest["segments"]) - 1)]
    source_ids = ", ".join(phase["source_ids"])
    _text(draw, (WIDTH // 2, card_top + 63),
          f"EVIDENCE: {source_ids[:38]}", label_font, MUTED, anchor="ma")
    _text(draw, (32, 829), "Original QCOS visual • model, not reality",
          label_font, MUTED)
    return image


def _convert_mp3(ffmpeg: str, mp3: Path, wav_path: Path) -> bytes:
    subprocess.run(
        [ffmpeg, "-y", "-nostdin", "-hide_banner", "-loglevel", "error",
         "-i", str(mp3), "-ar", str(AUDIO_RATE), "-ac", "1",
         "-c:a", "pcm_s16le", str(wav_path)],
        check=True, capture_output=True, timeout=90,
    )
    with wave.open(str(wav_path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (
                1, 2, AUDIO_RATE):
            raise RuntimeError("external TTS conversion returned unexpected WAV format")
        return audio.readframes(audio.getnframes())


def _write_wav(path: Path, payload: bytes) -> float:
    with wave.open(str(path), "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(AUDIO_RATE)
        target.writeframes(payload)
    return len(payload) / (AUDIO_RATE * 2)


def _write_srt(manifest: dict, timings: list[tuple[float, float]],
               path: Path) -> None:
    def stamp(seconds):
        milliseconds = round(seconds * 1000)
        hours, milliseconds = divmod(milliseconds, 3_600_000)
        minutes, milliseconds = divmod(milliseconds, 60_000)
        secs, milliseconds = divmod(milliseconds, 1000)
        return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"

    cues = []
    for index, (segment, (start, end)) in enumerate(
            zip(manifest["segments"], timings), start=1):
        cues.append(
            f"{index}\n{stamp(start)} --> {stamp(end)}\n"
            f"{segment['narration']}\n"
        )
    path.write_text("\n".join(cues), encoding="utf-8")


def render_external_preview(manifest: dict, output_dir: Path) -> dict:
    """Render a portrait draft using Pillow, gTTS, and bundled FFmpeg."""
    from gtts import gTTS
    import imageio_ffmpeg

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if (len(manifest.get("visuals", [])) != 1
            or manifest["visuals"][0].get("type") != "projectile_motion"):
        raise ValueError(
            "external preview currently supports exactly one projectile_motion visual")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    segment_timings: list[tuple[float, float]] = []
    voice_blocks = []
    elapsed = 0.0
    with tempfile.TemporaryDirectory(prefix="qcos-external-",
                                     dir=output_dir) as temporary:
        temp = Path(temporary)
        for index, segment in enumerate(manifest["segments"]):
            mp3 = temp / f"voice-{index:02}.mp3"
            wav_path = temp / f"voice-{index:02}.wav"
            try:
                gTTS(text=segment["narration"], lang=manifest["language"],
                     timeout=30).save(str(mp3))
            except Exception as error:
                raise RuntimeError(
                    f"Google Translate TTS failed for segment "
                    f"{segment['id']}: {error}") from error
            block = _convert_mp3(ffmpeg, mp3, wav_path)
            duration = len(block) / (AUDIO_RATE * 2)
            voice_blocks.append(block)
            segment_timings.append((elapsed, elapsed + duration))
            elapsed += duration
            silence = bytes(round(AUDIO_RATE * 0.18) * 2)
            voice_blocks.append(silence)
            elapsed += len(silence) / (AUDIO_RATE * 2)
        voice_wav = temp / "voice.wav"
        voice_duration = _write_wav(voice_wav, b"".join(voice_blocks))
        target_duration = float(manifest["target_duration_sec"])
        deviation = abs(voice_duration - target_duration) / target_duration
        if deviation > 0.20:
            raise RuntimeError(
                f"generated narration duration {voice_duration:.1f}s differs "
                f"from requested {target_duration:.1f}s by more than 20%")
        segment_timings = [
            (start, min(end, voice_duration))
            for start, end in segment_timings
        ]

        import soundscape

        pad_wav = temp / "ambience.wav"
        soundscape.create_pad_wav(
            voice_duration, str(pad_wav), sample_rate=AUDIO_RATE, seed=7,
        )
        video_path = output_dir / f"{manifest['video_id']}.mp4"
        command = [
            ffmpeg, "-y", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size",
            f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS), "-i", "pipe:0",
            "-i", str(voice_wav), "-i", str(pad_wav),
            "-filter_complex",
            "[1:a]volume=1.0[voice];[2:a]volume=0.15[pad];"
            "[voice][pad]amix=inputs=2:duration=first:dropout_transition=2,"
            "alimiter=limit=0.95[a]",
            "-map", "0:v:0", "-map", "[a]", "-t", f"{voice_duration:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(video_path),
        ]
        process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        assert process.stdin is not None
        frame_count = math.ceil(voice_duration * FPS)
        try:
            for frame_index in range(frame_count):
                time_sec = frame_index / FPS
                segment_index = next(
                    (i for i, (_start, end) in enumerate(segment_timings)
                     if time_sec <= end),
                    len(segment_timings) - 1,
                )
                start, end = segment_timings[segment_index]
                segment_progress = min(
                    1.0, max(0.0, (time_sec - start) / max(0.01, end - start)))
                image = _draw_frame(
                    manifest, segment_index, segment_progress,
                    time_sec / voice_duration, frame_index,
                )
                process.stdin.write(image.tobytes())
            process.stdin.close()
            error = process.stderr.read() if process.stderr else b""
            return_code = process.wait(timeout=300)
        except BaseException:
            if process.poll() is None:
                process.kill()
                process.wait()
            raise
        if return_code:
            raise RuntimeError(
                f"FFmpeg failed ({return_code}): "
                f"{error.decode('utf-8', errors='replace')[-3000:]}")
        if not video_path.is_file() or video_path.stat().st_size < 1024:
            raise RuntimeError("external renderer produced no valid MP4")
        probe = subprocess.run(
            [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error",
             "-i", str(video_path), "-map", "0:v:0", "-map", "0:a:0",
             "-f", "null", "-"],
            check=False, capture_output=True, timeout=180,
        )
        if probe.returncode:
            raise RuntimeError(
                "FFmpeg could not decode the completed audio/video streams: "
                + probe.stderr.decode("utf-8", errors="replace")[-3000:])

    _write_srt(manifest, segment_timings, output_dir / "captions.srt")
    digest = hashlib.sha256(video_path.read_bytes()).hexdigest()
    return {
        "backend": "Pillow + gTTS + imageio-ffmpeg",
        "third_party_tts_service": "Google Translate TTS",
        "video": video_path.name,
        "video_sha256": digest,
        "video_bytes": video_path.stat().st_size,
        "duration_sec": round(voice_duration, 3),
        "fps": FPS,
        "resolution": f"{WIDTH}x{HEIGHT}",
        "audio": "English gTTS narration mixed with seeded QCOS ambience",
        "captions": "segment-aligned to generated narration audio",
    }
