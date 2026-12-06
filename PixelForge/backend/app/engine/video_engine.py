"""Video -> pixel art engine using FFmpeg subprocesses (no OpenCV).

Design:
- ffprobe reads metadata (JSON). ffmpeg decodes frames to raw RGB on stdout.
- One palette is sampled from several frames of the whole clip and reused for
  every frame -> no color flicker (temporal consistency).
- Frames are processed one at a time and piped to a second ffmpeg that encodes
  H.264 MP4. Audio is copied from the source (AAC re-encode) when requested.
- Every subprocess uses an argument list (never a shell string).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from backend.app import config
from backend.app.engine.image_engine import ProcessOptions, palette_for_frames, process_frame

SUPPORTED_CONTAINERS = ("mp4", "mov", "webm", "matroska")  # ffprobe format_name tokens
MIN_FREE_BYTES = 200 * 1024 * 1024
PROBE_TIMEOUT = 30
SAMPLE_FRAMES = 8


class VideoError(Exception):
    """Video cannot be read, processed, or written. Message is shown to the user."""


class FFmpegMissingError(VideoError):
    pass


class CancelledError(VideoError):
    pass


@dataclass
class VideoInfo:
    width: int
    height: int
    duration: float
    fps: float
    codec: str
    has_audio: bool
    audio_codec: str | None
    container: str
    size_bytes: int

    def to_dict(self) -> dict:
        return {
            "width": self.width, "height": self.height,
            "duration": round(self.duration, 3), "fps": round(self.fps, 3),
            "codec": self.codec, "has_audio": self.has_audio,
            "audio_codec": self.audio_codec, "container": self.container,
            "size_bytes": self.size_bytes,
        }


def _tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise FFmpegMissingError(
            f"{name} tidak ditemukan. Install FFmpeg lalu buka terminal baru. "
            "Lihat docs/INSTALLATION.md."
        )
    return path


def check_ffmpeg() -> None:
    """Raises FFmpegMissingError if ffmpeg or ffprobe is not on PATH."""
    _tool("ffmpeg")
    _tool("ffprobe")


def _parse_rate(value: str | None) -> float:
    if not value or value in ("0/0", "N/A"):
        return 0.0
    try:
        return float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe(path: Path) -> VideoInfo:
    """Read video metadata with ffprobe. Raises VideoError for unreadable or unsupported files."""
    cmd = [_tool("ffprobe"), "-v", "error", "-print_format", "json",
           "-show_format", "-show_streams", str(path)]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=PROBE_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise VideoError("Membaca metadata video terlalu lama.") from exc
    if res.returncode != 0:
        raise VideoError("File video tidak bisa dibaca. Format atau codec mungkin tidak didukung.")

    data = json.loads(res.stdout or "{}")
    streams = data.get("streams", [])
    fmt = data.get("format", {})
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if video is None:
        raise VideoError("File tidak memiliki stream video.")

    container = fmt.get("format_name", "")
    if not any(token in container for token in SUPPORTED_CONTAINERS):
        raise VideoError(f"Container {container or 'tidak dikenal'} tidak didukung.")

    width, height = int(video.get("width", 0)), int(video.get("height", 0))
    duration = float(fmt.get("duration") or video.get("duration") or 0)
    fps = _parse_rate(video.get("avg_frame_rate")) or _parse_rate(video.get("r_frame_rate"))
    if width <= 0 or height <= 0 or duration <= 0 or fps <= 0:
        raise VideoError("Metadata video tidak lengkap (durasi, ukuran, atau fps).")

    return VideoInfo(
        width=width, height=height, duration=duration, fps=fps,
        codec=video.get("codec_name", "unknown"),
        has_audio=audio is not None,
        audio_codec=audio.get("codec_name") if audio else None,
        container=container,
        size_bytes=int(fmt.get("size") or path.stat().st_size),
    )


def _safe_time(info: VideoInfo, t: float) -> float:
    """Clamp a timestamp so the seek lands on a real frame (never past the last one)."""
    last = max(0.0, info.duration - 1.5 / info.fps)
    return min(max(0.0, t), last)


def _read_frame_at(path: Path, info: VideoInfo, t: float) -> Image.Image:
    cmd = [_tool("ffmpeg"), "-v", "error", "-ss", f"{_safe_time(info, t):.3f}", "-i", str(path),
           "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    res = subprocess.run(cmd, capture_output=True, timeout=60)
    need = info.width * info.height * 3
    if res.returncode != 0 or len(res.stdout) < need:
        raise VideoError("Gagal membaca frame video. Codec mungkin tidak didukung.")
    return Image.frombytes("RGB", (info.width, info.height), res.stdout[:need])


def _sample_times(info: VideoInfo, start: float, end: float, count: int) -> list[float]:
    span = max(0.0, end - start)
    return [start + span * (i + 0.5) / count for i in range(count)]


def build_palette(path: Path, info: VideoInfo, opts: ProcessOptions,
                  start: float, end: float) -> np.ndarray:
    """Sample frames across the clip and derive one palette for all of them."""
    frames = [_read_frame_at(path, info, t) for t in _sample_times(info, start, end, SAMPLE_FRAMES)]
    return palette_for_frames(frames, opts)


def preview_frame(path: Path, info: VideoInfo, opts: ProcessOptions, t: float,
                  pal: np.ndarray, max_side: int) -> Image.Image:
    frame = _read_frame_at(path, info, t)
    return process_frame(frame, opts, pal, max_side=max_side)


def even(value: int) -> int:
    """H.264 with yuv420p needs even dimensions."""
    return max(2, value - (value % 2))


def export_size(info: VideoInfo, opts: ProcessOptions) -> tuple[int, int]:
    from backend.app.engine.image_engine import output_size
    w, h = output_size((info.width, info.height), opts)
    return even(w), even(h)


def _free_space_check(path: Path) -> None:
    free = shutil.disk_usage(path.parent).free
    if free < MIN_FREE_BYTES:
        raise VideoError("Ruang disk tidak cukup (minimal 200 MB kosong).")


def export_video(src: Path, info: VideoInfo, settings, dst_dir: Path, stem: str,
                 progress: Callable[[float], None], cancel: threading.Event) -> Path:
    """Process the clip and write an MP4. Returns the final output path."""
    opts = settings.to_options()
    start = settings.start
    end = settings.end if settings.end is not None else info.duration
    end = min(end, info.duration)
    if start >= end:
        raise VideoError("Rentang trim tidak valid.")
    span = end - start
    fps = settings.fps or min(info.fps, 30.0)
    out_w, out_h = export_size(info, opts)
    total = max(1, round(span * fps))

    dst_dir.mkdir(parents=True, exist_ok=True)
    _free_space_check(dst_dir / "x")
    final = dst_dir / f"{stem}.mp4"
    n = 1
    while final.exists():
        final = dst_dir / f"{stem}_{n}.mp4"
        n += 1

    progress(0.0)
    if cancel.is_set():
        raise CancelledError("Dibatalkan.")
    pal = build_palette(src, info, opts, start, end)
    progress(0.02)

    keep_audio = settings.keep_audio and info.has_audio
    decode_cmd = [_tool("ffmpeg"), "-v", "error"]
    if start > 0:
        decode_cmd += ["-ss", f"{start:.3f}"]
    decode_cmd += ["-i", str(src), "-t", f"{span:.3f}", "-map", "0:v:0",
                   "-vf", f"fps={fps:.3f}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]

    encode_cmd = [_tool("ffmpeg"), "-y", "-v", "error",
                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}",
                  "-r", f"{fps:.3f}", "-i", "-"]
    if keep_audio:
        encode_cmd += ["-ss", f"{start:.3f}", "-t", f"{span:.3f}", "-i", str(src),
                       "-map", "0:v:0", "-map", "1:a:0?", "-c:a", "aac", "-b:a", "160k"]
    else:
        encode_cmd += ["-map", "0:v:0", "-an"]
    tmp_out = dst_dir / f".{final.name}.part.mp4"
    encode_cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
                   "-crf", "20", "-movflags", "+faststart", str(tmp_out)]

    err_dec = tempfile.TemporaryFile()
    err_enc = tempfile.TemporaryFile()
    dec = subprocess.Popen(decode_cmd, stdout=subprocess.PIPE, stderr=err_dec)
    enc = subprocess.Popen(encode_cmd, stdin=subprocess.PIPE, stderr=err_enc)
    frame_bytes = info.width * info.height * 3
    done = 0
    try:
        while True:
            if cancel.is_set():
                raise CancelledError("Dibatalkan.")
            raw = dec.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            frame = Image.frombytes("RGB", (info.width, info.height), raw)
            rendered = process_frame(frame, opts, pal).convert("RGB")
            try:
                enc.stdin.write(rendered.tobytes())
            except BrokenPipeError:
                break
            done += 1
            progress(0.02 + 0.96 * min(1.0, done / total))
        enc.stdin.close()
        enc.wait()
    except CancelledError:
        _kill(dec, enc)
        _remove(tmp_out)
        raise
    except OSError as exc:
        _kill(dec, enc)
        _remove(tmp_out)
        if getattr(exc, "errno", None) == 28:  # ENOSPC
            raise VideoError("Ruang disk habis saat menulis video.") from exc
        raise VideoError(f"Gagal menulis video: {exc}") from exc
    finally:
        dec.stdout.close()
        dec.wait()

    if cancel.is_set():
        _remove(tmp_out)
        raise CancelledError("Dibatalkan.")
    if done == 0:
        _remove(tmp_out)
        raise VideoError("Tidak ada frame yang bisa diproses. " + _tail(err_dec))
    if enc.returncode != 0 or not tmp_out.exists():
        _remove(tmp_out)
        raise VideoError("Gagal membuat file video. " + _tail(err_enc))

    os.replace(tmp_out, final)
    progress(1.0)
    return final


def _kill(*procs: subprocess.Popen) -> None:
    for p in procs:
        if p.poll() is None:
            p.kill()


def _remove(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def _tail(handle) -> str:
    handle.seek(0)
    text = handle.read().decode("utf-8", "replace").strip().splitlines()
    return text[-1] if text else ""
