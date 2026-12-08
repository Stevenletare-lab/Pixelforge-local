@echo off
setlocal
cd /d "%~dp0"
title PixelForge Launcher

echo [PixelForge] Mengecek Python 3.11+...
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python tidak ditemukan. Install Python 3.11+ dari https://www.python.org/downloads/
  echo Centang "Add python.exe to PATH" saat instalasi.
  pause & exit /b 1
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" || (
  echo Versi Python terlalu lama. PixelForge butuh Python 3.11 atau lebih baru.
  pause & exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [PixelForge] Membuat virtual environment...
  %PY% -m venv .venv || (echo Gagal membuat venv. & pause & exit /b 1)
)

echo [PixelForge] Memasang dependensi Python...
".venv\Scripts\python.exe" -m pip install -q -r backend\requirements.txt || (echo Gagal install dependensi. & pause & exit /b 1)

echo [PixelForge] Mengecek FFmpeg (dibutuhkan untuk video)...
where ffmpeg >nul 2>nul && where ffprobe >nul 2>nul
if errorlevel 1 (
  echo   FFmpeg belum ada. Fitur video tidak aktif. Install dengan: winget install Gyan.FFmpeg
  echo   Lalu buka terminal baru. Lihat docs\INSTALLATION.md
) else (
  echo   FFmpeg ditemukan.
)

echo [PixelForge] Menjalankan server di http://127.0.0.1:8000
start "PixelForge Server" /min ".venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

echo [PixelForge] Menunggu server siap...
set /a tries=0
:wait
timeout /t 1 /nobreak >nul
set /a tries+=1
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health | Out-Null; exit 0 } catch { exit 1 }" >nul 2>nul
if errorlevel 1 (
  if %tries% lss 30 goto wait
  echo Server tidak merespons. Cek jendela "PixelForge Server".
  pause & exit /b 1
)

echo [PixelForge] Membuka browser...
start "" http://127.0.0.1:8000
exit /b 0
