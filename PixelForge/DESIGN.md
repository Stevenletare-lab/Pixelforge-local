# DESIGN: PixelForge

## Brief
Aplikasi kerja lokal untuk mengubah gambar dan video menjadi pixel art. Pengguna: kreator yang ingin hasil cepat dan terkontrol. Tugas utama: upload, atur, lihat pratinjau, export. Bukan website portofolio, sehingga tidak memakai loader, WebGL, atau smooth scroll.

## Concept Card
```
Idea:        Foto menjadi kotak-kotak yang bisa kamu atur, seperti mengukur cahaya di kamera.
Metaphor:    Layar kamera dan kisi sensor. Pengaturan terasa seperti memutar lensa.
Signature:   Snap pratinjau: setiap perubahan pengaturan "menjepret" gambar dari blur ke tajam (180 ms).
Emotion:     Tenang dan presisi. Tidak ramai, seperti alat ukur yang rapi.
Motion verb: snap like a shutter (cepat, sekali, lalu diam)
Screenshot:  Gambar pixel amber di atas latar gelap, dengan panel pengaturan yang rapi.
```

## Palet (peran)
| Peran | Gelap | Terang |
|---|---|---|
| Ground | #0e0f11 | #f5f3ee |
| Surface | #16181c | #ffffff |
| Surface 2 | #1e2127 | #ebe8e0 |
| Line | #2b2f38 | #d4cfc3 |
| Ink | #ecebe6 | #1a1a1a |
| Muted (kontras AA) | #a3a8b3 | #55595f |
| Accent (pixel amber) | #ffb020 | #9a5b00 |
| Accent ink (teks di atas accent) | #111111 | #ffffff |

Ungu lama (#7c5cff) dihapus karena termasuk gaya AI default yang dihindari.

## Tipografi
- Sistem: stack font sistem (tanpa unduhan, tetap jalan offline).
- Angka dan nilai: monospace, agar pembacaan nilai rapi.
- Logo: "PixelForge" dengan tracking sedikit rapat, plus tanda 2x2 piksel.
- Ukuran: label 12-13 px, body 14-15 px, judul panel 16 px.

## Grid & ritme
- Sidebar 220 px, panel kanan 280 px, status bar 56 px.
- Gutter 16-24 px. Panel kanan memakai jarak 14 px antar kontrol.

## Bentuk dan gerak
- Radius tunggal: 10 px untuk kartu dan tombol, 6 px untuk input kecil.
- Easing tunggal: cubic-bezier(0.2, 0.7, 0.2, 1). Hover 150 ms, snap 180 ms.
- Reduced motion: semua animasi dan transisi nonesensial dimatikan. Snap diganti perubahan langsung.

## Pola state (wajib)
- Hover: latar surface-2 dan teks ink.
- Focus-visible: outline 2 px accent dengan offset 2 px pada semua elemen interaktif.
- Active: sedikit lebih gelap, tanpa transform.
- Tombol utama (Export, Mulai batch): fill accent dengan teks accent-ink.

## Usability
- Navigasi selalu terlihat di sidebar. Halaman aktif ditandai dengan aria-current dan bar di kiri.
- Skip link ke konten utama.
- Dropzone bisa difokus dengan keyboard (Enter atau Spasi membuka pemilih file).
- Target sentuh minimal 24 px. Layout dirancang untuk 390 px, bukan hanya diperkecil.

## Copy
- Tanpa tanda hubung panjang (em/en dash) di teks yang terlihat.
- Kalimat sentence case, tanpa kata pengisi.

## Genericness test
Prompt serupa tanpa konteks menghasilkan: sidebar ungu, kartu, gradien biru-ungu. Yang diubah: aksen menjadi amber, tanda logo dibuat, dan snap pratinjau sebagai momen khas.
