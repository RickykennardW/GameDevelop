# Emberfall — Revisi cerita dan cinematic Stage 1-2 sampai 1-4

## Stage 1-2 — Earthquake

Wave terakhir dan unduhan 100% membuka dialog konfirmasi Astra. Setelah itu audio gemuruh dan retakan masuk bersama guncangan kamera dunia yang naik lalu mereda. Kamera menambahkan offset pada posisi follow yang sudah dibatasi oleh map. Retakan energi, debu, batu kecil, dan reaksi kedua karakter mengikuti kurva guncangan. HUD, Tower Shop, dan panel dialog memakai koordinat UI yang tetap. Warden dan Astra kemudian keluar melalui mulut goa, disusul fade dan Mission Complete. Lewati menghentikan suara, membersihkan efek, dan mengembalikan kamera.

## Stage 1-3 — City Under Siege

- Warden dan Astra muncul di kiri bawah di titik aman dekat `(275, 875)` dan `(215, 906)`. Warden berjalan di depan, Astra mengikuti, dan kamera mengikuti keduanya ke kapal. Komando berjalan menyambut mereka. Lewati memindahkan keduanya ke posisi gameplay dekat kapal.
- Command Officer hadir sebagai sprite ramah dengan seragam navy, ivory, dan gold, potret, serta komunikator. Atlas baru memiliki 128 frame untuk empat arah dan delapan animasi. Animasinya mencakup idle, berjalan, berlari, bicara, radio, inspeksi, memberi perintah, dan boarding. Ciri vokalnya berupa cue pendek dengan karakter radio. Komando dan warga tidak masuk daftar target atau hitungan musuh.
- Komando mengunjungi pintu tiga rumah yang sudah ada. Ia memicu animasi inspeksi dan mengeluarkan empat warga per rumah, lalu masing-masing warga berjalan ke titik berkumpul. Perencana rute memperhitungkan footprint bangunan, reruntuhan, dan tower. Radio awal, tengah, dan akhir masuk sekali selama pertahanan. Jumlah wave diambil dari stage. Dalam uji 14 wave, inspeksi selesai pada wave 1, 7, dan 11.
- Ending menunggu final wave, tiga inspeksi, dan 12 warga berkumpul. Komando kembali ke panel generator dan menjelaskan kebutuhan lima menit serta sinyal energinya yang menarik monster. Warga tetap di titik berkumpul. Fade membuka hasil, menyimpan Story Record dan status generator, lalu membuka Stage 1-4.

[Bukti cinematic dan inspeksi](validation/emberfall-revision-3-id.json) · [Tangkapan layar Komando di dekat kapal](validation/emberfall-command.png)

## Stage 1-4 — Last Departure

| Kapal | Waktu simulasi keberangkatan |
| --- | ---: |
| 1 | 01:00 |
| 2 | 02:00 |
| 3 | 03:00 |
| 4 | 04:00 |
| 5 | 05:00 |

Generator memulai hitung mundur 05:00. Survival menjalankan antrean musuh native dengan Nova Wisp dan Void Hound. Kedua jenis musuh memakai statistik dasarnya yang sudah ada dan skala fase survival yang sudah dipakai stage ini. Kapal memakai frame pintu/ramp dan efek mesin saat lepas landas. Penumpang memiliki tujuan boarding per kapal. Komando memberi kabar melalui radio, berlari ke ramp, lalu memainkan animasi boarding kapal kelima sebelum berangkat bersama slot penumpang terakhir.

Setelah seluruh warga dan Komando pergi, Warden dan Astra berjalan ke satu kapal kecil bersama. Kapal terangkat sebelum portal berputar terbuka di tengah map. Jack menggunakan atlas pixel art yang sudah ada. Ia berjalan keluar dan teksnya muncul satu kali, “Aku menemukanmu.” Audio yang diputar berupa geraman undead pendek hasil sintesis lokal. “!!!” menjadi satu reaksi bersama.

Pose persiapan dan serangan Jack mengiringi charge dan lintasan fireball. Dampak melempar kapal berputar melewati batas kanan map. Jack berjalan kembali ke portal dan portal menutup sebelum fade. Finalisasi yang sama melayani alur lengkap dan Lewati, termasuk Lewati saat fireball terbang. Mission Complete, Story Record, dan akses ke Stage 1-5 muncul setelah finalisasi. Tombol lanjutan memakai judul yang diminta. Isi cerita dan data pertarungan Stage 1-5 tetap sesuai checkout awal.

[Bukti cinematic, audio, dan timer](validation/emberfall-revision-4-id-audio.json) · [Bukti Lewati saat fireball](validation/emberfall-revision-4-late-skip.json) · [Tangkapan layar portal Jack](validation/emberfall-jack.png)

## File, event, dan objek

- [Project GDevelop](Tower%20Defense.json), [Game Scene](layouts/game-scene.json), dan [Levels](layouts/levels.json) mendaftarkan enam resource baru dan mengaktifkan event revisi. Ada empat cue audio nonverbal serta satu atlas dan satu potret Komando.
- [Script cinematic bersama](tools/campaign-story-runtime.js) dan [kamera responsif](tools/responsive-map-runtime.js) menangani gempa. [Runtime Outpost](tools/outpost-runtime.js) dan [sekuens Outpost](tools/outpost-story-sequence.js) menangani inspeksi, warga, armada, karakter ramah, serta Jack melalui sprite dan efek pada layer dunia. `Enemy`, `Ground_Decoration`, dan objek Gameplay/UI existing dipakai melalui sistem yang sudah ada.
- [Builder Outpost](tools/build-outpost.py), [konfigurasi Outpost](tools/outpost-config.json), [builder sprite dan vokal](tools/build-emberfall-revision-art.py), [data dialog](tools/story-config.json), dan [lokalisasi](tools/locale/make_locale.py) menjadi sumber authoring. [Runtime kampanye](tools/campaign-game-runtime.js) menahan status clear dan save selama story. [Daftar stage Nova Wisp](tools/creatures.json) mengizinkan Stage 1-4 agar perilaku spawn lama tidak berulang kali mereset HP.
- Perbandingan data terhadap Git mencakup geometri rute, waypoint, collision, statistik musuh dan tower, struktur objek, sistem Fusion, dan data Stage 1-5. Perubahan roster Stage 1-4 membawa estimasi kill Gold dari 1.285 menjadi 1.260. [Pemeriksaan data](validation/emberfall-revision-preservation.json)

## Hasil pengujian

| Uji | Hasil yang teramati |
| --- | --- |
| Kompilasi native GDevelop | MainMenu, Game Scene, dan Levels terkompilasi dengan 0 diagnostik scene. Preview memuat bundel ekstensi Health proyek. |
| Stage 1-2 | Fixture combat menuntaskan wave. Unduhan 100%, offset dunia, posisi UI tetap, pemulihan kamera, keluar goa, dan Lewati terverifikasi. [Normal](validation/emberfall-revision-2.json) · [Lewati](validation/emberfall-revision-2-skip.json) |
| Stage 1-3, tempur | Simulasi pertahanan dengan Star Cannon dan Nebula Bloom menyelesaikan 14 wave, 308 spawn, 20 Lives, dan 563 Gold tersisa. Pembelian, upgrade dan reward memakai sistem native. [Log](validation/emberfall-revision-natural-3.json) |
| Stage 1-3, story dan layar | Fixture combat menguji jalur inspeksi dan seluruh 12 warga berkumpul tanpa fallback. Cue Komando terputar. Lewati awal dan akhir, save/progression, resize 640×360–1920×1080, serta minimize/restore Chromium diuji. [Audio dan Lewati](validation/emberfall-revision-3-skip-audio.json) · [Posisi setelah Lewati](validation/emberfall-revision-3-open-skip.json) · [Resize dan minimize](validation/emberfall-revision-3-resize.json) |
| Stage 1-4, tempur | Dua Star Cannon dengan upgrade berbayar menang dengan 20 Lives dan 0 leak. Dari 126 spawn diperoleh 1.260 kill Gold, 150 clear Gold, dan 360 Gold tersisa. QA membuka akses awal lewat data save uji, lalu menjalankan combat tanpa suntikan damage atau Gold. [Log](validation/emberfall-revision-natural-4.json) |
| Stage 1-4, story | Uji integrasi menggunakan jam dan antrean spawn native, lalu melepas enemy dari scene untuk mengisolasi cinematic. Kelima jadwal, 12 penumpang, boarding Komando, kecepatan x1/x2/x5/x10, Escape pause, satu cue Jack yang benar-benar terputar, fireball, portal menutup, dan unlock 1-5 terverifikasi. [Alur EN](validation/emberfall-revision-4-en.json) |
| Stage 1-4, kalah | Tanpa tower, Lives habis pada 89,3 detik simulasi. Cinematic Jack, hasil kemenangan, dan akses ke 1-5 tetap tertutup. [Log](validation/emberfall-revision-4-defeat.json) |
| Regresi | Tower Shop, placement, upgrade, Gold, Lives, Fusion regional dengan 0,5×, Refinery, serta Galactic Archives diperiksa dalam preview native. Lokal EN/ID memiliki 926 key terjemahan. [Fusion dan pause](validation/emberfall-revision-fusion.json) · [Clear Refinery](validation/emberfall-revision-refinery.json) · [Restore dan payout](validation/emberfall-revision-refinery-restore.json) · [Archives](validation/emberfall-revision-archive.json) · [Geometri dan slot placement](validation/emberfall-revision-geometry.json) |

## Batas verifikasi

- Uji tempur menjalankan strategi otomatis. Tingkat kesulitan untuk pemain manusia dan semua pola penempatan tower masih perlu playtest. Jika pemain membuat jalan warga buntu, pemulihan berbatas waktu menyelesaikan transisi dari posisi aman terakhir agar misi tetap bisa selesai. Skenario normal teruji tanpa pemulihan tersebut. Uji dengan tujuan boarding pribadi yang sengaja dibuat tak terjangkau juga memastikan cinematic tetap bisa selesai. [Uji pemulihan](validation/emberfall-revision-4-blocked.json)
- Cue Komando, Warden, Astra, dan Jack dibuat secara lokal tanpa dub. Pemutaran audio dibuktikan melalui mixer native dan posisi visual diperiksa di Chromium.
- Pemeriksa hash mentah Nova Wisp mendeteksi perbedaan CRLF/LF pada satu file checkout Windows. Isi file cocok dengan Git awal dan fingerprint setelah normalisasi line ending. File sprite, statistik, dan animasi terkunci cocok.
- Pengeditan langsung dilakukan di project aktif. Preview merupakan hasil kompilasi untuk pengujian. Tidak ada backup atau salinan project sumber yang dibuat.

