# Control

[Riwayat perubahan](changes/README.md) · [Core lokal](core.py) · [Migrasi](database/README.md)

`control/` menyimpan aturan, peran, prosedur, dan kode yang berlaku untuk semua bounty. Data kerja sebuah bounty berada di [`rooms/`](../rooms/README.md). Dengan pemisahan ini, perubahan pada panduan agent dapat ditinjau bersama tanpa menyalin isi seluruh room.

## Kontrak interaksi

| Komponen | Tanggung jawab | File terkait |
| --- | --- | --- |
| Worker | Menyelesaikan satu penugasan dengan data room, skill relevan, dan kontrak hasil | [Agent](agents/README.md), [skill](skills/README.md) |
| Orchestrator | Memvalidasi hasil, menghitung skor, membuat intent, merutekan state, dan menjalankan ulang tahap yang aman | [Orchestrator](orchestrator/README.md) |
| State | Menyimpan data checkpoint dan event pada operasi yang sama | [Database](database/README.md) |
| Adapter | Menyambungkan worker lokal atau Hermes, serta mengirim instruksi manusia melalui interface CLI | [Adapter](adapters/README.md) |

Agent mengembalikan envelope `payload` dan `cost_usd`. Orchestrator memvalidasi payload, menyimpan jejak, lalu meneruskan hanya konteks yang ada di checkpoint. Misalnya, `research.json` menghubungkan strategi ke daftar syarat wajib dan metode cek. Reviewer memakai ID persyaratan yang sama, sehingga setiap temuan dapat ditelusuri ke brief.

## Cara operasi

Untuk memilih cara menjalankan stage, persetujuan, dan jadwal, buka [panduan penggunaan](../docs/penggunaan.md).

Jalankan `python -m control.cli --help` dari akar checkout dengan environment Python yang sudah dipasang. Opsi global `--workspace`, `--policies`, dan `--worker` ditulis sebelum subcommand.

| Perintah | Efek |
| --- | --- |
| `discover` | Minta Scout adapter mengambil katalog. Input baru didaftarkan sebagai `DISCOVERED`. Sumber yang sudah punya room dilewati. |
| `add PATH` | Daftarkan satu peluang yang sudah diketahui dari JSON. |
| `tick [BOUNTY_ID]` | Jalankan satu transisi yang siap, dengan paling banyak satu panggilan worker. |
| `run --max-steps 50` | Jalankan transisi berurutan sampai tidak ada yang siap atau batas langkah tercapai. |
| `status [BOUNTY_ID]` | Baca status SQLite, nomor percobaan, biaya tercatat, dan hash eksekusi jika ada. |
| `resume BOUNTY_ID` | Buka checkpoint `BLOCKED` atau `WAITING_HUMAN` yang dapat dipulihkan. Untuk rekonsiliasi, yang dibuka kembali adalah pencarian receipt. |
| `authorize BOUNTY_ID SHA256 [ap-ID]` | Setujui pengiriman live untuk kandidat tertentu ketika kebijakan membutuhkan persetujuan per room. |
| `repair-files BOUNTY_ID` | Buat ulang proyeksi checkpoint dari SQLite. Artefak pengguna dan bukti asli tetap disimpan di room atau backup. |
| `result BOUNTY_ID OUTCOME --source SOURCE` | Catat hasil akhir setelah receipt. Hasil ini membawa mode room yang sama. |

Untuk operasi berkala, jadwalkan `tick` atau `run` via supervisor sistem sesuai frekuensi yang diinginkan. `run` keluar ketika hanya ada tahap dengan `not_before` di masa depan. Jadwal berikutnya membaca checkpoint yang sama.

## Saat mengubah workflow

Sesuaikan [kontrak](contracts/README.md), [policy](policies/README.md), [definisi agent](agents/README.md), dan [pengujian](tests/README.md) jika sebuah perubahan memengaruhi handoff atau state. Gunakan [contoh room](../rooms/example-bounty/README.md) untuk mengecek bahwa pola baru dapat dijelaskan lewat artefak yang nyata.

## Chat ABONT

Sesudah instalasi, gunakan satu workspace baru per skenario. Contoh berikut memakai data lokal dan bisa dijalankan dari root repo.

```sh
python -m control.cli --workspace .runtime/preview chat '/mode semi-auto'
python -m control.cli --workspace .runtime/preview chat 'Garap bounty gratis $1–2, tunjukkan preview sebelum submit'
python -m control.cli --workspace .runtime/preview chat '/progress A'
python -m control.cli --workspace .runtime/preview chat '/submit A v2'

python -m control.cli --workspace .runtime/auto chat '/mode auto'
python -m control.cli --workspace .runtime/auto chat 'Garap yang reward $1–2, free entry, masih open sampai submit'
```

| Kebutuhan | Sintaks yang diproses |
| --- | --- |
| Mencari saja | `/scout --free --open --min-reward 1 --max-reward 2`, lalu `/filter --min-hours 12`. Daftar tersimpan terpisah dari antrean. Respons menyertakan snapshot_id. Jika huruf berubah tujuan, gunakan ID lengkap atau A@scout-ID dengan ID snapshot asli. |
| Melangkah manual | `/select A`, `/research A` atau `/plan A` menghasilkan analisis dan plan dalam satu tahap. `/execute A` berhenti setelah build, `/review A` menjalankan review dan perbaikan sampai preview. |
| Mengirim | `Garap A sampai submit` atau setelah preview gunakan `/submit A v2` sesuai nomor aktual. `/revise A perbesar tombol` meminta revisi dan preview baru. Izin live per-room juga memerlukan `authorize` dengan hash dari status. |
| Approval | Di semi-auto, `Garap yang gratis $1–2` berhenti di selection. Balas `/approve A` untuk pilihan atau plan. Preview membutuhkan `/submit A v2` sesuai versi. Untuk live sertakan ID approval di akhir. Tambahkan “sebelum build” untuk berhenti di plan atau “preview sebelum submit” untuk memeriksa hasil. Periksa gates pada respons. |
| Beberapa pilihan | `Garap A dan C sampai preview` atau `Approve A dan C` berlaku berurutan. Bila salah satu gagal, cek /jobs sebelum mengulang. |
| Posting manual | Untuk kandidat dengan requires_manual_post, kirim `/post A https://x.com/USER/status/123` lalu periksa preview. Parser memeriksa bentuk URL. Transport tujuan harus memeriksa isi dan akun. |
| Pemantauan | `/jobs`, `/workers`, `/status` dan `/policy` mengembalikan snapshot workspace. `/queue` menyaring tugas otomatis yang tidak ditahan. `/history A` menampilkan event. `/report today` menyaring pekerjaan dengan aktivitas hari ini WIB. |
| Kendali | `/pause A` dan `/reject A` menahan tugas. `/resume A` atau `/retry A` membuka checkpoint yang bisa dipulihkan. `/cancel A` menghentikan transisi berikutnya. Pemeriksaan kiriman lama tetap berlangsung. |
| Jadwal | Dalam mode auto gunakan `Setiap 2 jam selama 24 jam cari bounty gratis reward $1–2 maksimal 5 submit per hari`. Kata cari hanya memperbarui katalog. Untuk kerja otomatis gunakan “Setiap 2 jam selama 24 jam garap bounty gratis sampai submit, maksimal 5 submit per hari”. Panggil `cycle` berkala melalui scheduler host. `/stop` menghapus jadwal dan menahan pekerjaan berikutnya. |

Untuk memulai pekerjaan dari pencarian, tulis kata kerja yang jelas seperti “cari dan garap”. Menyebut “approve” atau “langsung submit” saja dalam pencarian tidak memulai build. Pertanyaan seperti “Garap A sampai submit?” ditolak sebelum pembuatan mandat. Pisahkan pertanyaan dari instruksi kerja.

Parser mengenali kata kerja, rentang numerik, dan pola di tabel. Periksa filter, gate, dan mode sebelum mengandalkan keputusan otomatis. Kalimat bebas, filter khusus, jumlah target arbitrer, pelaporan terjadwal, dan perubahan policy lewat percakapan belum didukung penuh. Auto memprioritaskan kandidat dengan jumlah kompetitor diketahui dan kecil, kemudian reward lebih tinggi. Kandidat otomatis memerlukan konfirmasi gratis, open dan tanpa posting manual. Kelayakan akhir diperiksa Scout dan Research. Satu workspace memproses satu worker pada satu waktu.

`chat --enqueue 'Garap A sampai preview'` menyimpan pekerjaan. Jalankan `cycle` berulang untuk memproses satu transisi per panggilan. Tanpa enqueue, chat mencoba hingga 50 transisi untuk ID terkait. Jika menunggu retry, lanjutkan lewat cycle. Gunakan workspace chat tersendiri agar `discover` lama yang langsung mendaftarkan semua kandidat tidak mengambil daftar pilihan.

## Kontrol workspace dan keputusan

- `/pause` menahan kerja baru. `/pause submit` mengizinkan build dan review. Buka masing-masing dengan `/resume` atau `/resume submit`. Setelah `/stop`, buat ulang jadwal bila perlu. Pemeriksaan receipt lama tetap diizinkan.
- `/context A` menampilkan versi checkpoint, mandat, tujuan, tahap berikutnya dan approval jika ada. `/context scout-ID` membuka daftar lama. Untuk mengirim versi tertentu setelah preview gunakan `/submit A v2 ap-ID`. Ganti setiap ID contoh dengan nilai respons. Dalam simulasi ID approval opsional.
- `/workers` menunjukkan penugasan aktif. `/doctor` memeriksa SQLite, executable dan ruang kosong. `/diagnose A` merangkum status serta penugasan. `/logs 20` membaca maksimal 100 event kontrol setelah nomor 20.
- Untuk pengulangan pesan dari aplikasi, letakkan `--source-id cli --request-id pesan-123` sebelum `chat`. Pakai ID sama untuk isi dan opsi yang sama. Telegram meneruskan update_id secara otomatis. Akses direktori workspace berarti akses pemilik.

## Runtime, rekaman dan versi kandidat

Gunakan [profil lokal](adapters/README.md#profil-lokal-fase-2) untuk memilih worker, perekam dan kit. Dengan [konfigurasi model](adapters/README.md#model-per-peran), peran tanpa pilihan khusus mengikuti `active`. Opsi `--worker` hanya berlaku tanpa pemetaan model. Simulasi biasa tetap bisa berjalan tanpa konfigurasi. `/context A` menunjukkan runtime, session_id bila ada, paket dan preview yang terikat ke versi.

Untuk rekaman wajib, Core menyimpan sesi sebelum build. Bila bundling terhenti, periksa /diagnose A dan detail /history A. Setelah penyebab diperbaiki, /resume A memakai draft tersimpan. Pada RECONCILING, hanya periksa penerimaan dengan intent lama. Jangan membuat room baru untuk mengatasi hasil upload yang belum pasti.

### Kapan izin kirim berlaku

Gunakan perintah lengkap seperti `Garap A sampai submit`. Syarat tambahan yang tidak dikenali, misalnya “Garap A dan submit hanya setelah gue approve”, tidak memberi izin kirim otomatis. Periksa `waiting` dan `mandate.allow_submit` di /context. Untuk menyetujui kandidat yang sudah ditinjau, tulis `/submit A v2` dengan versi aktual dan sertakan ap-ID untuk live. Bounty bernama v2 tetap membutuhkan argumen versi tersendiri.

Lihat [audit fase 0–2](changes/2026-12-14-audit-0-2.md) untuk perubahan pada antrean lama, paket dan kuota harian.

## Kendali lintas kanal

Gunakan satu workspace, satu direktori policy dan satu akun Telegram privat. Pada [mode chat Telegram](adapters/README.md#antrean-chat), `/progress ID` menampilkan tindakan beserta ID persetujuan ketika keputusan diperlukan. Telegram mewajibkan `ap-ID` untuk `/approve`, `/submit` dan `/authorize` termasuk pada latihan. Pada CLI lokal, perilaku sebelumnya tetap tersedia. Periksa nomor versi dan tujuan sebelum menyetujui. Gunakan `--flush` pada adapter untuk mengulang pengiriman notifikasi tertunda. [Catatan fase 4](changes/2026-12-14-phase-4.md).

## Operasi berkala

Satu pemilik memakai satu workspace dan akun. Contoh simulasi dari root repo berikut membuat jadwal kerja. Pencarian pertama langsung berjalan. Jalankan `cycle` berulang lewat supervisor host untuk memproses antrean dan memeriksa waktu pencarian berikutnya.

```sh
python -m control.cli --workspace .runtime/ops chat '/mode auto'
python -m control.cli --workspace .runtime/ops chat --enqueue 'Setiap 2 jam selama 24 jam garap bounty gratis sampai submit, maksimal 3 submit per hari WIB, maksimal 4 submit selama periode, target 2 receipt'
python -m control.cli --workspace .runtime/ops cycle
python -m control.cli --workspace .runtime/ops chat '/policy'
python -m control.cli --workspace .runtime/ops chat '/report today'
```

- `cari` dan `scout` hanya memperbarui katalog. Gunakan `garap` disertai izin kirim yang jelas untuk alur otomatis. Filter otomatis mensyaratkan bukti gratis, pendaftaran terbuka, waktu cukup sebelum tenggat dan tidak perlu posting manual.
- `usage.daily_used` menghitung reservasi hari ini serta upload lama yang belum pasti. `period_used` menghitung kiriman dalam jadwal. `verified` menghitung receipt unik jadwal. Saat memilih kandidat, Core juga mempertimbangkan antrean yang sudah diberi izin. Periksa `schedule_active`, `schedule.next`, `usage.reset` dan `last_schedule`.
- `cycle` mengutamakan rekonsiliasi, menggabungkan pencarian terlewat menjadi satu, lalu memberi giliran pada pekerjaan dan pemantauan. `run` menjalankan transisi room sampai tidak ada pekerjaan siap. Hanya `cycle` memproses jadwal berkala dan pemantauan otomatis. Jangan menjalankan dua supervisor untuk workspace yang sama.
- Jadwal berakhir saat waktu habis, target tercapai atau batas periode habis. `/stop` menghapus jadwal. `/resume` global tidak menghidupkan kembali mandat lama. Pekerjaan terjadwal yang kehilangan izin tertahan sebelum pengiriman. Jangan mengubah hash atau intent agar pekerjaan dapat maju. Pencarian receipt yang sudah direservasi tetap berlangsung.
- Konfigurasi pemantauan dijelaskan di [policy](policies/README.md#pemantauan-hasil). Lihat [cara mencatat bukti](../docs/penggunaan.md#hasil) dan [catatan fase 5](changes/2026-12-14-phase-5.md).

## Pemeriksaan sebelum integrasi

Gunakan `Garap A sampai submit` untuk satu pilihan dan filter seperti `garap bounty gratis` pada jadwal. Jika ID tidak ditemukan, periksa katalog. Jangan menggantinya dengan bounty lain tanpa mandat baru. Saat batas lookup habis, periksa intent sebelum melanjutkan rekonsiliasi. [Audit fase 0–5 dan batas kesiapan](changes/2026-12-14-audit-0-5.md).
