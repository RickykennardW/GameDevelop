# Pemulihan proyek GDevelop original

Proyek yang dipulihkan adalah `C:\Users\My ASUS\OneDrive\Documents\GitHub\GameDevelop\Tower Defense.json`. Merge `989adf8` menyimpan penanda konflik sebagai teks di Game Scene dan tiga file pendukung. Project induk valid, tetapi editor gagal saat membaca scene yang tersimpan sebagai file terpisah.

## Perbaikan

- `layouts/game-scene.json` memakai hasil pemulihan yang sudah diuji di GameDevelop-Fresh. Penanda konflik dihapus dan deklarasi `OutpostConfig` pertama yang usang dibuang. Deklarasi lengkap serta data object, instance, layer, dan event tetap tersedia.
- `tools/chapter-maps.json` mempertahankan pintu masuk monster terbaru. Pemulihan juga membawa kembali `RouteBase: none` dari sisi Stage 1-5 sehingga hasil build berikutnya sesuai dengan scene aktif yang menyembunyikan bangunan Finish.
- `tools/emberfall-revision-qa.js` dan `tools/jack-story-qa.js` memakai resolusi konflik dari GameDevelop-Fresh.

Main project, aset, extension, MainMenu, Levels, runtime gameplay, dan data simpan pengguna tidak ditulis ulang. Pengujian browser memakai profil tersendiri.

## Validasi folder original

- **795 JSON** valid dan **1.088 file sumber** diperiksa untuk penanda konflik. Pemeriksaan split file, object, layer, instance, folder editor, kecocokan event dengan source, gambar, dan resource melewati **15.582 pemeriksaan struktural**.
- **2.020 resource** terdaftar tersedia dengan ejaan path yang tepat, terdiri dari 1.709 gambar, 307 audio, dan 4 font. Sebanyak **2.453 file aset yang dilacak Git** masih ada dan direktori aset cocok dengan Git pada saat dipulihkan.
- **GDevelop 5.6.289-0** mengompilasi MainMenu, Game Scene, Levels, dan extension Health dengan nol diagnostik scene. Editor desktop menampilkan path proyek original pada judul jendelanya. Verifikasi scene dan gameplay dilakukan melalui preview native terpisah. Alat Computer Use gagal menginisialisasi kernel sehingga tab editor tidak diperiksa satu per satu lewat UI.
- Preview native menjalankan **MainMenu → Levels → Game Scene**, menguji pergantian EN/ID, dan menginisialisasi ketiga kartu Tower Shop. Uji lainnya memeriksa spawn dan pintu masuk di **25 stage**, evakuasi Stage 1-4, pembukaan dan ending Jack, Story Records, unlock, serta placement Fusion regional pada 0,5×. Uji Archive dengan ekspektasi roster terbaru menampilkan **35 entri**, termasuk Squire milik Joker. Suite ini memakai fixture untuk membuka dan mencapai bagian gameplay yang diperiksa. Seluruh suite preview tersebut mencatat nol error konsol.

Validator lama untuk peta dan Fusion masih memakai hitungan event dari versi lebih awal. Validator Campaign lama juga menolak perbedaan nama Stage 1-3 antara konfigurasi sumber dan Levels yang sudah ada sebelum pemulihan. Suite Archive lama masih mengasumsikan Squire belum masuk roster. Pemeriksaan ini tidak dilaporkan lulus. Exporter mencatat peringatan include Health sebelum bundler validator memasang extension tersebut pada preview. GameDevelop-Fresh menjadi sumber resolusi konflik saja. Tidak ada autosave atau backup yang dibuat untuk pemulihan ini.
