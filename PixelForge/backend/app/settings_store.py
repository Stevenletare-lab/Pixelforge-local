"""App settings stored as JSON in data/settings.json."""
from __future__ import annotations

import json
import logging

from backend.app import config
from backend.app.schemas import AppSettings

log = logging.getLogger("pixelforge.settings")


def load() -> AppSettings:
    path = config.DATA_DIR / "settings.json"
    if not path.is_file():
        return AppSettings()
    try:
        return AppSettings(**json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        log.warning("settings.json tidak valid, memakai default.")
        return AppSettings()


def save(value: AppSettings) -> AppSettings:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    (config.DATA_DIR / "settings.json").write_text(
        value.model_dump_json(indent=2), encoding="utf-8")
    return value
