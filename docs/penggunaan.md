# Panduan penggunaan ABONT

Pilih seberapa banyak keputusan yang ingin kamu pegang saat ABONT mengerjakan satu tugas.

- **Manual.** Kamu menjalankan satu tahap setiap kali siap. Setelah melihat hasilnya, kamu menentukan kapan lanjut.
- **Semi-otomatis.** ABONT mengerjakan dan meninjau hasilnya. Kamu memeriksa kandidat yang lolos dan memberi persetujuan sebelum hasil dikirim.
- **Hands-off.** Kamu menetapkan batas dan izin di awal. ABONT menjalankan pekerjaan yang memenuhi aturan itu tanpa meminta persetujuan untuk setiap tugas. Kamu turun tangan jika ada bagian yang terhambat atau hasil pengiriman belum bisa dipastikan.

Untuk pekerjaan nyata pertama, semi-otomatis memberi kamu kesempatan memeriksa paket dan bukti penerimaan sebelum mempercayakan keputusan itu ke aturan otomatis.

## Latihan lokal dan pengiriman nyata

Ketiga cara pakai di atas bisa dipelajari lewat latihan lokal. Kalau baru ingin memahami alurnya, mulai dengan **latihan lokal**. ABONT memakai tugas contoh dan memperagakan setiap tahap sampai pengiriman. Untuk **pengiriman nyata**, ABONT perlu terhubung ke layanan yang menerima hasil pekerjaan. Panduan ini memakai MakeFun sebagai contoh tujuan pengiriman.

| Istilah di ABONT | Artinya |
| --- | --- |
| `simulation` | Mode yang memperagakan pengiriman. Pada latihan bawaan, data dan hasil contoh tersimpan di komputermu. |
| `receipt` | Bukti bahwa layanan tujuan menerima hasil. Dalam latihan, ABONT membuat bukti penerimaan contoh agar kamu bisa melihat bentuknya, misalnya file `receipt.json` dengan ID berawalan `sim-`. |
| `live` | Pengiriman sungguhan ke layanan yang dikonfigurasi. Untuk mengirim ke MakeFun, koneksi pengirimannya perlu dipasang dan diuji. |
| **Akun MakeFun** | Akun pada layanan tujuan yang akan tercatat sebagai pengirim hasil. Kamu tidak memerlukan akun itu untuk latihan lokal. |
| **Transport MakeFun** | Program penghubung yang dipanggil ABONT untuk mengirim paket ke MakeFun dan mencari bukti penerimaannya. Istilah ini muncul saat menyiapkan pengiriman nyata. |

Gunakan workspace yang berbeda untuk latihan dan pengiriman nyata. ABONT menyimpan mode saat tugas didaftarkan, supaya riwayat dan bukti latihan tetap terpisah dari pekerjaan yang sungguhan.

## Persiapan bersama

Jalankan dari akar checkout pada macOS atau Linux dengan Python 3.11 ke atas.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

Gunakan workspace yang sama untuk `discover` atau `add`, `tick`, dan `status` pada satu alur. SQLite, room, dan log disimpan di dalam workspace itu. Seluruh contoh dengan path `.runtime/` bersifat lokal.

## 1. Manual dengan satu tahap per langkah

1. Daftarkan bounty contoh. `discover` akan membuat satu peluang fixture tanpa jaringan.
2. Jalankan `tick example-bounty`. Baca status yang dikembalikan dan file tahap yang baru dibuat.
3. Ulangi `tick` setiap kali siap. Berhenti ketika status atau bukti membutuhkan keputusanmu.

```sh
python -m control.cli --workspace .runtime/manual discover
python -m control.cli --workspace .runtime/manual tick example-bounty
python -m control.cli --workspace .runtime/manual status example-bounty
```

Setelah `tick` pertama, room masuk `RESEARCHING` dan `scout.json` tersedia. `tick` berikutnya menyimpan `research.json` serta `brief.md` dan mengubah status menjadi `PLANNED`. Cek [struktur contoh room](../rooms/example-bounty/README.md) untuk tahu file yang dapat diperiksa pada tahap berikutnya.

Kalau kamu mau **mengerjakan tugas role sendiri**, gunakan [definisi agent](../control/agents/README.md), [skill per tahap](../control/skills/README.md), dan [kontrak kerja](../control/agents/worker-contract.md) sebagai checklist. Untuk membawa hasil manual ke alur ABONT, worker yang ditugaskan perlu mengembalikan payload melalui protokol runner. Mengedit `brief.md`, `execution.json`, atau file lain di room tidak memajukan checkpoint SQLite. [Protokol worker](../control/adapters/README.md#protokol-worker)

## 2. Semi-otomatis dengan approval per bounty

Mulai dengan latihan berikut. `add` memasukkan satu peluang yang kamu pilih. `run` lalu memproses semua pekerjaan siap di workspace tersebut.

```sh
python -m control.cli --workspace .runtime/semi add rooms/example-bounty/opportunity.json
python -m control.cli --workspace .runtime/semi run
python -m control.cli --workspace .runtime/semi status example-bounty
```

Latihan ini melewati dua percobaan dan mencapai `AWAITING_RESULT` dengan bukti penerimaan contoh. Saat terhubung ke layanan tujuan, kamu bisa meminta persetujuan per tugas sebelum pengiriman nyata.

### Saat sudah siap memakai transport live

1. Buat workspace live khusus dan salin ketiga file dalam [direktori policy](../control/policies/README.md) ke direktori konfigurasi runner. Atur `submission.json` menjadi `{"mode": "live", "live_approval": "per-room"}`. Pakai policy itu sejak mendaftarkan peluang pertama.
2. Siapkan [runner dan transport MakeFun](../control/adapters/README.md#transport-makefun) yang dapat melakukan preflight, mengirim paket, dan memverifikasi receipt. Tetapkan batas biaya, kualitas, dan tenggat sebelum `run`.
3. Masukkan peluang yang kamu pilih dengan `add PATH`. Saat `run` mencapai kandidat live yang lolos, room akan berhenti di `WAITING_HUMAN`. Periksa isi `deliverables/`, bukti, dan review terakhir. Ambil `execution_sha256` dari `status`.
4. Jalankan `authorize BOUNTY_ID SHA256` hanya untuk hash yang sudah kamu periksa. Itu mencatat persetujuan untuk kandidat tersebut. Jalankan kembali `run` untuk meneruskan submit dan pencarian receipt.

Berikut urutan CLI jika adapter yang dipilih adalah Hermes. Ganti path, ID, dan hash dengan nilai dari workspace-mu.

```sh
abont_live() {
    python -m control.cli --workspace /path/abont-live \
        --policies /path/policy-per-room \
        --worker "python -m control.adapters.hermes" "$@"
}

abont_live add /path/opportunity.json
abont_live run
abont_live status BOUNTY_ID

# Setelah memeriksa kandidat yang menunggu approval live.
abont_live authorize BOUNTY_ID EXECUTION_SHA256
abont_live run
abont_live status BOUNTY_ID
```

Jika respons pengiriman belum jelas, room masuk `RECONCILING`. Jadwalkan atau jalankan lagi setelah waktu pemeriksaan berikutnya. Orchestrator memakai intent yang sama untuk mencari receipt.

## 3. Hands-off dari discovery sampai receipt

**Hands-off adalah cara deployment.** `run` memproses antrean siap kemudian berhenti saat idle, mencapai batas langkah, atau semua pekerjaan sedang menunggu jadwal berikutnya. Untuk bekerja terus tanpa kamu mengetik perintah, panggil CLI dari scheduler di host yang menjalankan worker.

| Yang dipasang | Yang perlu disiapkan |
| --- | --- |
| Input peluang | Katalog yang boleh dibaca oleh Scout. Untuk Hermes, gunakan sumber yang dikonfigurasi sesuai [panduan adapter](../control/adapters/README.md#hermes). |
| Policy workspace | Batas biaya, deadline buffer, timeout, jumlah revisi, kualitas, dan percobaan rekonsiliasi. Gunakan `{"mode": "live", "live_approval": "policy"}` hanya untuk peluang dalam cakupan yang sudah kamu setujui. |
| Worker dan transport live | Runner yang bisa mengerjakan tiap role, serta transport MakeFun yang sudah diuji untuk `send` dan `reconcile`. Gunakan mode simulasi untuk latihan alur. |
| Scheduler | Jalankan `discover` berkala dan `run --max-steps 50` pada workspace yang sama. Urutkan atau pisahkan jadwal supaya dua proses tidak bertabrakan pada lock workspace. |
| Observasi dan pemulihan | Simpan log CLI dan cek `status`. Buka [panduan pemulihan SQLite](../control/database/README.md) saat perlu menyambung proses yang terhenti. |

Alur normal yang dapat didelegasikan adalah menemukan peluang → menyiapkan brief → membuat dan merevisi karya → memeriksa kualitas → mengirim → mencocokkan receipt. Dengan `live_approval: policy`, izin ditetapkan sekali di konfigurasi workspace. Syarat wajib, review, budget, dan pencocokan receipt tetap dijalankan untuk setiap kandidat.

Untuk hands-off secara lokal, jalankan `discover` dan `run` yang sama pada workspace baru dengan policy bawaan. Itu menguji perpindahan tahap hingga receipt fiktif. **Koneksi MakeFun live dan penjadwalan host memerlukan pemasangan dan verifikasi terpisah.** Pada implementasi saat ini, `AWAITING_RESULT` berarti receipt sudah ada dan operator masih perlu mencatat pengumuman akhir lewat `result BOUNTY_ID OUTCOME --source SOURCE`.

## Cara membaca status saat mengoperasikan

| Status yang terlihat | Cara menindaklanjuti |
| --- | --- |
| `IDLE` | Tidak ada tahap siap pada panggilan itu. Cek `status` dan `not_before` bila menunggu percobaan berikutnya. |
| `BLOCKED` | Baca alasan di `logs/events.jsonl`. Setelah kebutuhan tahap terpenuhi, gunakan `resume BOUNTY_ID` jika checkpoint dapat dibuka lagi. |
| `WAITING_HUMAN` | Baca alasan di log. Untuk approval live, pakai `authorize` dengan hash kandidat. Untuk pencarian receipt yang dapat dilanjutkan, pakai `resume`. |
| `RECONCILING` | Tunggu atau jadwalkan pemrosesan berikutnya agar sistem mencari receipt pada intent yang sama. |
| `AWAITING_RESULT` | Receipt sudah terverifikasi dalam mode room. Catat hasil akhir setelah pengumuman bounty tersedia. |
| `REJECTED`, `EXPIRED`, atau `FAILED` | Baca keputusan terakhir di log untuk mengetahui batas atau penyebab berhentinya room. |

Cara operasi ini memakai [tabel perintah CLI](../control/README.md#cara-operasi) dan [state machine yang sama](../control/orchestrator/README.md#finite-state-machine).
