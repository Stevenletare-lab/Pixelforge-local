# Review keamanan / Security review

Model ancaman: aplikasi berjalan di komputer pengguna dan hanya mendengarkan `127.0.0.1`. Ancaman utama adalah (1) halaman web lain yang mencoba memanggil API lokal, (2) file input berbahaya, (3) input yang mencoba keluar dari folder kerja.

## Mitigasi yang sudah ada
| Ancaman | Mitigasi |
|---|---|
| Akses dari jaringan lain | Bind hanya ke `127.0.0.1`. |
| DNS rebinding | Header `Host` harus `127.0.0.1` atau `localhost`. |
| Situs lain memanggil API (CSRF lokal) | Header `Origin`, jika ada, harus lokal. `Origin: null` juga ditolak. |
| File palsu (ekstensi tidak sesuai isi) | Gambar diverifikasi dengan Pillow. Video diverifikasi dengan ffprobe. |
| Upload terlalu besar | Streaming per 1 MB, berhenti di batas, file parsial dihapus. |
| Decompression bomb | Batas 40 juta piksel. |
| Path traversal lewat nama file atau id | Id harus 32 hex. Download hanya dari `output/`, nama harus aman. |
| Injeksi perintah lewat nama file | Subprocess selalu memakai daftar argumen. Tidak ada `shell=True`. |
| Preset berbahaya | Import ditolak jika ada field tidak dikenal, versi salah, atau file > 64 KB. Tidak ada kode yang dieksekusi. |
| XSS dari nama file | Frontend memakai `textContent`, tidak `innerHTML` untuk data user. |
| Membuka folder sembarang | `open-output` hanya membuka `output/`, tanpa input path. |
| Menghapus hasil tanpa sengaja | `clear-temp` tidak menyentuh `output/`, dan menolak jika ada job aktif. |
| Data keluar dari mesin | Tidak ada telemetri, tidak ada panggilan ke layanan eksternal, tidak ada API key. |

## Risiko yang tersisa (diketahui)
- **Validasi gambar** masih mendekode seluruh gambar ke memori (dibatasi 40 juta piksel, sekitar 160 MB RGBA). Di laptop biasa aman, tetapi perlu diuji pada mesin dengan RAM kecil.
- **FFmpeg dan Pillow** adalah parser untuk file yang tidak tepercaya. Kerentanan di pustaka ini adalah risiko yang tidak bisa dikendalikan dari aplikasi. Jaga versi tetap terbaru.
- **Tidak ada autentikasi.** Siapa pun yang punya akses ke akun Windows atau macOS yang sama bisa memakai aplikasi ini. Itu sesuai model lokal, tetapi perlu diketahui.
- **Preset dan riwayat** disimpan sebagai file JSON biasa di folder proyek. Tidak berisi data sensitif, tetapi bisa dibaca siapa pun yang punya akses folder.

## Cara melapor
Buka issue di repo GitHub. Untuk masalah keamanan, jangan posting detail eksploit secara publik sebelum diperbaiki.
