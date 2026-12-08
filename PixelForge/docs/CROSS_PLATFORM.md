# Dukungan lintas OS / Cross-platform

## Target
| OS | Status |
|---|---|
| Windows 10/11 | Didukung. Launcher `start.bat`. |
| macOS (Apple Silicon & Intel) | Didukung. Launcher `start.command` / `start.sh`. |
| Linux | Tidak menjadi target rilis. Kode tidak sengaja dibuat rusak, tetapi tidak diuji. |
| Termux / Android | Tidak didukung (OpenCV/NumPy dan FFmpeg sulit di-install). |

## Yang berbeda per OS dan sudah ditangani
- **Membuka folder output:** Windows memakai `os.startfile`, macOS memakai `open`. Path selalu folder tetap, tidak dari input user.
- **Launcher:** `start.bat` memakai `py -3` jika ada, lalu `python`. Keduanya dicek versinya (3.11+).
- **Nama file:** nama dari user dibersihkan (`sanitize_stem`) sehingga aman di kedua OS.
- **Path:** semua path dibuat dengan `pathlib`, bukan string gabungan.
- **Subprocess FFmpeg:** selalu memakai daftar argumen, bukan shell string, sehingga spasi dan karakter khusus di nama file aman di Windows dan macOS.
- **Penghapusan dan rename file:** `os.replace` dipakai untuk menulis file hasil atomik di kedua OS.

## Pemeriksaan
- Checklist di bawah belum dijalankan di mesin fisik. Isi setelah dicoba.

## Checklist manual (Windows dan macOS)
- [ ] Launcher berhasil membuat venv dan membuka browser.
- [ ] Image Studio: upload PNG dan JPG, pratinjau, export PNG dan WEBP.
- [ ] Video Studio: upload MP4 dengan audio, pratinjau, export MP4, audio terdengar.
- [ ] Video Studio: batalkan export di tengah jalan, file sementara hilang.
- [ ] Batch: 3 file campuran (gambar dan video) sampai selesai.
- [ ] Preset: simpan, import JSON, export JSON, hapus.
- [ ] Riwayat dan tombol "Buka folder output" membuka folder yang benar.
- [ ] Nama file dengan spasi dan tanda kurung (contoh: `foto liburan (1).png`) bisa diekspor.
- [ ] Folder dengan spasi di path (contoh: `C:\Users\Nama Anda\PixelForge`) tetap berjalan.
