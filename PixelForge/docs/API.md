# API

Base: `http://127.0.0.1:8000` (hanya localhost). Dokumentasi interaktif di `/docs` saat server berjalan.

## System
| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/health` | Status server dan versi. |
| POST | `/api/system/open-output` | Buka folder `output/` di file manager. Path tetap, tidak menerima input dari client. |

## Image Studio
| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/image/palettes` | Daftar palet bawaan (termasuk `auto`). |
| POST | `/api/image/upload` | Upload gambar (multipart, field `file`). Validasi isi file. Mengembalikan `image_id`. |
| POST | `/api/image/preview` | Pratinjau PNG (maks sisi 512 px). Body: `{image_id, settings}`. |
| POST | `/api/image/export` | Export langsung ke `output/`. Body: `{image_id, settings}`. |
| GET | `/api/image/download/{filename}` | Unduh hasil (hanya dari `output/`). |

## Video Studio
| Method | Path | Keterangan |
|---|---|---|
| POST | `/api/video/upload` | Upload video (mp4, mov, webm, mkv). Validasi dengan ffprobe. |
| POST | `/api/video/preview` | Pratinjau PNG satu frame pada `time` (detik). |
| POST | `/api/video/export` | Mulai job export MP4. Mengembalikan `job_id`. |
| GET | `/api/video/download/{filename}` | Unduh MP4 hasil export. |

## Jobs and batch
| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/jobs?limit=50` | Daftar job terbaru. |
| GET | `/api/jobs/{job_id}` | Status: `queued`, `running`, `done`, `failed`, `cancelled`; `progress` 0–1; `result`; `message`; `retryable`. |
| POST | `/api/jobs/{job_id}/cancel` | Batalkan job yang antre atau berjalan. |
| POST | `/api/jobs/{job_id}/retry` | Jalankan ulang job yang gagal atau dibatalkan sebagai job baru. 409 jika tidak bisa diulang. |
| POST | `/api/batch/images` | Body: `{items: [{id, name}], settings}` (maks 100). Satu job per gambar. Item yang tidak valid dilaporkan per item, yang lain tetap jalan. |
| POST | `/api/batch/videos` | Body: `{items: [{id, name}], settings}`. Satu job per video. |

## Presets
Preset bawaan (`builtin-*`) hanya bisa dibaca. Preset pengguna disimpan di `presets/user/`.

| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/presets` | Preset bawaan dan pengguna. |
| POST | `/api/presets` | Simpan preset. Body: `{name, settings}`. Field tidak dikenal ditolak (422). |
| PATCH | `/api/presets/{id}` | Ubah nama preset pengguna. |
| DELETE | `/api/presets/{id}` | Hapus preset pengguna. Bawaan: 403. |
| GET | `/api/presets/{id}/export` | Unduh JSON preset. |
| POST | `/api/presets/import` | Import file JSON (multipart `file`). Maks 64 KB, format dan versi divalidasi. |

Format file preset (version 1):
```json
{"format": "pixelforge-preset", "version": 1, "name": "Nama", "settings": {"pixel_size": 4, "palette": "gameboy"}}
```

## History, settings, maintenance
| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/history?limit=100` | Riwayat export (terbaru dulu). Hanya nama dasar file, tanpa path. |
| DELETE | `/api/history` | Hapus seluruh riwayat. File hasil tidak ikut terhapus. |
| GET | `/api/settings` | Tema dan preset default. |
| PUT | `/api/settings` | Body: `{theme: "dark"|"light", default_preset}`. |
| POST | `/api/maintenance/clear-temp` | Hapus salinan upload dan `temp/`. Tidak menyentuh `output/`. 409 jika ada job aktif. |

## Settings
Shared (gambar, video, preset): `pixel_size` 1–64, `palette` (`auto` atau key palet), `custom_palette` (list hex), `colors` 2–64 (hanya Auto), `dither` `none|floyd|bayer`, `dither_intensity` 0–1 (hanya Bayer), `brightness`/`contrast`/`saturation` 0–2, `rotate` 0|90|180|270, `flip_h`, `flip_v`.

Gambar dan video: `width`, `height`, `filename`. Gambar: `background` (hex), `export_format` `png|webp`. Video: `fps`, `start`, `end`, `keep_audio`.

## Error
Format FastAPI: `{"detail": "..."}`. Kode: 400 (input tidak valid), 403 (preset bawaan / host bukan localhost), 404 (tidak ditemukan), 409 (konflik status), 413 (file terlalu besar), 422 (schema tidak valid), 503 (FFmpeg tidak ditemukan).
