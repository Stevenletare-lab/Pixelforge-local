# Arsitektur / Architecture

## Lapisan
- `backend/app/engine/image_engine.py` — pixel engine untuk gambar dan frame (Pillow + NumPy). Tidak mengimpor FastAPI.
- `backend/app/engine/video_engine.py` — probe (ffprobe), sampling palet, decode/encode via pipe FFmpeg.
- `backend/app/engine/palettes.py` — palet bawaan (warna asli, bukan dari artwork berhak cipta).
- `backend/app/schemas.py` — model request (Pydantic v2). `PixelSettings` dipakai bersama oleh gambar dan video.
- `backend/app/jobs.py` — antrean job dengan 1 worker thread, pembatalan, dan retry (job menyimpan callable-nya).
- `backend/app/services.py` — logika export gambar dan video yang dipakai API dan batch. Setiap export dicatat ke riwayat.
- `backend/app/presets.py` — preset bawaan (read-only) dan preset pengguna (JSON). Import divalidasi ketat.
- `backend/app/history.py` — riwayat JSON di `data/history.json`. File rusak dianggap kosong.
- `backend/app/settings_store.py` — pengaturan aplikasi di `data/settings.json`.
- `backend/app/routers/image.py`, `routers/video.py` — endpoint API.
- `backend/app/storage.py` — id upload, nama file aman, path output.
- `frontend/index.html` (Image Studio), `frontend/video.html` (Video Studio), `frontend/batch.html` (Batch & Presets, riwayat, tema, pembersihan).

## Keputusan
- **FFmpeg via subprocess, tanpa OpenCV.** FFmpeg sudah wajib untuk audio dan container, jadi OpenCV hanya menambah dependensi besar yang sering gagal di-install di Windows. Decode dilakukan dengan `-f rawvideo -pix_fmt rgb24` di stdout, encode dengan `libx264` dari stdin.
- **Palet video dibuat sekali** dari 8 frame yang tersebar di seluruh klip, lalu dipakai untuk semua frame. Bayer memakai pola tetap. Ini menjaga warna tidak kedip antar frame.
- **Preview dan export memakai palet yang sama.** Palet selalu dihitung pada skala ekspor penuh, lalu frame pratinjau dirender dengan palet itu.
- **Frame diproses satu per satu** dan tidak pernah seluruh video dimuat ke RAM.
- **Audio** disalin dari sumber dengan trim yang sama, dikonversi ke AAC. Jika sumber tidak punya audio, output dibuat tanpa audio dan UI memberi tahu pengguna.
- **Dimensi genap** dipaksa untuk H.264 `yuv420p`.
- **Job queue 1 worker** membatasi pemakaian CPU/RAM. Pembatalan mematikan proses FFmpeg dan menghapus file `.part` sementara.
- Pengecekan ruang disk minimal 200 MB sebelum export, dan error ENOSPC ditangani.
- Frontend tidak pernah mengirim path file. Semua file diidentifikasi dengan id 32 hex.

- **Preset hanya menyimpan pengaturan pemrosesan.** Ukuran output, nama file, dan trim tidak ikut, karena itu milik masing-masing file.
- **Import preset** menolak field yang tidak dikenal, versi yang tidak cocok, dan file di atas 64 KB. Tidak ada kode yang dieksekusi dari file preset.
- **Riwayat** hanya menyimpan nama dasar file. Tidak ada path lengkap di riwayat.
- **Pembersihan** (`clear-temp`) menolak berjalan saat ada job aktif, supaya file yang sedang diproses tidak hilang.

## Batasan saat ini
- Export video hanya MP4. GIF belum dibuat.
- Upload masih dibaca penuh ke memori sebelum dicek ukurannya (batas 200 MB).
- Preview video memakai satu frame per request. Tidak ada before/after untuk video.
