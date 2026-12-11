# SQLite dan pemulihan

Database aktif berada di `WORKSPACE/control/database/control.sqlite`. [`store.py`](store.py) menyimpan status, payload, hasil per tahap, intent, dan receipt di tabel `rooms`. Riwayat perpindahan disimpan di `events` pada transaksi yang sama. Mode WAL dan synchronous FULL digunakan untuk checkpoint.

## Urutan cek ketika proses restart

1. Jalankan `status BOUNTY_ID` pada workspace dan policies yang sama.
2. Baca `status.json` dan `logs/events.jsonl` di room untuk melihat alasan terakhir. Jika salinan disk tertinggal, jalankan `repair-files BOUNTY_ID`.
3. Pastikan kandidat yang dirujuk masih ada di `deliverables/` dan `evidence/`. Database menyimpan hash serta kontrak. Simpan file aslinya dalam backup workspace.
4. Lanjutkan dengan `tick` atau handler operasional. Untuk state `RECONCILING` atau checkpoint yang kembali ke state itu, pencarian receipt memakai intent yang ada.

Gunakan satu workspace per instance operasi dan pencadangan SQLite yang konsisten. Cara paling sederhana adalah hentikan worker dan poller, lalu salin workspace secara utuh. Jika proses tetap berjalan, gunakan backup SQLite yang membaca snapshot konsisten dan tangani konsistensi file room secara terpisah. Data runtime, WAL, token, dan cursor Telegram dikecualikan dari commit.
