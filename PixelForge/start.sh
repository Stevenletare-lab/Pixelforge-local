#!/usr/bin/env bash
# PixelForge launcher for macOS (also works on other Unix-like systems).
# Double-click start.command on macOS, or run: ./start.sh
set -e
cd "$(dirname "$0")"

PY=$(command -v python3 || true)
if [ -z "$PY" ]; then
  echo "Python 3.11+ tidak ditemukan. Install dengan: brew install python@3.12"
  echo "Atau dari https://www.python.org/downloads/"
  read -r -p "Tekan Enter untuk menutup..." _ || true
  exit 1
fi
if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Versi Python terlalu lama. PixelForge butuh Python 3.11 atau lebih baru."
  read -r -p "Tekan Enter untuk menutup..." _ || true
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "[PixelForge] Membuat virtual environment..."
  "$PY" -m venv .venv
fi

echo "[PixelForge] Memasang dependensi Python..."
.venv/bin/python -m pip install -q -r backend/requirements.txt

if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then
  echo "[PixelForge] FFmpeg ditemukan."
else
  echo "[PixelForge] FFmpeg belum ada. Fitur video tidak aktif."
  echo "             Install dengan: brew install ffmpeg  (lihat docs/INSTALLATION.md)"
fi

echo "[PixelForge] Menjalankan server di http://127.0.0.1:8000"
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null' EXIT

for _ in $(seq 1 30); do
  if curl -fs http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

URL="http://127.0.0.1:8000"
if command -v open >/dev/null; then open "$URL" || true
elif command -v xdg-open >/dev/null; then xdg-open "$URL" >/dev/null 2>&1 || true
else echo "Buka $URL di browser Anda."; fi

wait $SERVER_PID
