# The Last Starlight — Kartu Campaign dan reward summon Jack

## Reward Void Hound

Summon Jack memakai lookup yang sama dengan Void Hound wave biasa. Di Stage 1-5 nilai aktifnya **10 Gold per kill**, menggantikan nilai tetap 1 Gold. Satu summon penuh berisi 20 Void Hound dan menghasilkan **200 Gold** jika semuanya terbunuh. Di luar Campaign, lookup memakai reward dasar Void Hound. Payout tetap melalui event kematian native dan penanda `RewardPaid`. Enemy yang mencapai Finish tetap mengikuti aturan kehilangan Lives. Reward summon boss lain, statistik Jack, dan jumlah summon tetap mengikuti konfigurasi masing-masing.

## Pemilihan Stage

Tutorial berada sebagai kartu tambahan yang sejajar dengan sisi kiri Campaign, di bawah node Stage 1-1. Judul dan subjudul **PROLOG / MAIN ULANG** memiliki ruang sendiri. Tombol tersebut masih menjalankan replay Prologue melalui alur penyimpanan yang sama.

Seluruh 25 kartu memakai template yang sama. ID stage dan judul dipisah. Judul diukur hingga dua baris dan ditempatkan di bawah ornamen. Thumbnail memakai area yang dihitung setelah pengukuran judul, stat, dan deskripsi. Wave atau waktu survival, Gold, dan Lives disusun dalam tiga kolom. Narasi memakai hingga tiga baris dan dipisahkan dari **MULAI MISI** melalui jarak yang konsisten. Stage 1-5 memakai template ini dengan thumbnail map asli dan status **BOS / DIKALAHKAN**. Bahasa dapat diperbarui saat layar Campaign sedang terbuka.

## Narasi Chapter 1

| Stage | Bahasa Indonesia | English |
| --- | --- | --- |
| 1-1 | Di pos kaldera barat, satu Nova Wisp menolak lenyap. | At the western caldera post, a lone Nova Wisp refuses to fade. |
| 1-2 | Astra dan Warden melacak sinyal ke relai dan bergegas menyalin datanya. | Astra and Warden trace the signal to a relay and rush to save its data. |
| 1-3 | Ember Hollow dikepung. Komando meminta bantuan saat warga mengungsi. | Ember Hollow is under siege. Command calls for help as families flee their homes. |
| 1-4 | Ember Hollow terbakar. Kapal terakhir menjadi harapan kota. | Ember Hollow burns below the landing pad. The last ship is the city’s final hope. |
| 1-5 | Di reruntuhan Emberfall, Jack kembali menghadang Astra dan Warden. | Amid Emberfall’s wreckage, Jack returns to face Astra and Warden. |

Chapter 2–5 juga memakai narasi singkat per stage dalam kedua bahasa. Nama stage dan konten misi mengikuti Campaign yang sudah ada.

## File dan event

- `tools/levels-runtime.js` mengatur layer CampaignUI pada scene Levels, termasuk kartu, thumbnail, stat, status, Tutorial, dan tombol mulai.
- `tools/locale/make_locale.py` dan `tools/locale/{en,id}.json` memuat narasi dan label baru.
- `tools/jack-runtime.js` dan `tools/jack-config.json` memperbarui event summon dalam Game Scene. Event kematian bersama tetap sebagai pemilik transaksi Gold.
- Runtime dan konfigurasi dibangun ulang ke `Tower Defense.json`, `layouts/levels.json`, dan `layouts/game-scene.json`. Suite yang diperbarui adalah `tools/campaign-resize-qa.js`, `tools/campaign-qa.js`, dan `tools/jack-boss-qa.js`.

## Pengujian ekspor GDevelop

- **Kartu Campaign** · Seluruh 25 kartu diperiksa dalam EN dan ID pada 1280×720, 960×540, 640×360, 1920×1080, kembali ke 1280×720, serta setelah minimize/restore nyata di Chromium. Pemeriksaan mencakup pergantian bahasa, batas judul, thumbnail, tiga kolom stat, narasi, status Boss, tombol, dan posisi Tutorial. Fixture membuka Chapter 5 untuk pengujian, lalu mengembalikannya ke kondisi tersembunyi. [Uji responsif](validation/campaign-polish-cards.json) · [Tangkapan layar Stage 1-5](validation/campaign-polish-stage-1-5.png)
- **Pertarungan Jack** · Uji regresi memeriksa 50.000 HP, kecepatan, stun tiga detik, dua gelombang summon, jalur Hound, Lives saat Hound mencapai Finish, dan pembatalan summon saat Jack kalah. [Uji boss](validation/campaign-polish-jack-combat.json)
- **Reward** · Hound wave biasa membayar 10 Gold. Satu Hound summon mati oleh proyektil Star Cannon dan membayar 10 Gold. Fixture memberi damage tower kepada 9 Hound pada frame yang sama di ×5 dan 10 Hound pada ×10. Gold bertambah 90 dan 100, lalu tetap pada nilai yang sama setelah cleanup. Total terukur 200 Gold untuk 20 summon. [Uji reward](validation/campaign-polish-jack-gold.json)
- **Tutorial** · Klik kartu dari Levels pada 640×360 membuka replay Prologue. Replay lengkap sampai kembali ke Levels mempertahankan unlock Campaign. [Uji replay](validation/campaign-polish-tutorial.json)
- **Navigasi** · Uji integrasi meluncurkan 25 stage, memeriksa status terkunci, hasil Chapter 1 yang kembali ke briefing Chapter 2, restart, replay, dan save. Fixture mempercepat combat dengan damage besar. [Uji Campaign](validation/campaign-polish-navigation.json)
- **Balance alami** · Strategi otomatis `mixed-area` Stage 1-5 dari laporan sebelumnya tetap kalah pada wave terakhir. Run ini berakhir dengan 0 Lives, 4.878 Gold dari kill dan 2.201 Gold tersisa, tanpa fixture Gold atau damage. Run sebelumnya mencatat 3.408 Gold dari kill dan 731 Gold tersisa. Selisih dua run menunjukkan dampak ekonomi pada strategi tersebut. Kemenangan alami dan tingkat kesulitan bagi pemain masih perlu playtest terpisah. [Hasil combat](validation/campaign-polish-natural.json) · [Hasil sebelumnya](validation/jack-final-natural.json)
- Ketiga scene berhasil dikompilasi dengan nol diagnostik scene. Validator mencatat peringatan include Health sebelum menambahkan bundle custom behavior. Health dan payout berfungsi melalui native event pada preview yang diuji.

Folder lampiran yang tersedia berisi brief teks. Pemeriksaan visual memakai screenshot baru dari preview GDevelop.
