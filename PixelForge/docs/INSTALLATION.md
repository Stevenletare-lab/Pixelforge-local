# Instalasi / Installation

PixelForge didukung di **Windows 10/11** dan **macOS** (Apple Silicon dan Intel).

## Windows
1. Install Python 3.11 atau lebih baru dari python.org. Centang **"Add python.exe to PATH"**.
2. Install FFmpeg (untuk video): `winget install Gyan.FFmpeg`, lalu buka terminal baru.
3. Double-click `start.bat`. Launcher membuat virtual environment, memasang dependensi, lalu membuka browser.

## macOS
1. Install Python 3.11+: `brew install python@3.12` atau dari python.org.
2. Install FFmpeg (untuk video): `brew install ffmpeg`.
3. Pertama kali, beri izin eksekusi (sekali saja) di Terminal:
   `chmod +x start.sh start.command`
4. Double-click `start.command` di Finder. Jika macOS memblokir karena file dari internet, klik kanan lalu Open.

Alternatif di Terminal: `./start.sh`

## FFmpeg
FFmpeg tidak diunduh otomatis. Launcher hanya memberi tahu jika belum ada. Setelah install, buka terminal baru supaya PATH terbaca.

## Menjalankan manual (semua OS)
    python -m venv .venv
    .venv/bin/python -m pip install -r backend/requirements.txt     # macOS
    .venv\Scripts\python.exe -m pip install -r backend\requirements.txt  # Windows
    .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
