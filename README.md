# ABONT

**Pindah ke Mac untuk Phase 6** · Buka [handover Codex PC](docs/phase-6-handover.md) untuk prompt awal, pemeriksaan lokal, urutan integrasi dan kriteria lulus.

ABONT mengatur lima agent untuk mencari bounty, mempelajari syaratnya, membuat dan menguji karya, lalu memeriksa apakah platform menerima hasilnya. Kamu menentukan bounty yang boleh dikerjakan, kapan perlu persetujuan, dan sejauh mana agent boleh bertindak.

[Blueprint hybrid](docs/blueprint.md) · [Status per fase](docs/blueprint.md#matriks) · [Riwayat perubahan](control/changes/README.md) · [Panduan teknis pengguna](docs/penggunaan.md) · [Cara pakai](#cara-pakai-abont) · [Coba lokal](#coba-simulasi-lokal) · [Arsitektur](#arsitektur-abont) · [Agent dan skill](#lima-agent-dan-skill-masing-masing) · [Handoff](#handoff-antar-agent) · [Pemulihan](#status-bounty-dan-pemulihan)

Rilis pertama ditujukan untuk satu pemilik di Mac dengan satu worker aktif. Targetnya adalah menyelesaikan bounty MakeFun yang memenuhi policy tanpa intervensi sampai receipt dan laporan. Contoh lokal memakai simulasi. [Integrasi eksternal](control/tests/README.md#integrasi) dijadwalkan setelah implementasi fase 0–5.

Fase 2 menyimpan versi kandidat dan memeriksa identitas paket hingga receipt. [Konfigurasi runtime dan kit](control/adapters/README.md#profil-lokal-fase-2) menjelaskan kebutuhan host untuk perekaman dan transport. [Hasil pengujian fase 2](control/changes/2026-12-14-phase-2.md) menggunakan data sintetis.

Fase 3 mendukung [satu profil atau model berbeda per peran](control/adapters/README.md#model-per-peran). Gunakan `/doctor` untuk melihat konfigurasi dan `/context A` untuk membandingkan permintaan dengan laporan adapter. [Uji lokal fase 3](control/changes/2026-12-14-phase-3.md) memakai profil sintetis.

Fase 4 menyatukan kontrol CLI dan [Telegram privat](control/adapters/README.md#antrean-chat). Pemilik bisa memeriksa progres, menjeda pekerjaan dan memutuskan versi yang akan dikirim. [Bukti lokal](control/changes/2026-12-14-phase-4.md) memakai API Telegram tiruan.

Fase 5 mengatur [operasi berkala](control/README.md#operasi-berkala), kuota WIB, pemantauan hasil dan laporan. [Bukti fase 5](control/changes/2026-12-14-phase-5.md) berasal dari simulasi lokal. Untuk operasi terus-menerus, host perlu menjalankan `cycle` berkala. Belum ada layanan live yang diaktifkan.

## Cara pakai ABONT

Coba alur manual berikut dari root repo setelah [memasang dependensi](#coba-simulasi-lokal). Gunakan workspace baru untuk setiap latihan. Contoh lokal menyediakan satu landing page sintetis seharga $2. Perintah kedua menjalankan build, review, revisi, dan pengiriman simulasi.

```sh
python -m control.cli --workspace .runtime/chat chat 'Carikan bounty gratis yang masih open, reward $1–2.'
python -m control.cli --workspace .runtime/chat chat 'Garap A sampai submit'
```

Cek `status` bernilai `AWAITING_RESULT`, `attempt` bernilai 2 dan `receipt.mode` bernilai `simulation`. Chat menghasilkan JSON. Percakapan berikut menggambarkan katalog yang lebih luas. [Perintah dan batas dukungan](control/README.md#chat-abont) · [Telegram dan sesi CLI](control/adapters/README.md#antrean-chat)

> **Kamu** · Carikan bounty gratis yang masih open, reward $1–2.
>
> **ABONT** · A, landing page $2, perlu bundle sesi. B, video $1, perlu kamu posting ke X. C, poster $2, bisa dikerjakan di server. Mau pilih yang mana?
>
> **Kamu** · Garap A sampai submit.
>
> **ABONT** · Aku cek syarat rekaman sebelum mulai. Setelah build, aku uji hasilnya dan revisi kalau perlu. Kamu bisa tinggal dulu.

**“Cari” berhenti di daftar. “Garap A sampai submit” mencakup seluruh pekerjaan untuk A.** Kalau ingin memeriksa hasilnya dulu, cukup bilang “garap A sampai preview”.

### Pilih siapa yang mengambil keputusan

| Mode | Contoh pesan | Kapan kamu perlu membalas |
| --- | --- | --- |
| [Manual](docs/penggunaan.md#manual) | “Analisis A dulu.” | Setelah membaca rekomendasi, pilih apakah mau minta plan, preview, atau langsung sampai submit. |
| [Semi-auto](docs/penggunaan.md#semi) | “Pilih yang terbaik. Gue mau cek hasil sebelum submit.” | Saat preview dan laporan uji siap. Kamu juga bisa meminta approval saat pemilihan, planning, atau sebelum build. |
| [Auto](docs/penggunaan.md#auto) | “Garap satu yang gratis $1–2 sampai submit. Biaya $0.” | Jika ada kendala yang perlu keputusanmu. Untuk operasi berkala, tambahkan jadwal, batas submission, dan waktu berhenti. |

### Apa yang terjadi setelah kamu memilih A?

1. **Research** membaca brief, syarat bukti, dan deadline. Kalau wajib bundle, worker memeriksa apakah agent boleh memulai sesi CLI dan apakah rekaman yang dibutuhkan bisa diambil sejak awal. [Sesi CLI dan bundler](docs/penggunaan.md#bundle)
2. **Executor** membuat karya sesuai plan dan menyimpan hasil tes. **Review** melakukan mock judgment terhadap syarat wajib dan rubrik. Jika tersedia, karya peringkat 1–3 menjadi pembanding. Jika leaderboard tertutup, laporan menjelaskan dasar penilaian yang tersedia.
3. **Orchestrator** meneruskan temuan ke Executor selama waktu, biaya, dan batas revisi masih cukup. Versi baru diuji ulang. Jika kamu meminta preview, proses menunggu persetujuanmu untuk versi yang lolos. [Contoh review dan revisi](#mock-judgment-dan-feedback-revisi)
4. **Submitter** mencocokkan paket dengan versi yang disetujui dan memeriksa bukti penerimaan. Kalau koneksi putus saat upload, ABONT mencari bukti pengiriman sebelumnya sebelum mempertimbangkan percobaan lain. [Penanganan kendala](docs/penggunaan.md#kendala)

Untuk melihat kapan cukup menunggu dan kapan perlu bertindak, buka [panduan worker](docs/penggunaan.md#worker). Untuk contoh pesan sehari-hari, lihat [kumpulan prompt](docs/penggunaan.md#prompt), [referensi slash command](docs/penggunaan.md#command), dan [sembilan studi kasus](docs/penggunaan.md#kasus).

## Arsitektur ABONT

![Orchestrator mengatur lima worker. Review bisa mengembalikan karya ke Executor atau meneruskannya ke Submitter. Semua tahap bertukar data lewat checkpoint dan room.](docs/images/makefun-architecture.svg)

| Bagian | Yang ditangani | Contoh keputusan |
| --- | --- | --- |
| **Orchestrator** | Menyimpan state, memilih agent berikutnya, mengatur jadwal, dan membatasi retry. | Review minta revisi. Orchestrator cek sisa anggaran sebelum memanggil Executor lagi. |
| **Worker agents** | Masing-masing mengerjakan satu tahap sesuai peran dan skill-nya. | Research menyerahkan brief dengan kriteria yang bisa diuji. |
| **Shared persistent state** | SQLite menyimpan checkpoint dan keputusan. Setiap room menyimpan kontrak JSON, artefak, bukti, log, dan receipt. | Setelah restart, sistem masih tahu kandidat mana yang sedang menunggu receipt. |

Agent selesai setelah menyerahkan hasil untuk tahapnya. Orchestrator memvalidasi hasil itu dan menentukan perpindahan berikutnya. [Kode dan aturan Orchestrator](control/orchestrator/README.md)

## Lima agent dan skill masing-masing

**Agent memegang tanggung jawab suatu tahap. Skill menjelaskan cara mengerjakannya.** Peta di bawah menampilkan nama skill satu per satu sesuai rancangan. Setiap nama mengarah ke satu panduan `SKILL.md` dengan masukan, langkah, dan bentuk hasil. [Indeks skill](control/skills/README.md) mengelompokkan 29 panduan untuk memudahkan pencarian.

### Scout Agent

Menemukan peluang yang layak dikerjakan. Scout mencatat sumber, hadiah, waktu, biaya, dan kemampuan yang dibutuhkan supaya Research tahu kenapa peluang itu dipilih.

| Skill | Yang dikerjakan |
| --- | --- |
| [`bounty-discovery`](control/skills/bounty-discovery/SKILL.md) | Menemukan peluang dan mencatat ID, URL sumber, serta tenggat. |
| [`initial-analysis`](control/skills/initial-analysis/SKILL.md) | Merangkum bentuk karya yang diminta dan hambatan yang terlihat. |
| [`reward-assessment`](control/skills/reward-assessment/SKILL.md) | Membandingkan nilai hadiah dengan biaya dan upaya yang diperkirakan. |
| [`feasibility-check`](control/skills/feasibility-check/SKILL.md) | Memeriksa apakah waktu, alat, akses, dan kemampuan memadai. |
| [`bounty-filtering`](control/skills/bounty-filtering/SKILL.md) | Memilih peluang yang lanjut ke Research dan mencatat alasannya. |

**Output rancangan** · `shortlist.json`. Di ABONT, shortlist untuk satu bounty disimpan di `scout.json`. [Peran Scout](control/agents/scout.md) · [Contoh shortlist](rooms/example-bounty/scout.json)

### Research Agent

Menentukan strategi yang paling masuk akal untuk memenangkan bounty. Brief yang dihasilkan menjelaskan apa yang harus dibuat, apa yang dinilai, dan bagaimana Executor membuktikan hasilnya.

| Skill | Yang dikerjakan |
| --- | --- |
| [`deep-research`](control/skills/deep-research/SKILL.md) | Membaca aturan, format, persyaratan bukti, dan kriteria penilaian dari sumber. |
| [`requirements-extraction`](control/skills/requirements-extraction/SKILL.md) | Mengubah aturan menjadi daftar syarat yang punya ID dan sumber. |
| [`competitor-analysis`](control/skills/competitor-analysis/SKILL.md) | Mencari pola dan peluang pembeda dari karya kompetitor yang bisa diakses. |
| [`leaderboard-analysis`](control/skills/leaderboard-analysis/SKILL.md) | Membaca peringkat yang tersedia dan mencatat keterbatasannya. |
| [`execution-planning`](control/skills/execution-planning/SKILL.md) | Memilih pendekatan, mengurutkan pekerjaan, dan menetapkan bentuk artefak. |
| [`acceptance-criteria`](control/skills/acceptance-criteria/SKILL.md) | Menulis kondisi lulus yang bisa dicek langsung pada kandidat. |

**Output** · `research.json` + `brief.md`. [Peran Research](control/agents/research.md) · [Contoh execution brief](rooms/example-bounty/brief.md)

### Executor Agent

Menghasilkan deliverable sesuai execution brief. Kalau Review meminta perubahan, Executor memperbaiki bagian yang disebutkan, menjaga bagian yang sudah lolos, dan menguji ulang dampaknya.

| Skill | Yang dikerjakan |
| --- | --- |
| [`web-development`](control/skills/web-development/SKILL.md) | Membuat halaman atau aplikasi web dan menjalankan alur pengguna yang diminta. |
| [`software-development`](control/skills/software-development/SKILL.md) | Membuat kode atau program yang memenuhi spesifikasi. |
| [`image-generation`](control/skills/image-generation/SKILL.md) | Membuat gambar atau aset visual sesuai format dan arahan brief. |
| [`video-generation`](control/skills/video-generation/SKILL.md) | Menyusun dan mengekspor video sesuai durasi, resolusi, serta kebutuhan audio. |
| [`content-writing`](control/skills/content-writing/SKILL.md) | Menulis teks sesuai tujuan, gaya, bahasa, dan batas panjang. |
| [`testing`](control/skills/testing/SKILL.md) | Menjalankan cek dan mencatat hasil yang benar-benar diamati. |
| [`artifact-packaging`](control/skills/artifact-packaging/SKILL.md) | Menyiapkan berkas deliverable dan manifest untuk kandidat review. |

**Output** · `deliverables/` + `execution.json`, dengan bukti di `evidence/`. [Peran Executor](control/agents/executor.md) · [Contoh eksekusi](rooms/example-bounty/execution.json)

### Review Agent

Menilai kualitas submission secara independen. Review memeriksa karya yang persis sama dengan yang dibuat Executor, mengevaluasi syarat wajib, lalu menilai kualitasnya menurut rubrik bounty.

| Skill | Yang dikerjakan |
| --- | --- |
| [`requirements-validation`](control/skills/requirements-validation/SKILL.md) | Mencocokkan setiap syarat wajib dengan artefak dan bukti. |
| [`mock-judging`](control/skills/mock-judging/SKILL.md) | Menilai karya dari sudut pandang juri berdasarkan kriteria yang tersedia. |
| [`competitor-benchmarking`](control/skills/competitor-benchmarking/SKILL.md) | Membandingkan kandidat dengan karya sejenis secara terukur jika ada data. |
| [`functional-testing`](control/skills/functional-testing/SKILL.md) | Mengulang cek fungsi yang penting untuk penilaian. |
| [`quality-scoring`](control/skills/quality-scoring/SKILL.md) | Memberi skor per dimensi sebagai masukan perhitungan Orchestrator. |
| [`revision-planning`](control/skills/revision-planning/SKILL.md) | Menulis masalah, perubahan yang diminta, dan bagian yang harus dipertahankan. |

**Output rancangan** · `review.json`. ABONT menyimpan satu laporan bernomor per percobaan, misalnya `reviews/review-001.json`. [Peran Review](control/agents/reviewer.md) · [Contoh review](rooms/example-bounty/reviews/review-001.json)

### Submitter Agent

Memastikan hasil yang disetujui benar-benar terkirim. Submitter boleh memvalidasi dan mengemas kandidat. Perubahan isi deliverable kembali melalui Executor dan Review.

| Skill | Yang dikerjakan |
| --- | --- |
| [`submission-preflight`](control/skills/submission-preflight/SKILL.md) | Memeriksa ulang akun, tujuan, tenggat, aturan terbaru, dan hash paket. |
| [`transcript-validation`](control/skills/transcript-validation/SKILL.md) | Memastikan transkrip wajib sesuai sumber, jenis rekaman, sesi, dan kandidat. |
| [`evidence-validation`](control/skills/evidence-validation/SKILL.md) | Memastikan bukti yang disertakan lengkap dan cocok dengan manifest. |
| [`makefun-submit`](control/skills/makefun-submit/SKILL.md) | Mengirim kandidat sekali lewat transport yang dikonfigurasi, mengikuti intent tersimpan. |
| [`submission-reconciliation`](control/skills/submission-reconciliation/SKILL.md) | Mencari dan mencocokkan receipt ketika status pengiriman belum jelas. |

**Output** · `receipt.json` setelah penerimaan terverifikasi. `submission.json` mencatat intent sebelum pengiriman. [Peran Submitter](control/agents/submitter.md) · [Contoh receipt simulasi](rooms/example-bounty/receipt.json)

Skill yang sama bisa dipakai untuk tujuan berbeda. Research memakai analisis kompetitor untuk **menentukan pembeda**. Review memakai proses pembandingan untuk **menguji apakah pembeda itu terlihat pada hasil**. Keduanya mencatat keterbatasan kalau data kompetitor atau leaderboard belum bisa diakses.

## Handoff antar-agent

Kalau Scout cuma bilang “ada bounty website US$10, coba riset”, Research harus mencari ulang konteks yang sudah ditemukan. Di ABONT, Scout menyerahkan ID sumber, tenggat, estimasi waktu dan biaya, serta alasan peluang itu layak diteruskan. Research menambahkan kriteria yang dapat diuji. File hasil setiap tahap menjadi masukan untuk tahap berikutnya.

Contoh berikut berasal dari [room landing page](rooms/example-bounty/README.md).

| Handoff | Yang perlu dibawa |
| --- | --- |
| Scout → Research | Bounty fiktif `example-bounty`, hadiah US$10, estimasi awal 45 menit, biaya tambahan US$0, dan alasan `PROCEED`. |
| Research → Executor | Brief observatorium dan syarat `AC-01` untuk viewport serta kontrol disclosure, lalu `AC-02` untuk bukti cek. |
| Executor → Review | HTML, catatan cek markup, nomor percobaan, dan SHA-256 berkas kandidat. |
| Review → Executor atau Submitter | Hash kandidat yang dinilai, hasil setiap syarat wajib, skor, keputusan, dan daftar perubahan jika perlu revisi. |
| Submitter → Orchestrator | Receipt yang sesuai bounty, intent, hash kandidat, dan mode pengiriman. |

JSON dipakai agar Orchestrator bisa memeriksa field wajib dan mencocokkan identitas kandidat. Markdown dipakai untuk brief yang nyaman dibaca manusia. [Skema dan aturan validasi](control/contracts/README.md)

## Status bounty dan pemulihan

Setiap bounty mempunyai state di SQLite. State menunjukkan langkah yang boleh dijalankan berikutnya dan membuat pekerjaan bisa dilanjutkan dari checkpoint setelah proses restart.

```mermaid
flowchart TD
    DISCOVERED["DISCOVERED"] --> RESEARCHING["RESEARCHING"] --> PLANNED["PLANNED"]
    PLANNED --> EXECUTING["EXECUTING"] --> REVIEWING["REVIEWING"]
    REVIEWING -->|REVISE| REVISION["REVISION_REQUIRED"]
    REVISION --> EXECUTING
    REVIEWING -->|PASS| APPROVED["APPROVED"]
    REVIEWING -->|Bukti belum bisa dinilai| BLOCKED["BLOCKED"]
    APPROVED --> SUBMITTING["SUBMITTING"]
    SUBMITTING --> RECONCILING["RECONCILING"]
    RECONCILING -->|Receipt cocok| SUBMITTED["SUBMITTED"]
    RECONCILING -->|Batas pencarian tercapai| HUMAN["WAITING_HUMAN"]
    SUBMITTED --> AWAITING["AWAITING_RESULT"] --> COMPLETED["COMPLETED"]
```

| Jika kamu melihat | Artinya |
| --- | --- |
| `REJECTED` | Scout atau Research menemukan alasan untuk tidak melanjutkan peluang. |
| `BLOCKED` | Ada sumber, bukti, atau akses yang dibutuhkan agar tahap bisa dinilai atau dilanjutkan. |
| `EXPIRED` | Tenggat sudah memasuki buffer minimum sebelum pengiriman. |
| `FAILED` | Tahap berhenti karena batas pengerjaan atau percobaan tercapai, atau provider menolak secara definitif. |
| `WAITING_HUMAN` | Kandidat live menunggu persetujuan, atau operator perlu menindaklanjuti checkpoint pengiriman. |

Sebelum Submitter mengirim, Orchestrator menyimpan **submission intent** dan checkpoint `RECONCILING`. Kalau respons putus setelah pengiriman dimulai, proses berikutnya mencari receipt dengan intent yang sama. `SUBMITTED` baru dipakai setelah receipt cocok. Pengumuman hasil bounty dicatat terpisah di `COMPLETED`. [Transisi lengkap](control/orchestrator/README.md) · [Cara melanjutkan setelah restart](control/database/README.md)

## Mock judgment dan feedback revisi

Review menjawab dua pertanyaan. **Apakah semua syarat wajibnya terpenuhi?** **Apakah hasilnya cukup bagus untuk diajukan?** Skor tinggi tetap gagal melewati gate jika syarat wajib seperti transkrip belum terpenuhi.

![Mock judgment. Skor 81,5 dari 100, ambang 85, seluruh syarat wajib lulus. Orchestrator meminta revisi karena skor kurang 3,5 poin.](docs/images/mock-judgment.svg)

| Dimensi | Bobot | Nilai | Kontribusi |
| --- | ---: | ---: | ---: |
| Requirement compliance | 30% | 100 | 30 |
| Functional quality | 20% | 85 | 17 |
| Creativity and originality | 20% | 65 | 13 |
| Visual and presentation | 15% | 70 | 10,5 |
| Competitive advantage | 10% | 60 | 6 |
| Submission readiness | 5% | 100 | 5 |
| **Total** | **100%** | | **81,5** |

Cek markup pada contoh menemukan deklarasi viewport dan kontrol disclosure. Teks interaksinya masih generik. Reviewer meminta **hook observasi yang lebih spesifik**, sambil meminta Executor mempertahankan deklarasi viewport dan kontrol disclosure. Percobaan kedua mendapat **91,75** dan lolos. Angka tersebut merupakan simulasi penilaian. [Review pertama](rooms/example-bounty/reviews/review-001.json) · [Review kedua](rooms/example-bounty/reviews/review-002.json) · [Bobot kualitas](control/policies/quality.json)

## Budget dan batas revisi

Feedback loop punya batas supaya sebuah bounty tidak bolak-balik antara Executor dan Reviewer tanpa keputusan. Orchestrator mengecek maksimum revisi, waktu pengerjaan, biaya tambahan, jarak aman dari tenggat, serta ambang kualitas.

![Contoh budget. Pengerjaan 30 menit ditambah tiga revisi masing-masing 15 menit. Total 75 menit, maksimal empat review, dengan reward bersih US$10 atau US$8 per jam jika menang.](docs/images/execution-budget.svg)

Pada simulasi ini, hadiah **US$10** dan biaya tambahan **US$0**. Estimasi **75 menit** menjumlahkan waktu pengerjaan awal dan tiga revisi. Angka itu belum memasukkan discovery, research, review, dan submission. Pengaturan `max_execution_time_minutes` pada ABONT menghitung waktu sejak masuk `EXECUTING`, termasuk review dan waktu tunggu sebelum pengiriman.

Kalau batas tercapai saat kandidat belum memenuhi syarat, Orchestrator menghentikan pengerjaan sebelum submit. [Kebijakan budget](control/policies/budget.json) · [Cara membaca aturan budget](control/policies/README.md)

## Struktur repo dan isi room

**`control/` adalah tempat aturan dan kode yang dipakai bersama. `rooms/` adalah workspace dan riwayat per bounty.** Satu room menyatukan brief, kandidat, review, dan receipt agar pekerjaan dapat dibaca ulang tanpa harus menelusuri chat.

| Folder | Isi dan kapan dibuka |
| --- | --- |
| [`control/`](control/README.md) | Titik masuk CLI dan cara mengoperasikan workflow. |
| [`control/agents/`](control/agents/README.md) | Lima definisi peran dengan masukan, tanggung jawab, dan keluaran. |
| [`control/skills/`](control/skills/README.md) | Prosedur reusable yang dipakai agent untuk mengerjakan tugasnya. |
| [`control/contracts/`](control/contracts/README.md) | Skema JSON untuk memvalidasi handoff, intent, dan receipt. |
| [`control/orchestrator/`](control/orchestrator/README.md) | State machine, scheduler, dispatcher, retry, dan recovery. |
| [`control/policies/`](control/policies/README.md) | Batas anggaran, rubrik kualitas, dan keputusan pengiriman. |
| [`control/database/`](control/database/README.md) | Penyimpanan checkpoint serta event SQLite, dan cara memulihkannya. |
| [`control/adapters/`](control/adapters/README.md) | Simulasi lokal, jalur Hermes, Telegram, dan interface transport MakeFun. |
| [`control/tests/`](control/tests/README.md) | Pengujian feedback loop, restart, dan receipt. |
| [`rooms/`](rooms/README.md) | File kerja per bounty. Buka [contoh](rooms/example-bounty/README.md) untuk menelusuri satu pekerjaan utuh. |

Saat mengaudit room, baca `brief.md` dan `execution.json` terlebih dahulu. Lanjutkan ke `deliverables/`, `evidence/`, dan `reviews/` untuk menemukan dasar keputusan. Periksa `submission.json`, `receipt.json`, dan `logs/` untuk mengikuti pengiriman serta hasilnya.

## Lima peran, satu eksekusi aktif

![Runtime berurutan. Scout, Research, Executor, Review, dan Submitter berjalan bergantian. Satu worker aktif per workspace dan seluruh tahap memakai checkpoint yang sama.](docs/images/sequential-runtime.svg)

Kelima agent adalah **lima peran logis**. Satu workspace menjalankan paling banyak satu worker aktif pada satu waktu. Mac lokal menjadi host utama. Kelayakan VPS perlu diukur terpisah. Hermes bisa dipanggil bergantian dengan instruksi peran, skill relevan, dan artefak tahap sebelumnya. Pada mode live, tindakan kirim dan pencarian receipt diteruskan ke transport MakeFun yang dikonfigurasi.

Kalau Review meminta revisi, giliran berpindah ke Executor lalu kembali ke Review. SQLite menyimpan posisi keduanya. Telegram atau CLI bisa dipakai operator untuk melihat status dan membuka checkpoint yang membutuhkan keputusan. [Runtime dan kontrol operator](control/adapters/README.md)

## Menjalankan ABONT lewat CLI

Mode percakapan menentukan kapan operator mengambil keputusan. Perintah mesin seperti `tick`, `run` dan `cycle` memajukan pekerjaan sesuai checkpoint dan izin tersimpan.

- **Manual** memakai `/mode manual`. Cari lewat `/scout`, lalu pilih tahap atau beri mandat eksplisit untuk satu bounty.
- **Semi-auto** memakai `/mode semi-auto`. Setujui pilihan atau plan lewat `/approve A`. Setelah preview, gunakan `/submit A v2` sesuai versi. Untuk live sertakan ID approval dan ikuti kebijakan akun.
- **Hands-off** memakai `/mode auto` dengan mandat kirim eksplisit serta policy yang sesuai. Jadwal pencarian hanya memperbarui katalog. Penjadwal host memanggil `cycle` untuk jadwal chat. Impor live melalui `discover` tetap berhenti di preview.

Lihat [perintah yang tersedia](control/README.md) dan [batas izin](control/policies/README.md).

## Coba simulasi lokal

Dari akar checkout, jalankan dengan Python 3.11+ pada macOS atau Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt

python -m control.cli --workspace .runtime/demo discover
python -m control.cli --workspace .runtime/demo run
python -m control.cli --workspace .runtime/demo status example-bounty
```

Buka `.runtime/demo/rooms/example-bounty/` untuk melihat halaman hasil revisi, dua laporan review, dan contoh bukti penerimaan yang dibuat secara lokal. Contoh berhenti di `AWAITING_RESULT`. Kamu bisa mencatat hasil simulasi dengan `python -m control.cli --workspace .runtime/demo result example-bounty LOST --source "Hasil fiktif latihan"`.

Latihan berjalan lokal setelah dependensi terpasang. Untuk pengiriman nyata, periksa konfigurasi worker dan koneksi layanan tujuan. [Panduan adapter](control/adapters/README.md)
