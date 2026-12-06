"""Central configuration. Paths are resolved relative to the project root.

Modules read these at call time (``config.UPLOADS_DIR``), so the paths can be changed in one place.
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
PRESETS_DIR = PROJECT_ROOT / "presets"
USER_PRESETS_DIR = PRESETS_DIR / "user"
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = PROJECT_ROOT / "uploads"
TEMP_DIR = PROJECT_ROOT / "temp"
OUTPUT_DIR = PROJECT_ROOT / "output"

HOST = "127.0.0.1"
PORT = 8000

# Upload limit in bytes (default 200 MB).
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
# Refuse decoding images larger than this many pixels (decompression-bomb guard).
MAX_IMAGE_PIXELS = 40_000_000
# Longest side of preview renders. Export always uses full target size.
PREVIEW_MAX_SIDE = 512
# Preset JSON files are tiny; anything bigger is rejected.
MAX_PRESET_BYTES = 64 * 1024
# Limits for batch requests.
MAX_BATCH_ITEMS = 100
