# Adapter operasional

Adapter menghubungkan state machine dengan proses yang mengerjakan role atau menerima tindakan manusia. [`fixture.py`](fixture.py) berjalan offline. [`hermes.py`](hermes.py) menjalankan role penalaran melalui Hermes. [`telegram.py`](telegram.py) meneruskan perintah yang tervalidasi ke CLI.

## Protokol worker

Control memanggil command sebagai daftar argumen dan menambahkan `ROLE ACTION`. Stdin memuat satu envelope JSON dengan `role`, `action`, `room_path`, `control_path`, `role_path`, dan `context`. Stdout hanya berisi `{"payload": ..., "cost_usd": 0}`. Non-zero exit, timeout, dan hasil invalid dianggap kegagalan worker. Gunakan worker command yang kamu kontrol.

Pada `scout discover`, `room_path` menunjuk workspace, `context` memuat batas dan mode, dan payload berupa katalog dari sumber yang dikonfigurasi. Tindakan ini harus bebas biaya tambahan. Pada tindakan lain, `context.room` berisi checkpoint. Executor adalah role yang menulis deliverable serta bukti. Log dan state ditulis Control.

## Hermes

Gunakan Hermes yang sudah terhubung dengan provider dan mendukung `chat --query-file - --oneshot`. Wrapper menjalankan satu invokasi per peran secara bergantian dan meminta output JSON pada path sementara. Cek akses folder dan konfigurasi tools Hermes sebelum mencoba suatu role.

```sh
python -m control.cli --workspace /path/abont-work \
  --worker "python -m control.adapters.hermes" tick
```

`ABONT_HERMES_BIN` bersifat opsional. Untuk `discover` melalui Hermes, isi `ABONT_CATALOG_URL` dengan sumber yang diizinkan dan dapat diakses agen. Gunakan `add PATH` jika sudah mempunyai snapshot. Untuk mengaktifkan pengiriman nyata, atur direktori policy dan command provider sesuai bagian transport. [Referensi CLI Hermes](https://hermesagent.com/docs/reference/cli-commands)

## Transport MakeFun

Pada mode simulasi, Submitter mengembalikan receipt fixture yang memiliki `mode: simulation`. Pada mode live, wrapper Hermes menjalankan command yang ditetapkan di `ABONT_MAKEFUN_SUBMITTER`. Pasang wrapper yang sesuai dengan client MakeFun dan aturan bounty yang berlaku pada akunmu. Uji akses katalog, pembuatan paket, preflight, dan receipt pada lingkungan yang disetujui.

- `submitter send` memeriksa intent, akun, syarat terbaru, dan paket. Berikan idempotency key saat provider mendukungnya. Lakukan satu pengiriman.
- `submitter reconcile` memakai operasi baca saja. Cari receipt pada akun yang benar dan pastikan kandidat sesuai dengan intent. Hasil ambigu memakai `PENDING`.
- Kembalikan payload [kontrak submission](../contracts/submission.schema.json). Orchestrator memeriksa binding JSON; adapter yang mengonfirmasi bahwa bukti benar-benar berasal dari provider. File receipt di mode simulasi memakai domain contoh.

Uji instalasi transport dengan mode simulasi terlebih dahulu. Untuk live, perubahan policy dan command harus diterapkan pada workspace yang sama dengan database dan akun operator.

## Telegram

Siapkan token bot di `ABONT_TELEGRAM_TOKEN` dan ID pemilik chat privat di `ABONT_TELEGRAM_CHAT_ID`. Simpan keduanya sebagai variabel lingkungan pada host. Interface menerima pesan dari ID dan chat privat yang sama.

```sh
python -m control.adapters.telegram --workspace /path/abont-work
```

Perintah tersebut long-poll satu batch. Supervisor dapat memanggilnya kembali. Jangan jalankan lebih dari satu poller untuk bot yang sama. Cursor persisten disimpan bersama database. Jadwalkan `tick` jika kamu ingin lock dilepas di antara tahap untuk menerima perintah operator. Jika engine sedang memegang lock, pesan yang belum diproses dibiarkan untuk poll berikutnya.

| Perintah | Tindakan |
| --- | --- |
| `/status [BOUNTY_ID]` | Tampilkan status workspace atau satu room. |
| `/resume BOUNTY_ID` | Buka checkpoint yang dapat dilanjutkan. |
| `/authorize BOUNTY_ID SHA256` | Setujui kandidat yang sedang menunggu persetujuan live. |

Interface Telegram memakai command CLI yang sama dengan operator lokal. Orchestrator menjalankan review, transport, dan jadwal. [Telegram Bot API](https://core.telegram.org/bots/api)

## Antrean chat

Setelah mengatur token dan ID pemilik, jalankan dua perintah ini berulang lewat supervisor host. Gunakan workspace dan opsi worker yang sama. Poller menerima pesan pribadi pemilik. Cycle memajukan satu tahap dan mengirim pembaruan ketika perlu tindakan, terhambat, atau bukti sudah diterima.

```sh
python -m control.adapters.telegram --workspace .runtime/chat --chat
python -m control.adapters.telegram --workspace .runtime/chat --cycle
```

Tanpa worker khusus, contoh memakai fixture lokal. Untuk Hermes tambahkan `--worker "python -m control.adapters.hermes"` pada kedua proses. Cek sumber katalog dan transport live lebih dulu. Respons Telegram berupa JSON terbatas 3500 karakter. Pakai /progress dengan ID lengkap untuk detail satu pekerjaan. Saat worker memegang lock, poller mencoba kembali pada putaran berikutnya.

### Runner sesi wajib

Untuk kriteria transcript, Hermes membutuhkan program eksternal tepercaya melalui `ABONT_SESSION_RUNNER`. Program menerima satu argumen aksi, membaca envelope JSON dari stdin, dan menulis JSON ke stdout. Jalankan di room yang sama. Semua biaya eksekusi termasuk biaya bukti harus tercakup dalam laporan worker.

1. `start` memakai session_key per bounty. Kembalikan session_id dan recording bernilai true setelah perekaman aktif. Gunakan sesi yang sama bila dipanggil ulang setelah crash.
2. `execute` menerima session_id dan attempt. Jalankan instruksi agent sesuai brief, simpan karya dan bukti tes di room, lalu kembalikan payload execution dan cost_usd. Gunakan pasangan session_id dan attempt untuk mengenali retry.
3. `bundle` menerima session_id dan execution. Validasi bukti asli sesuai aturan bounty. Kembalikan valid, session_id, attempt dan evidence berisi entri transcript dengan path dan sha256. Orchestrator mencocokkan manifest dengan berkas aktual.

Integrasi CLI perekam dan transport MakeFun perlu disediakan di host. Tes lokal memakai pengganti keduanya. Untuk pekerjaan yang memerlukan posting manual, transport wajib memverifikasi room.controls.post_url untuk post_attempt yang sesuai sebelum mengirim.
