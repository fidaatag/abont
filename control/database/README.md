# SQLite dan pemulihan

Database aktif berada di `WORKSPACE/control/database/control.sqlite`. [`store.py`](store.py) menyimpan status, payload, hasil per tahap, intent, dan receipt di tabel `rooms`. Riwayat perpindahan disimpan di `events` pada transaksi yang sama. Mode WAL dan synchronous FULL digunakan untuk checkpoint.

## Urutan cek ketika proses restart

1. Jalankan `status BOUNTY_ID` pada workspace dan policies yang sama.
2. Baca `status.json` dan `logs/events.jsonl` di room untuk melihat alasan terakhir. Jika salinan disk tertinggal, jalankan `repair-files BOUNTY_ID`.
3. Pastikan kandidat yang dirujuk masih ada di `deliverables/` dan `evidence/`. Database menyimpan hash serta kontrak. Simpan file aslinya dalam backup workspace.
4. Lanjutkan dengan `tick` atau handler operasional. Untuk state `RECONCILING` atau checkpoint yang kembali ke state itu, pencarian receipt memakai intent yang ada.

Gunakan satu workspace per instance operasi dan pencadangan SQLite yang konsisten. Cara paling sederhana adalah hentikan worker dan poller, lalu salin workspace secara utuh. Jika proses tetap berjalan, gunakan backup SQLite yang membaca snapshot konsisten dan tangani konsistensi file room secara terpisah. Data runtime, WAL, token, dan cursor Telegram dikecualikan dari commit.

## Skema 1

Saat workspace lama dibuka, [migrasi](migrate.py) membuat salinan SQLite konsisten di `control.pre-v1.sqlite` di sebelah database dan menjalankan quick_check. Hentikan seluruh proses versi lama sebelumnya. Jika berkas cadangan sudah ada pada skema 0, periksa riwayat percobaan sebelumnya dan simpan cadangan terpisah sebelum mencoba lagi.

Versi checkpoint melindungi perubahan room dan event disimpan bersama. Tabel requests menyimpan identitas, hash dan respons. Tabel catalog_snapshots, mandates dan approvals menghubungkan daftar, tugas dan keputusan. Tabel assignments menyimpan penugasan dan tanda hidup. Settings memuat kendali global dan control_events mencatat aktivitas. Perlakukan seluruh database serta cadangannya sebagai data privat.

Baca [dampak migrasi dan prosedur pemulihan](../changes/2026-12-14-phase-1.md#pemulihan) sebelum memperbarui workspace operasional.

## Data versi fase 2

Skema SQLite tetap versi 1. Payload room menyimpan request_id, profil, session_key, sesi, draft, daftar packages dan preflight_at. File session.json serta package.json adalah proyeksi. Salin seluruh room saat mencadangkan, termasuk drafts dan versions. Karya dan bukti lama tidak bisa direkonstruksi hanya dari hash SQLite.

Checkpoint lama yang sedang build tanpa identitas runtime atau kandidat tanpa paket beku dapat menjadi BLOCKED. Periksa sumber asli dan pekerjaan eksternal sebelum pemulihan. Jangan mengarang sesi, mengisi hash tebakan atau mengulang upload untuk melengkapi metadata.

## Antrean notifikasi fase 4

Store menambahkan tabel `notifications` secara idempoten pada skema 1. Kunci gabungan penerima dan ID notifikasi membedakan balasan per update serta perubahan per room dan checkpoint. Cycle Telegram menyimpan referensi room bersama event dan status. Balasan poll disimpan sebelum cursor beralih. Selama pengiriman jaringan, kunci workspace dan transaksi sudah dilepas. Baris dihapus setelah berhasil atau ketika versi room telah berganti. Kegagalan pengiriman mempertahankan baris untuk putaran berikut. Backup menyertakan antrean dan cursor. Jangan memindahkan antrean privat ke pemilik lain.

## Operasi fase 5

SQLite tetap memakai skema 1. `chat` menyimpan satu jadwal dan ringkasan periode terakhir yang ditutup lewat cycle. Room menyimpan ID jadwal dalam controls, waktu reservasi send, waktu konfirmasi receipt, waktu cek berikut dan hitungan kesalahan. Tabel notifikasi juga menerima ringkasan penutupan periode dari cycle Telegram. SQLite menjadi acuan untuk membuat ulang `result.json`, `claim.json` dan `payment.json`. Mandat jadwal lama tanpa ID terverifikasi perlu diperiksa kembali sebelum memulai pekerjaan baru.
