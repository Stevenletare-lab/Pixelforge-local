"""Local processing history stored as JSON in data/history.json.

Corrupt files are treated as empty instead of crashing the app.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import uuid
from datetime import datetime

from backend.app import config

log = logging.getLogger("pixelforge.history")
MAX_ENTRIES = 500
_lock = threading.Lock()


def _path():
    return config.DATA_DIR / "history.json"


def _read() -> list[dict]:
    path = _path()
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log.warning("history.json tidak bisa dibaca, dianggap kosong.")
        return []
    return [e for e in data if isinstance(e, dict)] if isinstance(data, list) else []


def _write(entries: list[dict]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def add(kind: str, name: str | None, status: str, fmt: str | None = None,
        filename: str | None = None, message: str | None = None) -> dict:
    # Keep only the last path component: history shows names, never directories.
    display = re.split(r"[\\/]", name or "")[-1][:120]
    entry = {
        "id": uuid.uuid4().hex, "kind": kind, "name": display,
        "status": status, "format": fmt, "filename": filename,
        "message": (message or "")[:300],
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    with _lock:
        entries = _read()
        entries.insert(0, entry)
        _write(entries[:MAX_ENTRIES])
    return entry


def list_entries(limit: int = 100) -> list[dict]:
    with _lock:
        return _read()[:limit]


def clear() -> int:
    with _lock:
        count = len(_read())
        path = _path()
        if path.exists():
            path.unlink()
        return count
