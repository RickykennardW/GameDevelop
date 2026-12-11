# Perbaikan Stage 1-1 dan 1-2 — The Last Starlight

## Penyebab dan perbaikan

- **Ending Stage 1-1.** Director sebelumnya memilih sudut kanan atas dari ukuran permukaan map, lalu menggambar panorama dan tulisan tujuan. Sekarang titik tujuan berasal dari waypoint Enemy Spawn yang juga dipakai oleh `SpawnMarker` dan aset `RouteSpawn`. Setelah melihat Nova Wisp hancur dan membicarakan sinyal, Warden serta Astra berjalan ke goa menggunakan animasi yang sudah ada. Warden melewati mulut goa lebih dulu. Visibilitas keduanya mengikuti kedalaman di dalam ambang. Fade sampai hitam mendahului Mission Complete. Dialog suara misterius tetap satu baris: “Aku menemukanmu.”
- **Skip.** Handler lama menghentikan path di posisi saat itu. Kini Skip menghentikan path, membatalkan aksi dialog tertunda, mematikan efek dan kamera, lalu menerapkan anchor dari scene. Ending 1-1 dan 1-2 memosisikan kedua karakter di balik mulut goa dan menyembunyikan mereka. Opening 1-2 mengembalikan Warden ke posisi penjaga dan Astra ke sisi pemancar, menutup cinematic, dan menyiapkan unduhan pada 0%. Completion dan Story Record tetap memakai fungsi simpan kampanye yang idempoten.
- **Opening dan ending Stage 1-2.** Opening dimulai dengan perjalanan dari ambang goa. Warden memimpin dan dialog investigasi baru terbuka setelah keduanya mencapai pemancar. Seusai wave 12, unduhan mencapai 100% sebelum dialog keberhasilan, gempa dengan shake, percikan dan batu jatuh, serta dialog kembali melapor ke Komando. Keduanya keluar melalui mulut goa yang sama. Pencarian jalur menggunakan bangunan, tower, dan footprint batu asli. Pengecualian untuk visual spawn terbatas pada lintasan pendek melewati ambang; placement dan spawn tetap memakai collision biasa.
- **Download Card.** Satu container di `CampaignUI` berada di tengah atas viewport gameplay, di bawah batas HUD, audio, dan Dev. Posisi dihitung dari tepi kiri Tower Shop. Card memakai border emas, latar violet gelap, dan progress bar. Progress mengikuti wave yang sudah selesai dan dibatasi pada 100%. Card dilepas saat masuk Main Menu.
- **Kamera Stage 1-2.** Controller lama menargetkan pemancar hampir sepanjang ending, dan penerapan kamera belum membatasi target terhadap ukuran gambar dunia. Sekarang controller goa mengikuti midpoint karakter yang terlihat, memberi ruang untuk dialog, dan membatasi pusat serta zoom terhadap gambar map dan viewport gameplay. Tepi dipusatkan ketika gambar lebih kecil dari area pandang. Setelah selesai atau Skip, framing gameplay biasa mengambil alih lagi. Pengamatan frame mengukur sisi kosong maksimum sekitar 1% pada 1920×1080 dan 2,2% pada 640×360.
- **Dev Speed.** Panel Dev menambahkan 1×, 2×, 5×, dan 10×. Pilihan aktif muncul di label. Pada 5× dan 10×, scene menjalankan langkah native berdurasi simulasi maksimal 16,67 ms dan menggambar sekali per frame host. Wave, tower, projectile, status dan skill membaca clock GDevelop yang sama. Cinematic memakai 1×, Pause menghentikan clock, dan Fusion mempertahankan 0,5×. Pilihan Dev bersifat lokal pada scene. Saat Dev dimatikan, mode wave reguler kembali menentukan speed.

Untuk keterbacaan, jalur dan tower tetap punya ruang visual sendiri, sementara objective ringkas dan toko berada di area terpisah. Referensinya adalah hierarki gameplay Bloons TD 6. Art, UI, dan aturan Celestial tetap berasal dari project ini. [Bloons TD 6 oleh Ninja Kiwi](https://store.steampowered.com/app/960090/Bloons_TD_6/)

## File dan event

| Bagian | Perubahan |
| --- | --- |
| Story dan navigasi | `tools/campaign-story-runtime.js` menambahkan `cavePassage`, `cavePath`, `startCaveDeparture`, `advanceCaveDeparture`, `finishCaveDeparture`, dan `followCaveActors`. `configureSignalJunction` mengelola walk-in, dialog, progress, gempa, walk-out, dan cleanup. |
| Kamera dan wave input | `tools/responsive-map-runtime.js` menerapkan framing goa pada layer dunia. `tools/campaign-game-runtime.js` memagari wave 1-2 sampai opening selesai atau dilewati. |
| Dev Panel | `tools/developer-cheats-runtime.js` menangani pilihan speed dan langkah native, dengan prioritas dari cinematic, pause, dan Fusion. |
| Teks dan build | `tools/story-config.json` dan `tools/locale/` memuat dialog English dan Indonesia. Event dan data disematkan ke `layouts/game-scene.json`, `layouts/levels.json`, dan `Tower Defense.json` aktif. |

Pemeriksaan Git terhadap baseline `2380976` menemukan 2.535 resource, objek, instance, layer, variabel scene, collision map, dan data level tetap sama. Perubahan Story terbatas pada dua misi. Tidak dibuat backup atau duplikat source project. [Audit struktur](validation/cave-preservation.json)

## Uji pada preview GDevelop

| Uji | Hasil |
| --- | --- |
| Stage 1-1 | Nova Wisp, satu dialog anonim, dialog sinyal, dua karakter masuk secara berurutan, fade hitam, lalu progres tersimpan. Uji cerita memakai damage fixture. [Indonesia](validation/cave-stage11-id.json) · [English](validation/cave-stage11-en.json) |
| Stage 1-2 | Perjalanan masuk, dialog pemancar, unduhan 0–100%, gempa, perjalanan keluar, fade, completion dan pembersihan objective. Kedua Story Record tersimpan. Uji cerita memakai damage fixture. [Indonesia](validation/cave-stage12-id.json) · [English 640×360](validation/cave-stage12-en-small.json) |
| Skip | Opening 1-2 diuji saat baru berjalan, menjelang tujuan, dan saat dialog aktif. Ending diuji saat kamera mengikuti perjalanan dan saat Warden mencapai ambang. [Awal](validation/cave-opening-early.json) · [Pertengahan opening](validation/cave-opening-mid.json) · [Menjelang tujuan](validation/cave-opening-late.json) · [Dialog pemancar](validation/cave-opening-dialogue.json) · [Dialog detektor](validation/cave-enter-dialogue.json) · [Masuk 1-1](validation/cave-enter-mid.json) · [Ambang 1-1](validation/cave-enter-door.json) · [Keluar 1-2](validation/cave-exit-mid.json) · [Ambang keluar](validation/cave-exit-late.json) · [Dialog ending 1-2](validation/cave-exit-dialogue.json) |
| Kamera ending | Kedua karakter tetap terlihat selama resize dan minimize/restore dari 640×360 sampai 1920×1080. [Kamera](validation/cave-exit-resize.json) · [Tangkapan layar](validation/cave-exit.png) |
| Download UI | 640×360 sampai 1440×900, minimize/restore jendela, dan perubahan kamera. Posisi card tetap dalam batas viewport gameplay dan label tetap terbaca. [Resize](validation/cave-download-resize.json) · [Tangkapan layar](validation/cave-download.png) |
| Dev Speed | Clock 1×/2×/5×/10×, cinematic 1×, pergerakan/proyektil dan damage pada 10×, slot spawn unik, skill serta status Void Golem, pause/resume, Dev off, dan build non-preview. Timer uji native mencapai 300 detik gameplay dari sekitar 30 detik input waktu host pada 10×. [Speed](validation/cave-dev-speed.json) · [Timer](validation/cave-native-timer.json) · [Release](validation/cave-dev-release.json) |
| Gameplay dan ekonomi | Strategi Star Cannon dan Nebula Bloom menang 10/10 di 1-1 dengan 20 Lives dan 787 Gold, serta 12/12 di 1-2 dengan 20 Lives dan 510 Gold. Kontrol satu Star Cannon tanpa upgrade kalah di wave 9 pada 1-1. Kedua run pemenang memakai Gold dan damage hasil permainan. Uji tersendiri memeriksa pengurangan Lives saat leak dan respons shield, serta biaya dan collision Refinery. [Combat 1-1](validation/cave-native-combat11.json) · [Combat 1-2](validation/cave-native-combat12.json) · [Kontrol 1-1](validation/cave-control11.json) · [Refinery](validation/cave-refinery12.json) |
| Fusion dan Pause | Sumber Fusion dibeli dari Shop memakai saldo fixture. Penempatan regional, Escape, prioritas input dan pemulihan 0,5× lulus. [Fusion/Pause](validation/cave-fusion-pause.json) |

## Batas verifikasi

**Stage 1-4 pada checkout aktif adalah Furnace Trail dengan 15 wave.** Data stage itu tidak memiliki mode survival 05:00. Stage 1-4 tidak diedit sesuai batas pekerjaan, sehingga uji 300 detik dijalankan pada timer GDevelop di scene uji. Durasi wall-clock pada perangkat pemain, performa x10 dalam gelombang terpadat, dan pengalaman manusia belum diukur.

Kompilasi native tiga scene menghasilkan nol diagnostic. Auditor lama `validate-chapter-maps.py` berhenti karena mengharapkan 13 event inisialisasi. Jumlah pada HEAD dan project hasil edit sama-sama 21. Audit struktur langsung dan uji runtime dicantumkan di atas.

