"""Local file storage helpers: upload ids, safe filenames, output paths.

Frontend never sends filesystem paths. It only sends ids (32 hex chars),
which are resolved here inside the managed folders.
"""
import re
import uuid
from pathlib import Path

from backend.app import config

_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,120}$")


class UploadTooLarge(ValueError):
    """Upload exceeded the configured size limit."""


CHUNK_BYTES = 1024 * 1024


async def save_upload(file, dest: Path, limit: int) -> int:
    """Stream an upload to disk in chunks. Stops at ``limit`` and removes partial files."""
    written = 0
    try:
        with dest.open("wb") as out:
            while True:
                chunk = await file.read(CHUNK_BYTES)
                if not chunk:
                    break
                written += len(chunk)
                if written > limit:
                    raise UploadTooLarge("File terlalu besar.")
                out.write(chunk)
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    return written


def ensure_dirs() -> None:
    for d in (config.UPLOADS_DIR, config.OUTPUT_DIR, config.TEMP_DIR,
              config.DATA_DIR, config.USER_PRESETS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def new_upload_id() -> str:
    return uuid.uuid4().hex


def is_valid_id(value: str) -> bool:
    return bool(_ID_RE.match(value or ""))


def video_path(video_id: str) -> Path | None:
    """Stored video path for an id, or None if malformed or unknown."""
    if not is_valid_id(video_id):
        return None
    path = config.UPLOADS_DIR / f"{video_id}.video"
    return path if path.is_file() else None


def upload_path(image_id: str) -> Path | None:
    """Return the stored upload path, or None if the id is malformed or unknown."""
    if not is_valid_id(image_id):
        return None
    path = config.UPLOADS_DIR / f"{image_id}.img"
    return path if path.is_file() else None


def sanitize_stem(name: str | None, default: str = "pixelforge") -> str:
    """Turn a user-supplied name into a safe filename stem (no paths, no spaces)."""
    if not name:
        return default
    stem = _UNSAFE_CHARS.sub("_", Path(name).stem).strip("._")[:80]
    return stem or default


def unique_output_path(stem: str, ext: str) -> Path:
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    candidate = config.OUTPUT_DIR / f"{stem}.{ext}"
    n = 1
    while candidate.exists():
        candidate = config.OUTPUT_DIR / f"{stem}_{n}.{ext}"
        n += 1
    return candidate


def output_path_for_download(filename: str) -> Path | None:
    """Resolve a download name inside OUTPUT_DIR only. Returns None if unsafe or missing."""
    if not _SAFE_NAME_RE.match(filename):
        return None
    path = (config.OUTPUT_DIR / filename).resolve()
    if path.parent != config.OUTPUT_DIR.resolve() or not path.is_file():
        return None
    return path
