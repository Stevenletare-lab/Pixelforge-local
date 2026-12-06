# Panduan Pengguna / User Guide

## Image Studio (`index.html`)
1. Klik **Buka** atau drag gambar ke area tengah.
2. Atur **Ukuran pixel**. Angka lebih besar = blok lebih kasar.
3. Pilih **Palet**. *Auto* mengambil warna dari gambar (atur jumlah warna). Palet lain memakai warna bawaan.
4. Pilih **Dithering**: None (tanpa), Floyd–Steinberg (titik halus), atau Bayer (pola teratur, intensitas bisa diatur).
5. Pratinjau otomatis diperbarui. Atur brightness, contrast, saturation, rotasi, atau flip sesuai kebutuhan.
6. Isi nama file (opsional), pilih PNG atau WEBP, lalu klik **Export**. Hasil ada di folder `output/`.

## Video Studio (`video.html`)
1. Drop video (MP4, MOV, WEBM, MKV). Metadata tampil di atas.
2. Geser **Waktu pratinjau** untuk melihat frame lain.
3. Atur pixel, palet, dan dithering seperti di Image Studio. Palet dihitung dari seluruh video, jadi warnanya tidak berkedip.
4. Atur **Mulai** dan **Selesai** untuk memotong video. Kosongkan *Selesai* untuk sampai akhir.
5. **Pertahankan audio** aktif secara default. Jika video asli tidak punya audio, aplikasi memberi tahu.
6. Klik **Export MP4**. Progres tampil di bawah. **Batalkan** menghentikan proses dan menghapus file sementara.

## Batch & Presets (`batch.html`)
- **Batch:** drop banyak file sekaligus (gambar dan video boleh bercampur), lalu klik **Mulai batch**. Pengaturan di panel kanan berlaku untuk semua file. Job diproses satu per satu.
- **Antrean:** tiap job bisa **Batal** (saat antre atau berjalan), **Ulangi** (jika gagal), atau **Unduh** (jika selesai).
- **Preset:** pilih preset lalu **Terapkan**, atau atur pengaturan sendiri lalu **Simpan dari pengaturan** dengan nama. Preset bawaan (ditandai ★) tidak bisa diubah atau dihapus.
- **Import/Export JSON:** preset bisa dibagikan sebagai file JSON. File yang rusak atau tidak dikenal akan ditolak dengan pesan yang jelas.
- **Riwayat:** semua export tercatat dengan status. Tombol *Hapus riwayat* tidak menghapus file hasil.
- **Bersihkan file sementara:** menghapus salinan upload di `uploads/` dan `temp/`. Tidak menyentuh `output/`. Tidak bisa dijalankan saat ada job berjalan.
- **Buka folder output:** membuka folder hasil di file manager.

## Lokasi file
- `output/` — hasil export. Aman dan tidak pernah dihapus otomatis.
- `uploads/`, `temp/` — salinan sementara. Boleh dibersihkan kapan saja.
- `data/` — riwayat dan pengaturan.
- `presets/user/` — preset buatan kamu.

## Masalah umum
- **"FFmpeg tidak ditemukan"** — pasang FFmpeg, lalu buka terminal baru. Lihat `docs/INSTALLATION.md`.
- **Video tidak bisa dibaca** — codec atau container mungkin tidak didukung FFmpeg yang terpasang.
- **Batch gagal untuk satu file** — file lain tetap diproses. Pakai **Ulangi** untuk mencoba lagi.

---

# Panduan Pengguna (English summary)

PixelForge runs entirely on your computer. Use **Image Studio** for stills, **Video Studio** for clips (needs FFmpeg), and **Batch & Presets** for many files, reusable presets, history, and cleanup. Outputs are saved to `output/` and are never deleted automatically.
