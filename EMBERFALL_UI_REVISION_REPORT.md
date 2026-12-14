# The Last Starlight — Revisi Emberfall dan tipografi

## Stage 1-4 · Last Departure

Kapal pribadi berada di kanan kedua penjaga di dekat Finish, pada koordinat dunia sekitar **(1694, 543)**. Kapal memakai sprite terpisah dari armada warga dan menunggu sampai sinematik akhir. Warden dan Astra berjalan melalui rute yang memeriksa rintangan menuju titik boarding, lalu masuk bergantian di balik badan kapal. Lima kapal warga tetap membawa 12 warga dan Command Officer. Masing-masing berangkat pada detik simulasi 60, 120, 180, 240, dan 300.

Survival tetap berlangsung **05:00**. Jadwal baru berisi **161 spawn**, naik sekitar **28%** dari estimasi 126 pada konfigurasi lama. Awal misi memberi waktu untuk membangun pertahanan, kemudian Void Hound datang lebih sering dan interval memendek. Batas musuh aktif adalah 44. Statistik global monster dan Gold per kill dipertahankan.

| Waktu tersisa | Interval dasar | Spawn terjadwal |
| --- | ---: | ---: |
| 05:00–04:00 | 2,30 dtk | 26 |
| 04:00–03:00 | 2,08 dtk | 28 |
| 03:00–02:00 | 1,86 dtk | 32 |
| 02:00–01:00 | 1,70 dtk | 35 |
| 01:00–00:00 | 1,49 dtk | 40 |

HUD evakuasi berada di tengah area permainan, di bawah HUD utama. Baris pertama memuat countdown dan status. Baris kedua menampilkan jumlah warga yang sudah berangkat, jumlah yang menunggu, dan persentase kesiapan. Penghitungan warga berpindah saat kapalnya berangkat.

## Stage 1-5 · Rift Commander

Bangunan visual Finish diganti dengan Warden dan Astra. Titik akhir rute dan pemrosesan musuh sampai Finish tetap tersedia melalui marker tersembunyi. Nama pada kartu pertarungan dan HP bar adalah **JACK**. Konfigurasi pertarungan mempertahankan 50.000 HP, kecepatan 32,3, stun 3 detik dan pemanggilan maksimum 20 Void Hound.

Ketika kalah, Jack berlutut di tempat ia jatuh dan membuka portal. Astra dan Warden terserap sampai keduanya hilang. Saat portal masih terbuka, Jack mengatakan **“Yang Mulia pasti senang.”** atau **“His Majesty will be pleased.”** satu kali dan menunggu Lanjut. Jack kemudian tertawa, meninggal di medan perang, dan portal menutup sebelum hasil Chapter 1 tampil. Skip menyelesaikan status cerita dan hadiah satu kali. Perubahan Chapter 2 terbatas pada progres buka chapter melalui hasil.

## Tipografi dan hasil misi

| Peran | Ukuran dasar (px) | Minimum layar (px) |
| --- | ---: | ---: |
| Display / judul layar | 36 / 32 | 19 / 17 |
| Judul bagian / kartu | 23 / 18 | 14 / 12 |
| Isi / dialog | 16 / 20 | 12 / 13 |
| Tombol / caption | 16 / 13 | 11 / 10 |
| Angka HUD / tooltip | 18 / 14 | 12 / 11 |

Token bersama mendefinisikan font, bobot, tinggi baris, spasi huruf, dan batas ukuran. Cinzel dipakai untuk hierarki judul, Cormorant Garamond untuk dialog, serta Arial untuk teks aksi dan data. Komponen mengukur teks sesuai bahasa aktif. Teks dapat dibungkus dan panel yang mendukungnya bertambah tinggi. Ukuran turun sampai batas peran jika ruang masih sempit.

Layar hasil menggunakan tiga tombol dengan lebar seragam. **NEXT STAGE / STAGE BERIKUTNYA** mempunyai subjudul tujuan terpisah seperti **1-5 · Komandan Rift**. **RETURN TO STAGES / PILIH STAGE** dan **MAIN MENU / MENU UTAMA** memakai area klik terpisah. Judul, informasi stage, dan progres memakai tinggi berdasarkan pengukuran teks.

Cakupan implementasi mencakup Main Menu, pemilihan Chapter dan Stage, HUD Gold/Lives, Tower Shop, panel upgrade dan rintangan, Refinery, Fusion, Archives dan notifikasi, dialog dan radio, HUD Download dan Evakuasi, Boss HP, Audio, Pause, DEV, Mission Complete, dan Game Over melalui komponen bersama.

## File dan event

- Jadwal, spawn dan armada · `tools/outpost-config.json`, `tools/build-outpost.py`, `tools/outpost-runtime.js`, `tools/outpost-story-sequence.js`, `tools/nova-spawn-runtime.js`, `tools/campaign-game-runtime.js`.
- Finish, penempatan dan Jack · `tools/chapter-maps.json`, `layouts/game-scene.json`, `tools/responsive-map-runtime.js`, `tools/free-placement-runtime.js`, `tools/jack-runtime.js`, `tools/jack-story-runtime.js`, `tools/story-config.json`.
- UI bersama dan lokalisasi · `tools/localization-runtime.js`, `tools/locale/`, `tools/main-menu-runtime.js`, `tools/levels-runtime.js`, runtime panel, dialog dan hasil. Event GDevelop dibangun ulang di `Tower Defense.json` dan layout yang memakai komponen tersebut.

## Validasi pada ekspor GDevelop

- Ketiga scene berhasil dikompilasi dengan nol diagnostik scene. Uji runtime dijalankan di Chrome headless.
- **Combat Stage 1-4** memakai placement, upgrade, damage, dan Gold asli. Strategi empat Star Cannon dengan upgrade menghasilkan kemenangan dengan **20 Lives**, **0 musuh lolos**, **1.610 Gold dari kill** dan **220 Gold tersisa**. Kondisi awal kampanye disiapkan oleh fixture. [Hasil combat](validation/emberfall-ui-natural.json)
- **Sinematik Stage 1-4** diuji terpisah dengan musuh dibersihkan oleh fixture. Sebanyak **96 Nova Wisp dan 65 Void Hound** keluar tepat satu kali per slot. Uji mencakup kecepatan 1×, 2×, 5× dan 10×, Escape, lima keberangkatan, boarding normal, Fireball, audio Jack, hasil, serta klik menuju 1-5. [Hasil boarding](validation/emberfall-ui-boarding-audio.json)
- **Stage 1-5** menguji marker Finish, HP dan mekanik Jack, dialog akhir EN dan ID, urutan portal, Skip, pemberian hadiah sekali, serta Chapter 5 tetap tersembunyi. Uji akhir memakai fixture untuk mengisolasi sinematik. [Finish](validation/emberfall-ui-finish.json) · [Boss](validation/emberfall-ui-boss.json) · [Ending EN](validation/emberfall-ui-ending-en.json) · [Ending ID](validation/emberfall-ui-ending.json) · [Skip](validation/emberfall-ui-ending-skip.json)
- **UI responsif** diuji pada 1280×720, 640×360, 1920×1080, dan kembali ke 1280×720, dengan minimize/restore pada suite terkait. Pemeriksaan mencakup posisi HUD, Gold enam digit, HP lima digit, hasil dua bahasa, pilihan stage dan Game Over. [Evakuasi](validation/emberfall-ui-evac.json) · [Boss HP](validation/emberfall-ui-boss-layout.json) · [Hasil](validation/emberfall-ui-result.json) · [Levels EN](validation/emberfall-ui-levels-en.json) · [Levels ID](validation/emberfall-ui-levels.json) · [Game Over](validation/emberfall-ui-defeat.json)
- **Main Menu dan Settings** menguji tombol, navigasi, pergantian EN/ID, penyimpanan bahasa setelah reload, resize, minimize/restore, dan Settings dalam window fullscreen Chromium. HUD Download Stage 1-2 juga diuji saat resize dan setelah kamera dunia bergerak. [Main Menu](validation/emberfall-ui-menu.json) · [Settings](validation/emberfall-ui-menu-settings.json) · [Download](validation/emberfall-ui-download.json)
- **Replay Stage 1-4** lewat tombol Pilih Stage memulai ulang timer dan jadwal keberangkatan, serta mempertahankan Bahasa Indonesia dan completion yang tersimpan. [Replay](validation/emberfall-ui-replay.json)
- GDevelop menguji transaksi Tower Shop, upgrade, dan penempatan Fusion regional pada **0,5×** menggunakan fixture dana berbasis pendapatan misi. Uji Archive Bahasa Indonesia mencakup 34 entri, kunci chapter, dan batas teks pada panel. [Fusion](validation/emberfall-ui-fusion.json) · [Archive](validation/emberfall-ui-archive.json)

## Batas validasi

Strategi Stage 1-4 dibuktikan menang secara otomatis. Tingkat kesulitan untuk pemain baru, performa FPS pada perangkat lambat, fullscreen paket desktop, dan setiap layar di setiap stage masih memerlukan playtest perangkat. Ekspor mencatat peringatan include Health sebelum bundler validator menambahkan file custom behavior tersebut. Runtime combat dan Health berjalan dalam pengujian.
