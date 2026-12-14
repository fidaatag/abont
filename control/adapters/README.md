# Adapter operasional

Adapter menghubungkan state machine dengan proses yang mengerjakan role atau menerima tindakan manusia. [`fixture.py`](fixture.py) berjalan offline. [`hermes.py`](hermes.py) menjalankan role penalaran melalui Hermes. [`telegram.py`](telegram.py) meneruskan perintah yang tervalidasi ke CLI.

## Protokol worker

Control memanggil command sebagai daftar argumen dan menambahkan `ROLE ACTION`. Stdin memuat satu envelope JSON dengan `role`, `action`, `room_path`, `control_path`, `role_path`, dan `context`. Stdout berisi satu objek JSON dengan `payload` dan `cost_usd`. Profil model juga bisa menyertakan `inference` sesuai [kontrak fase 3](#model-per-peran). Non-zero exit, timeout, dan hasil invalid dianggap kegagalan worker. Gunakan worker command yang kamu kontrol.

Pada `scout discover`, `room_path` menunjuk workspace, `context` memuat batas dan mode, dan payload berupa katalog dari sumber yang dikonfigurasi. Tindakan ini harus bebas biaya tambahan. Pada tindakan lain, `context.room` berisi checkpoint. Executor adalah role yang menulis deliverable serta bukti. Log dan state ditulis Control.

## Hermes

Gunakan Hermes yang sudah terhubung dengan provider dan mendukung `chat --query-file - --oneshot`. Wrapper menjalankan satu invokasi per peran secara bergantian dan meminta output JSON pada path sementara. Cek akses folder dan konfigurasi tools Hermes sebelum mencoba suatu role.

```sh
python -m control.cli --workspace /path/abont-work \
  --worker "python -m control.adapters.hermes" tick
```

`ABONT_HERMES_BIN` bersifat opsional. Untuk `discover` melalui Hermes, isi `ABONT_CATALOG_URL` dengan sumber yang diizinkan dan dapat diakses agen. Gunakan `add PATH` jika sudah mempunyai snapshot. Untuk mengaktifkan pengiriman nyata, atur direktori policy dan command provider sesuai bagian transport. [Referensi CLI Hermes](https://hermesagent.com/docs/reference/cli-commands)

## Profil lokal fase 2

Tanpa runtime.json, CLI memakai fixture offline. Untuk memilih adapter, simpan contoh berikut sebagai runtime.json di direktori yang sama dengan budget.json. Ganti nama executable dengan command tepercaya di host. Contoh ini mendefinisikan antarmuka ABONT. Executable perekam dan kit harus disediakan di host dan disesuaikan dengan provider.

```json
{
  "active": "local",
  "profiles": {
    "local": {
      "worker": ["python", "-m", "control.adapters.hermes"],
      "recorder": ["/opt/abont/bin/recorder"],
      "kit": ["/opt/abont/bin/makefun-bridge"]
    }
  }
}
```

Semua command memakai array argv tanpa shell. Jangan taruh rahasia di argv. `--worker` memilih satu worker lepas tanpa recorder atau kit, cocok untuk simulasi biasa. Untuk pekerjaan dengan rekaman atau live gunakan profil lengkap yang sama saat restart. Hash profil mencakup nama dan argv. Perubahan isi executable pada path yang sama perlu dicek terpisah.

## Model per peran

Simpan `runtime.json` di salinan lokal direktori policy. Gunakan `--policies PATH` sebelum perintah CLI. Berikut contoh offline untuk mode `simulation`. Semua profil memakai fixture yang sama supaya contoh bisa dijalankan tanpa akun. Fixture mengabaikan pilihan model dan identitasnya akan terlihat sebagai `unverified`.

```json
{
  "active": "umum",
  "profiles": {
    "umum": {"worker": ["python", "-m", "control.adapters.fixture"], "provider": "offline", "model": "demo-small"},
    "builder": {"worker": ["python", "-m", "control.adapters.fixture"], "provider": "offline", "model": "demo-build", "allowed_roles": ["executor"]}
  },
  "roles": {"executor": "builder"}
}
```

Untuk satu profil, hapus `roles` dan entri `builder`. Untuk empat profil, daftarkan setiap profil dan petakan `scout`, `research`, `executor`, `reviewer` ke nama yang sesuai. Peran yang tidak disebut memakai `active`. Setiap profil model memerlukan `worker`, `provider` dan `model`. `allowed_roles` opsional dan secara default mengizinkan keempat peran. Nama profil, provider dan model memakai ID publik 1–128 karakter, dimulai huruf atau angka ASCII dan dapat memuat `._:/@+-`. Jangan gunakan token, URL berkredensial atau nama akun privat.

- `scout discover` dan `scout run` memakai pilihan Scout. `executor probe` dan `executor run` memakai pilihan Executor. Untuk rekaman wajib, `session start`, `resume` dan `execute` selalu memakai `recorder` dari profil Executor.
- `kit` dan transport live memakai `kit` dari profil aktif. Kirim simulasi memakai fixture. Keduanya tidak menerima pilihan model. Jangan menambahkan `submitter` ke `roles`.
- Dispatcher menyertakan `selection` berisi `profile`, `provider` dan `model` di luar `context` serta mengatur `ABONT_PROFILE`, `ABONT_PROVIDER`, `ABONT_MODEL` untuk proses terpilih. Adapter tepercaya bertanggung jawab menerapkan pilihan tersebut pada CLI atau SDK. Wrapper Hermes bawaan belum mengikat pilihan ini ke parameter model. Gunakan bridge yang mendukung kontrak tersebut untuk pemilihan aktual.
- Bila tersedia dari provider, adapter menambahkan misalnya `"inference":{"provider":"local","model":"model-v1"}` di tingkat atas respons. Gunakan ID yang sama di konfigurasi. Jangan menyalin permintaan sebagai bukti. Tanpa laporan, hasil yang lolos validasi lain tetap boleh maju dengan status `unverified`. Laporan yang cocok diberi status `reported`. Laporan berbeda atau cacat menahan hasil. Biaya valid tetap dihitung dan pelampauan anggaran dapat menggagalkan pekerjaan. Jika biaya belum diketahui, hentikan panggilan dan laporkan kegagalan melalui exit nonzero.
- `/doctor` mengecek executable worker per peran. `/context A` menampilkan panggilan terakhir yang selesai per peran, termasuk tindakan dan identitas. `/diagnose A` menampilkan 20 assignment terakhir. `/logs` memuat pilihan awal, termasuk pencarian sebelum room dibuat. Cek status assignment bersama status room karena penerimaan envelope masih diikuti validasi payload.
- Pemetaan efektif terkunci sejak room baru dibuat. Pulihkan konfigurasi asal bila berubah. Untuk eksperimen terpisah gunakan workspace baru. Opsi `--worker` tidak bisa menimpa konfigurasi model. Perubahan binary di path yang sama, izin akun dan model yang benar-benar dipakai tetap perlu diverifikasi pada host.

## Kontrak proses

Setiap command menerima dua argumen tambahan ROLE ACTION dan envelope dari stdin. Gunakan `context.room` sebagai sumber identitas. Respons stdout selalu memuat payload dan cost_usd. Tiap tindakan eksternal memakai satu slot dan satu tick. Proses yang gagal tidak boleh membuat receipt sendiri.

| Command | ROLE ACTION | Syarat payload |
| --- | --- | --- |
| worker | executor probe | bounty_id, available true, tool_version dan capabilities yang mencakup kebutuhan Scout. Hermes memakai pemeriksaan executable, ABONT_HERMES_CAPABILITIES dipisah spasi dan ABONT_HERMES_VERSION. Kemampuan ini deklaratif sampai pengujian host. |
| kit | kit inspect | Sebelum setiap build dengan rekaman atau live, laporkan bounty_id, kit_version, compatible dan eligible true, requires_recording, human_required false, scope execution, channel dan account_id efektif untuk live. Hanya baca. |
| recorder | session start atau session resume | Kembalikan bounty_id, session_key, session_id, parent_id, tool_version dan recording true. Start harus idempoten berdasarkan session_key. Resume harus menemukan sesi asli. |
| recorder | session execute | Buka ID tersimpan, kerjakan dan uji di room_path. Balas dengan session_id, attempt, recording true dan execution sesuai skema. Retry memakai sesi dan attempt yang sama. |
| kit | kit bundle | Kerjakan pada salinan draft di room_path. Tambahkan ekspor transcript di evidence dan tulis paket di package.bin. Laporan harus lulus pemeriksaan di bawah. |
| kit | kit preflight | Baca ulang bukti, akun dan aturan tanpa upload. Wajib eligible, compatible, rules_valid dan account_verified true, kit_version, bounty_id, intent_id dan semua identitas paket. Bila ada post manual, cocokkan post_url dan post_verified true. |
| kit | submitter send | Hanya setelah reservasi. Cocokkan akun aktif, tujuan dan hash berkas tepat sebelum upload. Gunakan package.bin di room_path/room.package.directory dan intent_id sebagai kunci idempotensi bila didukung. |
| kit | submitter reconcile | Cari receipt pada akun dan intent tersimpan. Dilarang upload. Balas PENDING jika bukti belum pasti. |

**Laporan bundle.** Kirim valid dan compatible true, bounty_id, attempt, kit_version, session_id dan parent_id sesuai checkpoint, execution_sha256 dari draft, evidence tambahan berupa daftar entri transcript, manifest_sha256 dan package_sha256. Untuk rekaman wajib kirim complete true dan scope berurutan execute, test, revise. Sertakan hanya cakupan yang benar-benar didukung. Bila aturan membutuhkan riwayat sebelum eksekusi atau aksi manusia, hentikan alur otomatis. Nilai hash manifest adalah canonical_sha daftar objek path, size dan sha256 yang diurutkan menurut path. Hash paket memakai byte asli. Lihat [validasi](../orchestrator/evidence.py) dan [contoh sintetis](../tests/phase2_worker.py).

**Pengiriman.** Identitas paket mencakup account_id, submission_channel, attempt, manifest_sha256 dan package_sha256. Salin identitas ini serta bounty_id, intent_id, mode dan execution_sha256 ke payload dan receipt VERIFIED. Lihat [kontrak](../contracts/README.md). Adapter memeriksa kebenaran bukti provider, Core mencocokkan identitas dan byte lokal. Pada simulasi, submitter selalu memakai fixture. Contoh sintetis tidak boleh digunakan sebagai bukti nyata.

Versi lama wrapper Hermes mempunyai jalur internal ABONT_SESSION_RUNNER dan ABONT_MAKEFUN_SUBMITTER. Dispatcher fase 2 memakai recorder dan kit dari profil secara langsung. Variabel lama saja tidak cukup. Worker tepercaya berjalan sebagai pengguna host. Direktori kerja sementara mengisolasi hasil tugas secara logis dan tidak membatasi seluruh akses OS.

## Telegram

Siapkan token bot di `ABONT_TELEGRAM_TOKEN` dan ID pemilik chat privat di `ABONT_TELEGRAM_CHAT_ID`. Simpan keduanya sebagai variabel lingkungan pada host. ID pengirim dan chat privat harus sama dengan ID pemilik. Pesan bot, terusan, grup dan pesan melalui bot lain diabaikan. Gunakan satu bot per workspace.

```sh
python -m control.adapters.telegram --workspace /path/abont-work
```

Perintah tersebut long-poll satu batch. Supervisor dapat memanggilnya kembali. Jangan jalankan lebih dari satu poller untuk bot yang sama. Cursor persisten disimpan bersama database. Jadwalkan `tick` jika kamu ingin lock dilepas di antara tahap untuk menerima perintah operator. Jika engine sedang memegang lock, pesan yang belum diproses dibiarkan untuk poll berikutnya.

| Perintah | Tindakan |
| --- | --- |
| `/status [BOUNTY_ID]` | Tampilkan status workspace atau satu room. |
| `/resume BOUNTY_ID` | Buka checkpoint yang dapat dilanjutkan. |
| `/authorize BOUNTY_ID SHA256 ap-ID` | Setujui kandidat yang sedang menunggu persetujuan live. |

Interface Telegram memakai command CLI yang sama dengan operator lokal. Orchestrator menjalankan review, transport, dan jadwal. [Telegram Bot API](https://core.telegram.org/bots/api)

## Antrean chat

Setelah mengatur token dan ID pemilik, jalankan dua perintah ini berulang lewat supervisor host. Gunakan workspace dan opsi worker yang sama. Poller menerima pesan pribadi pemilik. Cycle memajukan satu tahap dan mengirim pembaruan ketika perlu tindakan, terhambat, atau bukti sudah diterima.

```sh
python -m control.adapters.telegram --workspace .runtime/chat --chat
python -m control.adapters.telegram --workspace .runtime/chat --cycle
```

Tanpa worker khusus, contoh memakai fixture lokal. Untuk Hermes tambahkan `--worker "python -m control.adapters.hermes"` pada kedua proses. Cek sumber katalog dan transport live lebih dulu. Balasan menggunakan ringkasan hingga 3500 karakter. `/status` menampilkan kontrol dan worker. `/progress ID` memuat judul, versi, review bila tersedia dan tindakan pada checkpoint. Lokasi preview menunjuk berkas di host. Lampiran dan tombol belum tersedia. Gunakan CLI lokal untuk log lengkap. Selama proses worker berjalan, kunci kontrol dilepas agar polling status dan jeda tetap dapat masuk. Pencarian yang dijalankan langsung oleh poller dapat menunda batch berikutnya.

### Keputusan dan notifikasi

1. Lakukan `/scout` lalu `Garap A sampai preview`. Alias merujuk daftar bersama. Gunakan ID penuh bila daftar berubah. Pesan Telegram masuk melalui `chat --enqueue`. Cycle terpisah memajukan pekerjaan.
2. Baca `/progress ID` dari kanal mana pun. Pada Telegram gunakan `/approve ID ap-ID` untuk pilihan atau rencana. Untuk mengizinkan pengiriman kandidat, periksa paket dan gunakan `/submit ID v2 ap-ID` dengan nomor dan ID aktual. Jika live meminta izin per room berikutnya, gunakan `/authorize ID SHA256 ap-ID` dengan hash eksekusi dan ID baru dari checkpoint itu. Pada mode terbatas tanpa `--chat`, gunakan `/status ID` untuk melihat rincian.
3. Jika CLI meminta revisi, approval lama ditutup. Cek lagi status sebelum bertindak. `/pause ID` menahan room dan membuat hasil worker sebelumnya kedaluwarsa. `/pause` global menahan dispatch baru. Keduanya tidak menjamin proses eksternal langsung berhenti.
4. Poller menyimpan balasan sebelum memajukan cursor. Cycle mencatat notifikasi checkpoint dalam transaksi SQLite yang sama dengan perubahan room. Pengiriman dilakukan setelah transaksi. Poll dan cycle memeriksa antrean. Untuk mengirim ulang saja, jalankan perintah berikut dengan workspace dan policy yang sama.

```sh
python -m control.adapters.telegram --workspace .runtime/chat --flush
```

Setiap putaran mengirim maksimal 20 notifikasi pemilik. Bila respons pengiriman hilang setelah Telegram menerima pesan, notifikasi bisa muncul dua kali. `--flush` tidak memanggil worker atau transport MakeFun. Bila proses berhenti di tengah permintaan, lihat `/status` dan log lokal sebelum memberi instruksi baru. Simpan token di environment host, jauh dari Git dan pesan.

## Audit lokal sebelum integrasi

`package.bin` adalah ZIP internal ABONT. Adapter kit harus menyertakan tepat satu file per path dari manifest lengkap, tanpa direktori tambahan, symlink atau file ekstra. Metode kompresi yang diterima adalah stored dan deflate. Core membuka ZIP tanpa ekstraksi, membandingkan ukuran serta SHA-256 masing-masing file, lalu memeriksa ulang versi beku. ZIP ini tidak boleh diteruskan sebagai bundle transcript MakeFun.

Untuk bounty kode yang memetakan seluruh isi deliverables ke akar repo Git, [pemeriksa lokal](audit_makefun.py) membandingkan commit dengan execution.json. Gunakan direktori tepercaya dan SHA commit lengkap.

```sh
python -m control.adapters.audit_makefun --kit "$KIT" --repo "$BOT" --commit "$COMMIT_SHA" --execution "$ROOM/execution.json"
```

Pemeriksaan mandiri ini tidak menjalankan CLI kit. Ia mengecek slug, ukuran dan hash RULES.txt serta cli/makefun.mjs terhadap kit.json, lalu membaca tree dan blob Git pada commit tersebut. File tambahan, file hilang, byte berbeda, symlink dan submodule ditolak. Gunakan hanya pada pemetaan langsung yang disebut di atas. Hasil ini tidak membuktikan keaslian kit.json, kelengkapan rekaman, kompatibilitas provider atau izin kirim.

Pada [panduan resmi](https://make.fun/skill.md) dan [kit sampel](https://make.fun/c/u-hamsyh-one-line-tech-roast-9db19b54/kit) yang ditinjau 14 Desember 2026, `check` menerima arsip rekaman lewat `--transcripts`. Untuk `submit` pada jalur kode, sumber mengacu pada repo dan commit, sedangkan arsip rekaman memakai `--bundle` bila diwajibkan. Jalur act memiliki kontrak lain. Konfirmasikan opsi pada kit bounty terpilih. Adapter host masih perlu memastikan sumber dan rekaman aktual yang diserahkan sama dengan yang diperiksa.

## Hasil kompetisi

Saat pemantauan diaktifkan, live memakai command `kit` profil aktif dengan argumen `results lookup`. Adapter hanya membaca status dari sumber tepercaya dan mengembalikan envelope `payload` serta `cost_usd` bernilai 0. [Skema hasil](../contracts/outcome.schema.json) mengikat bounty, akun, mode, receipt dan intent. Gunakan PENDING selama belum ada pengumuman. Untuk WON, LOST atau CANCELLED sertakan sumber. Nominal opsional khusus WON memerlukan string desimal positif serta kode mata uang kapital. Jangan menggunakan reward dari katalog sebagai penghasilan.

Pada simulation, fixture mengembalikan PENDING. Atur `ABONT_FIXTURE_OUTCOME=WON` hanya untuk simulasi pengumuman. Adapter Telegram merangkum hasil, rekap dan jadwal. Penutupan periode dari cycle Telegram masuk antrean bersama pembaruan jadwal. Kegagalan pengiriman pesan ditangani dengan `--flush` seperti fase 4. Tidak ada operasi wallet, persetujuan perjanjian atau pemindahan aset.
