# CODEX_HANDOFF — PixelForge

## Arsitektur
- Backend: FastAPI (`backend/app/`), bind ke `127.0.0.1:8000`.
- Frontend: HTML/CSS/JS vanilla (`frontend/`), dilayani oleh FastAPI sebagai static files.
- Middleware `local_only_guard` menolak request dengan Host selain localhost.

## Modul utama
- `backend/app/main.py` — app, middleware, route `/api/health`, static mount.
- `backend/app/config.py` — path folder kerja dan batas upload.
- `start.bat` / `start.sh` — launcher (venv, dependensi, cek FFmpeg, buka browser).

## Cara menjalankan
- Windows: double-click `start.bat`
- Linux/macOS: `./start.sh`
- Manual: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`

## Status implementasi
- [x] Phase 1: struktur folder, FastAPI, shell UI Hybrid Studio, launcher Windows & Linux.
- [x] Phase 2 (sebagian): upload + validasi, pixelation, palet (auto & bawaan), dithering (none/Floyd/Bayer), transformasi & penyesuaian, preview, export PNG/WEBP.
- [ ] Phase 2 sisa: crop, custom palette dari UI (API sudah ada), palet ekstrak yang ditampilkan, before/after, export batch.
- [x] Phase 3: Video Studio — probe ffprobe, palet bersama lintas frame, export MP4 dengan audio (opsional), progress, pembatalan via job, halaman `video.html`. Diuji dengan klip buatan sendiri. Export 3 detik 320×240 selesai ~0,6 detik di sandbox.
- [ ] Phase 3 sisa: export GIF, before/after video.
- [x] Phase 4: batch gambar & video (antrean 1 worker), preset (bawaan + pengguna, import/export JSON tervalidasi), riwayat, pengaturan (tema terang/gelap, preset default), pembersihan file sementara, buka folder output, retry & cancel job. Halaman `batch.html`.
- [ ] Phase 4 sisa: preset dari UI Image/Video Studio (sekarang preset dikelola di halaman Batch), tombol 'Simpan preset' belum ada di dua studio lain.
- [x] Phase 5: security review, dukungan Windows & macOS, dokumentasi lengkap.

## Keputusan
- Termux/Android: DIHAPUS dari scope (OpenCV/NumPy sulit di-install).
- Bahasa: kode & komentar Inggris; UI & docs Indonesia, dengan README dwibahasa seperti repo Project-ASCII.
- Video: dimasukkan di rilis pertama sesuai rencana.

## Perbaikan setelah uji pengguna (UI)
- Menu Batch/Presets/History/Settings di halaman Image dan Video masih `disabled`. Sekarang mengarah ke `batch.html` (dengan anchor).
- Atribut `hidden` diabaikan karena `display: flex` di `.dropzone` dan `.preview-wrap`. Sekarang ada aturan global `[hidden] { display: none !important }`. Dampaknya: area drop tetap tampil di atas pratinjau video setelah upload.
- Layout canvas dan timeline: `preview-wrap` absolut di dalam canvas, timeline `flex: 0 0 auto`, supaya timeline tidak terpotong.
- Tombol Export dipin di bawah panel kanan (`.export-box` sticky).
- Batch page: palet tidak terisi (sekarang dimuat), tombol tema menimpa preset default (sekarang mengirim pengaturan lengkap), kolom kosong ekstra di tabel antrean, file list dikosongkan walaupun batch gagal, riwayat tidak diperbarui setelah job selesai.
- Nama dari user di riwayat: hanya nama dasar (tanpa path).

## Verifikasi browser
Chromium headless dijalankan via Playwright (`executable_path` ke binary Chromium). Skenario yang dicek: navigasi, upload gambar/video (dropzone hilang, pratinjau tampil, tidak tumpang tindih), batch 2 gambar sampai selesai, riwayat terisi, export video sampai link unduh, dan tidak ada error JavaScript. Semua lulus. 

## Tahap 5 (kualitas)
- Keamanan: cek Origin, upload di-stream dengan batas, file `.part` dihapus saat gagal. Lihat `docs/SECURITY_REVIEW.md`.
- Lintas OS: target Windows dan macOS. Linux di luar target. Launcher `start.command` untuk macOS. Lihat `docs/CROSS_PLATFORM.md`.
- Warna: palet Auto memakai k-means++ (sebelumnya median cut). Default 32 warna. Palet baru: Skin & Cream, Earth, Sunset, Ocean, Neon, Grayscale 8.
- Hasil ukur (gambar uji kulit 5%): nada hangat median cut 16 = 1; k-means 16 = 7; k-means 32 = 12.
- Status: Windows dan macOS belum diuji di mesin fisik. Pemeriksaan lewat checklist di `CROSS_PLATFORM.md`.

## Desain UI (pass /awwwards)
- Sistem desain ada di `DESIGN.md` (konsep, palet berperan, tipografi, pola state, aturan gerak).
- Aksen diganti dari ungu ke amber. Logo punya tanda 2x2 piksel.
- Momen khas: "snap" pada pratinjau (blur ke tajam, 180 ms). Dimatikan di reduced motion.
- Aksesibilitas: skip link, aria-current di menu aktif, fokus terlihat di semua kontrol, dropzone bisa dibuka dengan keyboard.
- Layout diuji di 1366x768 dan 390 px: tidak ada overflow horizontal.
- Tidak memakai GSAP, WebGL, atau smooth scroll: alat kerja lokal, efek seperti itu tidak menambah nilai di sini.

## Known limitations
- Batch hanya 1 job berjalan sekaligus (disengaja, supaya CPU/RAM aman di laptop biasa).
- Crop, before/after, dan palet custom dari UI belum ada.
- Video: hanya MP4 output; tidak ada GIF.
- Video: pesan error FFmpeg ditampilkan hanya baris terakhir stderr.
- Upload dibaca penuh ke memori sebelum dicek ukurannya.
- Windows: launcher sudah dijalankan pemilik proyek (Phase 1). macOS belum diuji di mesin fisik.
- Tidak ada GIF. Video belum dimulai.
- Repo `Project-ASCII` (ASCII terminal/web) belum diintegrasikan; PixelForge berdiri sendiri.

## Rekomendasi tugas berikutnya
1. Phase 5 dulu: uji di Linux, lalu review keamanan (upload streaming, batas memori).
2. Batas upload streaming (bukan baca penuh ke memori).
3. Phase 5: uji lintas OS (Windows dan Linux), review keamanan, lengkapi USER_GUIDE.

## Catatan integrasi Project-ASCII
`photo_ascii.py` di repo lama punya rasio koreksi karakter (0.5) dan ekspor ANSI/HTML. Bisa dijadikan mode 'ASCII text' di PixelForge nanti, bukan sekarang.
