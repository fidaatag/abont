# ABONT · MakeFun Control

ABONT mengatur pekerjaan bounty MakeFun dari penemuan peluang sampai hasil akhirnya tercatat. **Scout** menyaring peluang, **Research** menyusun strategi dan kriteria, **Executor** membuat karya, **Review** menguji kualitas, dan **Submitter** memastikan paket yang sudah disetujui mendapat receipt. Orchestrator menentukan kapan tiap peran bekerja dan menyimpan posisi terakhir di SQLite.

Versi ini bisa dijalankan lokal tanpa akun MakeFun. Simulasi membuat sebuah landing page, menjalankan feedback loop, dan mencatat receipt fiktif. Untuk penggunaan nyata, tersedia adapter Hermes dan Telegram serta kontrak untuk transport MakeFun. Transport MakeFun yang terhubung ke akun perlu dipasang terpisah.

## Cara membaca repo

| Kebutuhanmu | Buka |
| --- | --- |
| Mau melihat sistem bekerja | [Coba simulasi](#coba-simulasi) |
| Mau memahami alur dan status | [Orchestrator](control/orchestrator/README.md) dan [siklus kerja](control/README.md) |
| Mau menulis atau menjalankan satu peran | [Agent](control/agents/README.md) dan [skill](control/skills/README.md) |
| Mau cek handoff atau melacak keputusan | [Kontrak JSON](control/contracts/README.md) dan [isi room](rooms/README.md) |
| Mau memasang Hermes, Telegram, atau transport MakeFun | [Adapter operasional](control/adapters/README.md) |
| Mau melanjutkan setelah restart | [SQLite dan pemulihan](control/database/README.md) |

## Alur satu bounty

```mermaid
flowchart TD
    A["Scout · shortlist"] --> B["Research · strategi dan brief"]
    B --> C["Executor · karya dan bukti"]
    C --> D{"Review · syarat wajib dan skor"}
    D -->|REVISE dengan anggaran tersisa| C
    D -->|BLOCKED atau batas tercapai| H["Simpan alasan dan hentikan tahap"]
    D -->|PASS| E["Submitter · preflight dan intent"]
    E --> F{"Receipt cocok?"}
    F -->|Belum pasti| G["Rekonsiliasi · baca status provider"]
    G --> F
    F -->|Ya| I["Simpan receipt dan tunggu hasil"]
```

Kelima peran bertukar **file dan data terstruktur**. Research menggunakan sumber dan estimasi dari Scout. Executor menerima brief dengan kriteria yang dapat diuji. Reviewer memperoleh kandidat dan bukti untuk revisi yang persis sama. Setelah menyimpan hasil yang valid, worker selesai. Orchestrator yang membaca hasil, memilih transisi, dan menjadwalkan langkah berikutnya.

| Peran | Yang diperiksa atau dikerjakan | Handoff utama |
| --- | --- | --- |
| [Scout](control/agents/scout.md) | Sumber peluang, hadiah, tenggat, biaya, dan kelayakan | `scout.json` berisi shortlist |
| [Research](control/agents/research.md) | Persyaratan, kompetisi yang bisa diverifikasi, strategi, dan cara menguji hasil | `research.json` dan `brief.md` |
| [Executor](control/agents/executor.md) | Pembuatan atau revisi karya, pengujian, dan bukti | `deliverables/`, `evidence/`, dan `execution.json` |
| [Review](control/agents/reviewer.md) | Syarat wajib, mock judging, benchmark yang tersedia, dan rencana revisi | `reviews/review-NNN.json` |
| [Submitter](control/agents/submitter.md) | Preflight, pengemasan, pengiriman versi yang disetujui, dan pencocokan receipt | `submission.json` berisi intent, lalu `receipt.json` saat terverifikasi |

## Coba simulasi

Butuh Git, Python 3.11+, dan akses baca repo. Setelah checkout, jalankan perintah ini dari akar repo di macOS atau Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt

python -m control.cli --workspace .runtime/demo discover
python -m control.cli --workspace .runtime/demo run
python -m control.cli --workspace .runtime/demo status example-bounty
```

Perintah `discover` memuat peluang contoh melalui Scout lokal. Jika sudah punya salinan peluang sesuai kontrak, gunakan `add PATH` sebagai jalur masuk. `run` memproses tahap yang siap hingga antrean idle. `tick` maju satu tahap dan cocok untuk memeriksa hasil di sela-sela pekerjaan. Gunakan workspace demo yang sama untuk melanjutkan. Pilih direktori baru untuk mengulang dari awal.

Lihat `.runtime/demo/rooms/example-bounty/` untuk brief, landing page, dua laporan review, dan receipt. Percobaan pertama mendapat **81,5**. Percobaan kedua memperbaiki interaksi dan mendapat **91,75**. Room berhenti di `AWAITING_RESULT`. Untuk menjalankan penutupan contoh, catat hasil fiktif berikut.

```sh
python -m control.cli --workspace .runtime/demo result example-bounty LOST --source "Hasil fiktif latihan"
```

## Bagaimana kualitas dan pengiriman dikendalikan

- **Persyaratan wajib diperiksa sebelum skor.** Bounty yang mewajibkan transkrip perlu bukti transkrip. Bobot kualitas bisa diubah di [`quality.json`](control/policies/quality.json) dan totalnya harus 100%. Skor mock judging adalah perkiraan berdasarkan bukti yang tersedia.
- **Revisi memiliki batas.** Kebijakan awal memberi maksimal tiga revisi setelah pekerjaan pertama, dengan batas waktu 75 menit dan batas biaya tambahan US$0. Setelah batas habis, kandidat yang belum lolos berhenti sebelum pengiriman. [Kebijakan](control/policies/README.md)
- **Kandidat dikunci sebelum pengiriman.** Hash artefak dan bukti dicocokkan dengan review. Orchestrator menyimpan intent sebelum memberi Submitter satu kesempatan mengirim. Jika hasilnya tidak pasti, Orchestrator hanya menjalankan pencarian receipt untuk intent tersebut. [Rekonsiliasi](control/orchestrator/README.md#intent-dan-rekonsiliasi)
- **Satu worker berjalan per workspace.** Hermes dapat menjalankan peran yang berbeda secara bergantian. Checkpoint dan event tersimpan di SQLite. Saat proses baru dibuka pada workspace yang sama, Orchestrator membaca tahap serta jadwal yang masih berlaku.

## Peta folder

| Folder | Isi dan sumber yang perlu dibaca |
| --- | --- |
| [`control/`](control/README.md) | Entry point, aturan handoff, dan panduan operasi. |
| [`control/agents/`](control/agents/README.md) | Lima kontrak peran dengan masukan, batas tulis, dan kondisi selesai. |
| [`control/skills/`](control/skills/README.md) | Delapan kelompok prosedur reusable dalam format `SKILL.md`. |
| [`control/contracts/`](control/contracts/README.md) | Skema untuk peluang, output worker, intent, receipt, dan kebijakan. |
| [`control/orchestrator/`](control/orchestrator/README.md) | FSM, scheduler, dispatcher, retry, recovery, dan verifikasi berkas. |
| [`control/policies/`](control/policies/README.md) | Batas biaya dan waktu, rubrik kualitas, serta mode pengiriman. |
| [`control/database/`](control/database/README.md) | Penyimpanan SQLite dan event. |
| [`control/adapters/`](control/adapters/README.md) | Fixture offline, wrapper Hermes, interface Telegram, dan kontrak memasang transport. |
| [`control/tests/`](control/tests/README.md) | Skenario pemeriksaan loop, recovery, dan pengiriman. |
| [`rooms/`](rooms/README.md) | Workspace tiap bounty dan [contoh alur lengkap](rooms/example-bounty/README.md). |

## Pemeriksaan

Dari akar checkout jalankan `python -m unittest discover -s control/tests -v`. Untuk meninjau room, cocokkan `brief.md`, `execution.json`, review terakhir, dan intent berdasarkan hash. Saat perlu campur tangan, gunakan CLI atau perintah Telegram yang mengarah ke CLI yang sama. Petunjuk bagi AI ada di [`AGENTS.md`](AGENTS.md).
