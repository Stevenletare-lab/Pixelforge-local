# 🎨 PixelForge (English)

A local-first image and video to pixel art converter. Runs on your own computer, opens in your browser, no cloud, no API key, no paid server.

> Status: **Phase 1–4 implemented** (image, video, batch, presets, history). Final cross-platform checks are pending. See `docs/CODEX_HANDOFF.md`.

## ✨ Features (planned / in progress)
- 🖼️ Image Studio: pixel size, palette quantization, dithering, export (planned)
- 🎞️ Video Studio: pixel art video with consistent palette, audio preservation (planned)
- 📦 Batch processing and presets (planned)
- 🔒 Local only: binds to `127.0.0.1`, no telemetry

## 🛠️ Requirements
- Python 3.11+
- FFmpeg & FFprobe (for video, optional in Phase 1)
- Windows 10/11 or macOS (Apple Silicon / Intel). See `docs/CROSS_PLATFORM.md`.

## 🚀 Launch
- **Windows:** double-click `start.bat`
- **macOS:** double-click `start.command` (sekali: `chmod +x start.sh start.command`)

The launcher creates a virtual environment, installs dependencies, and opens `http://127.0.0.1:8000`.

## 🎨 Palettes
Auto (from image) plus Monochrome, 8-bit Retro, Game Boy Inspired, Pastel, Limited, Skin & Cream, Earth, Sunset, Ocean, Neon, and Grayscale.

## 🎨 Palet
Auto (dari gambar) plus Monochrome, 8-bit Retro, Game Boy Inspired, Pastel, Limited, Skin & Cream (kulit/krem), Earth, Sunset, Ocean, Neon, dan Grayscale.


## 📜 License
MIT License.

---

# 🎨 PixelForge (Indonesia)

Konverter gambar dan video menjadi pixel art yang berjalan di komputer Anda sendiri. Tanpa cloud, tanpa API key, tanpa server berbayar.

> Status: **Phase 1–4 sudah dibuat** (gambar, video, batch, preset, riwayat). Pemeriksaan lintas OS dan dokumentasi akhir masih dikerjakan. Lihat `docs/CODEX_HANDOFF.md`.

## ✨ Fitur (rencana / sedang dikerjakan)
- 🖼️ Image Studio: ukuran pixel, palet, dithering, transformasi, export PNG/WEBP
- 🎞️ Video Studio: palet konsisten di seluruh video, audio dipertahankan, export MP4, bisa dibatalkan
- 📦 Batch processing, preset (import/export JSON), riwayat
- 🔒 Local only: hanya `127.0.0.1`, tanpa telemetri

## 🛠️ Persyaratan
- Python 3.11+
- FFmpeg & FFprobe (untuk video, opsional di Phase 1)
- Windows 10/11 atau macOS (Apple Silicon / Intel). Lihat `docs/CROSS_PLATFORM.md`.

## 🚀 Cara Menjalankan
- **Windows:** klik dua kali `start.bat`
- **macOS:** klik dua kali `start.command` (sekali: `chmod +x start.sh start.command`)

Launcher akan membuat virtual environment, memasang dependensi, lalu membuka `http://127.0.0.1:8000`.

## 🎨 Palet
Auto (dari gambar) plus Monochrome, 8-bit Retro, Game Boy Inspired, Pastel, Limited, Skin & Cream (kulit/krem), Earth, Sunset, Ocean, Neon, dan Grayscale.


## 📜 Lisensi
MIT License.
