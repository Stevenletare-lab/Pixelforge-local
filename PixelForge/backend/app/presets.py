"""Preset management: built-in presets (read-only) and user presets (JSON files).

User preset file format (version 1):
  {"format": "pixelforge-preset", "version": 1, "name": "...", "settings": {...}}
Imports are validated strictly; malformed files are rejected, never executed.
"""
from __future__ import annotations

import json
import logging
import re
import uuid

from pydantic import ValidationError

from backend.app import config
from backend.app.schemas import PresetSettings

log = logging.getLogger("pixelforge.presets")
PRESET_FORMAT = "pixelforge-preset"
PRESET_VERSION = 1
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")

BUILTIN_PRESETS: list[dict] = [
    {"id": "builtin-8bit-retro", "name": "8-bit Retro",
     "settings": {"pixel_size": 8, "palette": "retro8", "dither": "none"}},
    {"id": "builtin-16bit-retro", "name": "16-bit Retro",
     "settings": {"pixel_size": 4, "palette": "auto", "colors": 16, "dither": "bayer", "dither_intensity": 0.5}},
    {"id": "builtin-gameboy", "name": "Game Boy Inspired",
     "settings": {"pixel_size": 4, "palette": "gameboy", "dither": "bayer", "dither_intensity": 0.6}},
    {"id": "builtin-monochrome", "name": "Monochrome",
     "settings": {"pixel_size": 4, "palette": "monochrome", "dither": "floyd", "contrast": 1.2}},
    {"id": "builtin-pastel", "name": "Pastel",
     "settings": {"pixel_size": 6, "palette": "pastel", "saturation": 0.8}},
    {"id": "builtin-limited", "name": "Limited Color",
     "settings": {"pixel_size": 6, "palette": "limited", "dither": "none"}},
]


class PresetError(ValueError):
    """Invalid preset name, file, or content. Message is safe to show."""


def clean_name(name: str) -> str:
    cleaned = _CONTROL.sub("", (name or "")).strip()
    if not cleaned or len(cleaned) > 60:
        raise PresetError("Nama preset harus 1–60 karakter.")
    return cleaned


def _builtin_entries() -> list[dict]:
    return [{"id": b["id"], "name": b["name"], "builtin": True,
             "settings": PresetSettings(**b["settings"]).model_dump()} for b in BUILTIN_PRESETS]


def _user_files():
    if not config.USER_PRESETS_DIR.is_dir():
        return []
    return sorted(config.USER_PRESETS_DIR.glob("*.json"))


def _read_user(path) -> dict | None:
    """Read one user preset. Corrupt files are skipped with a log line."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        settings = PresetSettings(**data["settings"]).model_dump()
        return {"id": path.stem, "name": clean_name(data["name"]), "builtin": False, "settings": settings}
    except (OSError, ValueError, KeyError, TypeError, ValidationError, PresetError):
        log.warning("Preset rusak dilewati: %s", path.name)
        return None


def list_presets() -> list[dict]:
    user = [p for p in (_read_user(f) for f in _user_files()) if p]
    user.sort(key=lambda p: p["name"].lower())
    return _builtin_entries() + user


def get_preset(preset_id: str) -> dict | None:
    return next((p for p in list_presets() if p["id"] == preset_id), None)


def _user_path(preset_id: str):
    return config.USER_PRESETS_DIR / f"{preset_id}.json"


def _payload(name: str, settings: dict) -> dict:
    return {"format": PRESET_FORMAT, "version": PRESET_VERSION, "name": name, "settings": settings}


def save_user_preset(name: str, settings: PresetSettings) -> dict:
    cleaned = clean_name(name)
    preset_id = uuid.uuid4().hex
    config.USER_PRESETS_DIR.mkdir(parents=True, exist_ok=True)
    _user_path(preset_id).write_text(
        json.dumps(_payload(cleaned, settings.model_dump()), ensure_ascii=False, indent=2),
        encoding="utf-8")
    return {"id": preset_id, "name": cleaned, "builtin": False, "settings": settings.model_dump()}


def rename_user_preset(preset_id: str, name: str) -> dict | None:
    path = _user_path(preset_id)
    current = _read_user(path) if path.is_file() else None
    if current is None:
        return None
    current["name"] = clean_name(name)
    path.write_text(json.dumps(_payload(current["name"], current["settings"]),
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return current


def delete_user_preset(preset_id: str) -> bool:
    if preset_id.startswith("builtin-"):
        raise PermissionError("Preset bawaan tidak bisa dihapus.")
    path = _user_path(preset_id)
    if not path.is_file():
        return False
    path.unlink()
    return True


def export_preset(preset_id: str) -> dict | None:
    preset = get_preset(preset_id)
    if preset is None:
        return None
    return _payload(preset["name"], preset["settings"])


def import_preset(raw: bytes) -> dict:
    """Validate raw JSON bytes and store as a new user preset."""
    if len(raw) > config.MAX_PRESET_BYTES:
        raise PresetError("File preset terlalu besar.")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise PresetError("File preset bukan JSON yang valid.")
    if not isinstance(data, dict) or data.get("format") != PRESET_FORMAT:
        raise PresetError("Bukan file preset PixelForge.")
    if data.get("version") != PRESET_VERSION:
        raise PresetError(f"Versi preset tidak didukung: {data.get('version')}")
    extra = set(data) - {"format", "version", "name", "settings"}
    if extra:
        raise PresetError(f"Field tidak dikenal: {', '.join(sorted(extra))}")
    try:
        settings = PresetSettings(**(data.get("settings") or {}))
    except ValidationError as exc:
        first = exc.errors()[0]
        field = ".".join(str(p) for p in first.get("loc", ()))
        raise PresetError(f"Pengaturan tidak valid ({field}): {first.get('msg')}")
    return save_user_preset(str(data.get("name", "")), settings)
