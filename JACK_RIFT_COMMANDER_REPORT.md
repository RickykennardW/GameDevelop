# Jack — The Rift Commander

## UI dan atribut Stage 1-5

| Item | Sebelum | Sesudah |
| --- | --- | --- |
| Max HP | 2.800 | **50.000** |
| Kecepatan Jack | 34 | **32,3** unit dunia/detik, hasil 34 × 0,95 |
| Stun tower | 1,5 detik | **3 detik simulasi** melalui pemeriksaan stun existing |
| Void Hound per cast | 5 + 5 | **10 + 10**, batch kedua satu detik setelah batch pertama |
| Cooldown summon | 25–30 detik | **25–30 detik setelah recovery** |

Pada 1280 × 720 panel berukuran **416 × 72 px** di **(468, 22)**, 12 px di kanan DEV. Batas kanannya 154 px dari awal Tower Shop. Panel memakai koordinat layar, menjaga margin minimal 20 px, dan turun ke bawah HUD dalam ruang yang sempit. Potret, nama, judul, HP saat ini/maksimum, persentase, penanda fase 50%, dan info skill tetap tampil. Notifikasi discovery bergeser bila akan bertabrakan dengan panel. [Tangkapan layar panel](validation/jack-final-hud.png) · [Log resize dan minimize](validation/jack-final-layout.json)

Fireball memakai target tower dan aturan pemulihan yang sudah ada. Animasi Cast memakai sprite Jack existing. Void Hound memakai AI, waypoint, HP fase, perhitungan Lives, dan reward native. Runtime memesan 20 lokasi sepanjang jalur sebelum cast, dengan jarak dari tower, penghalang, dan Finish. Batch yang belum muncul dibatalkan ketika Jack kalah. Jika titik aman tidak cukup, Jack menunda cast dan mencari kembali saat bergerak. [Log combat native](validation/jack-final-combat.json)

## Opening, entrance, dan ending

1. Kamera membuka dari reruntuhan dan kapal rusak yang masih berasap. Warden menolong Astra. Dialog manual EN/ID membahas Nova Wisp, kemungkinan Jack kembali, dan persiapan pertahanan. Astra mengaktifkan perangkat, kedua penjaga berjalan ke pos, dan Celestial Shield aktif sebelum kontrol gameplay kembali.
2. Jack hanya muncul melalui spawner **Wave 14**. Kamera mengikuti Jack sebentar saat keluar melalui Rift vertikal, kartu nama tampil, dan musik The Fallen Commander mulai. Penempatan tower tetap tersedia sebelum wave dimulai.
3. Pada HP nol, AI dan serangan Jack berhenti, target native dilepas, dan model cerita mempertahankan Jack di lokasi jatuhnya. Setelah wave benar-benar beres, kedua penjaga mendekat mengikuti jalur yang menghindari footprint map dan tower. Jack membuka Rift terakhir dan menyampaikan pesan tentang Yang Mulia lewat teks.
4. Astra dan Warden meraih tangan satu sama lain. Partikel tersedot ke cakram, gerakan keduanya diperlambat lalu dipercepat ke arah pusat, dan mask elips interior serta mask sisi luar menutup tubuh saat melintasi Rift. Jack tertawa, retakan padam, dan jasadnya tetap terlihat di Emberfall sebelum kedua penjaga tersedot. Portal menutup, cahaya ungu hilang, dan adegan fade.
5. Alur lengkap dan Lewati menyimpan kematian Jack, hilangnya kedua penjaga ke Rift, Story Record, dan penyelesaian Chapter 1. **Chapter 01 Complete / Emberfall / To Be Continued** muncul setelah finalisasi. Tidelands terbuka dari Chapter Selection dan Chapter 5 tetap tersembunyi.

[Bukti opening](validation/jack-final-opening.json) · [Alur ending](validation/jack-final-story.json) · [Lewati saat tarikan portal](validation/jack-final-skip.json) · [Tangkapan layar masking portal](validation/jack-final-rift.png)

Efek memakai audio project yang sudah ada, termasuk JackLowGrowl, JackAttackGrunt, JackSummonRoar, JackDefeatGroan, JackDeath, JackLaughSinister, dan embusan akhir. RiftCharge, RiftOpen, GroundRumble, StoneCrack, RiftSuction, RiftPass, dan RiftClose mengiringi portal. FireGather, FireThrow, dan FireImpact mengiringi fireball. Dialog Jack tetap manual, dengan vokal Undead nonverbal melalui mixer existing.

## File dan lingkup

- [Data boss](tools/jack-config.json), [balance kampanye](tools/balance-config.json), dan [data kampanye](tools/campaign-config.json) menyimpan angka yang disinkronkan ke scene oleh [builder Jack](tools/build-jack.py).
- [Runtime Jack](tools/jack-runtime.js), [panel boss](tools/campaign-game-runtime.js), [director cinematic](tools/jack-story-runtime.js), dan [director cerita bersama](tools/campaign-story-runtime.js) memakai objek Enemy, HUD, Tower Shop, dan rig visual existing.
- [Data dialog dan Story Records](tools/story-config.json), [lokalisasi](tools/locale/make_locale.py), [Game Scene](layouts/game-scene.json), [Levels](layouts/levels.json), dan [project GDevelop](Tower%20Defense.json) memuat perubahan. Audit terhadap Git menemukan konfigurasi boss lain, geometri, daftar wave, objek, sprite, dan resource registry tetap sama.

## Hasil dan batas pengujian

- Kompilasi ketiga scene native selesai dengan 0 diagnostik. Preview menyertakan bundel Health existing. Ada 966 entri lokalisasi dengan terjemahan ID.
- Uji fixture native memverifikasi portal entrance, 50.000 HP, fase 50%, damage tower, stun yang berhenti saat Pause dan mengikuti ×5/×10, serta 20 Void Hound. Jeda batch terukur 1,00 detik. Cooldown sampel 26,50 detik. Uji juga memverifikasi pembatalan 10 kemunculan yang masih menunggu ketika Jack kalah, satu reward Gold per kill, dan kehilangan Lives normal bila musuh mencapai Finish.
- Uji cerita menggunakan fixture wave/damage agar cinematic bisa diperiksa dari awal sampai akhir. Status save dan Gold dibandingkan setelah finalisasi kedua. Ending Stage 1-4 juga dijalankan sebagai regresi. [Stage 1-4](validation/jack-final-stage-4.json) · [Fusion](validation/jack-final-fusion.json) · [Refinery](validation/jack-final-refinery.json)
- **Kemenangan tempur alami belum terverifikasi.** Strategi otomatis standar dengan pembelian dan upgrade berbayar masuk Wave 14 dengan 20 Lives, lalu kalah. Varian Star Cannon jalur kecepatan juga kalah pada Wave 14. Dua strategi fokus tambahan kalah pada Wave 12 dan 11. Nilai 50.000 HP dipertahankan. Durasi frame pada perangkat pemain dan tingkat kesulitan untuk pemain manusia belum diukur. [Strategi standar](validation/jack-final-natural.json) · [Jalur kecepatan](validation/jack-final-natural-speed.json) · [Star Cannon fokus](validation/jack-final-natural-focus.json) · [Solar Prism fokus](validation/jack-final-natural-prism.json)
- Uji Monster Archive khusus Jack memeriksa entri terkunci dan penemuan setelah kalah. Suite Archive menyeluruh berhenti pada pemeriksaan kecocokan roster global. Data roster kampanye dan pembentukan roster melalui Creature Runtime cocok dengan Git awal. [Log Archive menyeluruh](validation/jack-final-archive.json)
- Uji Audio Settings dalam Stage 1-5 membuka panel, mengganti mute SFX dua kali, dan menutupnya sambil menjaga wave tetap menunggu. [Log combat native](validation/jack-final-combat.json)

Satu-satunya lampiran yang tersedia adalah brief teks. Pemeriksaan visual memakai tangkapan layar preview project di atas. Tidak ada backup atau duplikat project sumber yang dibuat, dan Chapter 2 tidak dikembangkan dalam perubahan ini.
