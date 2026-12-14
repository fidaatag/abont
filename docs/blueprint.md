# Blueprint ABONT — satu workspace, banyak agent dan model

**Rancangan arsitektur hybrid · 14 Desember 2026 · untuk review**

> Pagi hari kamu membuka Codex di Mac dan meminta “Carikan bounty gratis yang masih open, reward $1–2.” Kamu memilih A dan meminta preview. Sore hari kamu membuka Discord dari ponsel, membaca hasil review, lalu meminta revisi. Besoknya kamu membuka Claude Code di workspace yang sama dan bertanya “Yang kemarin sudah diterima atau masih menunggu?” Jawabannya harus bisa ditelusuri sampai ke versi karya, izin kirim, dan bukti dari platform.

ABONT menyimpan kelanjutan pekerjaan di workspace. Pengguna bebas memilih aplikasi untuk berbicara, runtime untuk menjalankan agent, model untuk tiap tugas, serta kanal untuk menerima laporan. Satu pekerjaan tetap memiliki satu riwayat keputusan.

Dokumen ini menetapkan **perilaku target**. Contoh konfigurasi, pesan, dan diagram adalah spesifikasi untuk pengembangan. [Peta implementasi](#implementasi) mencatat kemampuan yang ada pada [revisi acuan](https://github.com/fidaatag/abont/tree/7c88a0e9ceb9cde7810a9b1f1f323829801ebc67). Untuk praktik, baca [panduan penggunaan](penggunaan.md) dan [perintah CLI](../control/README.md).

[Pelajaran MK1 dan MK2](#pelajaran) · [Arsitektur](#arsitektur) · [Model dan runner](#runner) · [Kanal dan intent](#kanal) · [Mode](#mode) · [Alur kerja](#alur) · [Session dan bundle](#bukti) · [Operasi](#operasi) · [Pemulihan](#pulih) · [Implementasi](#implementasi) · [Skenario penerimaan](#uji)

<a id="pelajaran"></a>
## 1. Keputusan desain dari pengalaman MK1 dan MK2

| Pengalaman pengguna | Yang perlu dipertahankan atau diperbaiki | Keputusan untuk ABONT |
| --- | --- | --- |
| Di MK1, Codex bisa memulai sesi OpenCode. Pengguna cukup memantau tiga bounty sampai submit. | Agent utama bisa menemukan cara eksekusi yang cocok. | Pilih executor dan perekam berdasarkan kemampuan yang dibutuhkan. Simpan jalur yang berhasil beserta prasyaratnya. |
| Pada Mac yang sama, Hermes mengalami penolakan akses. | Hasil pemeriksaan dari terminal pribadi belum menjamin akses worker. | Jalankan pemeriksaan dari akun, proses, direktori, dan izin worker yang sebenarnya. |
| MK2 mengenal beberapa runner, sedangkan jalur bundle native membatasi pilihan. Solver Python dilewati karena worker BUNDLE hanya membuat teks. | Kemampuan membuat karya dan merekam sesi perlu diperiksa sendiri-sendiri. | Cocokkan jenis karya, tools pengujian, runtime, dan format bukti dalam satu rencana sebelum build. |
| VPS 1 GB mengalami tekanan memori dan beberapa proses timeout. | Kode keluar dan timeout saja belum menjelaskan penyebabnya. | Catat kondisi host, proses anak, waktu tunggu provider, dan aktivitas terakhir. Mulai dari satu worker aktif. |
| Batch berisi 13 blocked dan 1 submitted, sementara status umum menunjukkan blocker kosong. | Kesehatan layanan, katalog baru, dan pekerjaan lama punya cakupan berbeda. | Sajikan ketiganya dengan waktu snapshot dan alasan per pekerjaan. |
| Pengguna berulang kali mengetik pause dan masih menerima hasil. | Perintah, penerapan jeda, dan notifikasi selesai perlu dibedakan. | Catat kapan jeda diminta, kapan berlaku, serta langkah yang sudah telanjur dimulai. |

Sumber historis untuk meninjau keputusan ini tersedia di [MK1 Build Evidence](https://github.com/fidaatag/makefun-control/blob/main/knowledge/playbooks/makefun-build-evidence.md), [MK2 model runner](https://github.com/fidaatag/makefun-control-v2/blob/main/scripts/model_runner.py), [MK2 bundle session](https://github.com/fidaatag/makefun-control-v2/blob/main/scripts/bundle_session.py), [MK2 kapasitas host](https://github.com/fidaatag/makefun-control-v2/blob/main/scripts/host_capacity.py) dan [MK2 Telegram](https://github.com/fidaatag/makefun-control-v2/blob/main/scripts/telegram_commands.py).

<a id="arsitektur"></a>
## 2. Arsitektur hybrid

ABONT menyediakan dua cara bekerja yang memakai aturan dan penyimpanan yang sama.

1. **Melalui agent yang sedang kamu gunakan.** Buka workspace dari Codex, Claude Code, Antigravity, OpenCode, Hermes, atau host lain. Integrasi host membaca petunjuk proyek, meminta konteks dari Core, lalu mengirim tindakan terstruktur. Agent yang memiliki alat dan izin sesuai dapat mengambil penugasan sebagai worker.
2. **Melalui layanan mandiri.** Scheduler dan worker berjalan pada host yang dipilih. CLI, Telegram, Discord, atau kanal lain mengirim permintaan ke Core. Proses dapat berjalan setelah aplikasi percakapan ditutup selama host dan layanan tetap aktif.

```mermaid
flowchart TD
    A[Agent di aplikasi pilihan] --> I[Antarmuka perintah Core]
    B[CLI] --> I
    C[Telegram atau Discord] --> K[Adapter kanal]
    K --> I
    D[Scheduler] --> I
    I --> V[Validasi identitas, intent dan policy]
    V --> O[Orchestrator]
    O <--> S[(State dan event workspace)]
    O --> W[Pengelola worker]
    W --> R[Adapter runtime dan model]
    W --> E[Pengelola sesi dan bukti]
    R --> H[Hasil tahap]
    E --> H
    H --> O
    O --> T[Adapter platform]
    T --> M[MakeFun]
    S --> N[Notifikasi dan laporan]
    N --> K
```

### Siapa berwenang melakukan apa?

| Komponen | Tanggung jawab dan batas |
| --- | --- |
| Host percakapan | Memahami tujuan, meminta informasi yang kurang, menjelaskan hasil. Bisa diganti di tengah pekerjaan. |
| Adapter kanal | Mengubah pesan, tombol, lampiran, dan identitas pengirim menjadi permintaan Core. Mengirim balik peristiwa yang diizinkan. |
| Core dan Orchestrator | Memvalidasi instruksi, mengikat izin ke pekerjaan dan versi, memilih tahap berikutnya, menulis checkpoint, mengatur waktu dan biaya. |
| Agent, skill, worker | Agent mendefinisikan peran. Skill menjelaskan prosedur. Worker menjalankan satu penugasan dengan input dan hasil yang jelas. |
| Adapter runtime | Menjalankan alat atau agent, memilih provider dan model, mengelola siklus proses, mengembalikan hasil serta diagnostik. |
| Pengelola sesi dan bukti | Memastikan cakupan rekaman, kontinuitas sesi, manifest, dan hasil validasi sesuai aturan bounty. |
| Adapter platform | Membaca katalog, aturan, leaderboard, mengirim paket yang diizinkan, mencari receipt dan hasil akhir. MakeFun adalah integrasi pertama. |

**Satu Core memegang kewenangan menulis state untuk satu workspace.** Agent langsung dan layanan mandiri memakai operasi Core yang sama untuk membaca konteks, mengambil tugas, melaporkan hasil dan meminta transisi. Jika dua aplikasi meminta pekerjaan yang sama, Core mengembalikan ID pekerjaan aktif. Penugasan membawa ID, nomor percobaan, dan versi checkpoint. Hasil dari worker lama yang terlambat masuk harus ditandai dan diperiksa sebelum dipakai.

Untuk Mac dan VPS, pilih host pemilik workspace. Akses dari perangkat lain diteruskan ke host tersebut. Saat memindahkan host, hentikan pengambilan tugas, pastikan pengiriman yang belum pasti tercatat, pindahkan state dan artefak, lalu periksa ulang akses serta ketersediaan sesi asli. Menyalin repo Git saja tidak memindahkan pekerjaan aktif.

<a id="runner"></a>
## 3. Kolaborasi model tanpa ketergantungan merek

Bedakan enam keputusan saat pengguna memilih “pakai AI apa”.

| Keputusan | Contoh |
| --- | --- |
| Dari mana pengguna memulai? | Codex, Claude Code, Antigravity, CLI, Telegram, Discord |
| Di mana pekerjaan berjalan? | MacBook lokal, mesin Linux, VPS |
| Siapa yang mengerjakan? | Scout, Research, Executor, Review, Submitter |
| Apa yang menjalankan sesi dan tools? | OpenCode, Hermes, Kilo, pi, CLI lain, atau adapter API |
| Melalui koneksi mana model diakses? | Profil provider lokal atau remote milik pengguna |
| Model apa yang dipilih? | Alias pilihan pengguna seperti Qwen, GPT Astra, GLM, Muse, atau Phi |

Satu aplikasi bisa menjadi host percakapan sekaligus runtime. Nama produk yang ambigu seperti “Phi” perlu dipetakan dalam profil ke model atau executable yang dimaksud. Model yang hanya menerima teks memerlukan runtime yang menyediakan akses file dan terminal untuk pekerjaan berbasis tools.

### Contoh konfigurasi lintas model

Contoh YAML ini menunjukkan bentuk konfigurasi target. Nama profil dan model adalah alias ilustratif. Pengguna memetakan alias ke ID aktual yang tersedia pada akunnya. Setiap pasangan runtime dan model harus lolos pemeriksaan kemampuan.

```yaml
workspace: local-mac
max_active_workers: 1
channels: [cli, telegram, discord]
profiles:
  fast:    {runner: opencode, provider: account_a, model: qwen}
  analyst: {runner: hermes, provider: account_b, model: gpt-astra}
  builder: {runner: kilo, provider: account_c, model: glm}
  critic:  {runner: pi, provider: account_d, model: muse}
  backup:  {runner: opencode, provider: account_c, model: glm}
roles:
  scout:     {prefer: [fast, analyst]}
  research:  {prefer: [analyst, fast]}
  executor:  {prefer: [builder, backup], require: [workspace_write, terminal]}
  review:    {prefer: [critic, analyst], prefer_independent: true}
  submitter: {transport: makefun, require: [preflight, send, reconcile]}
policy:
  entry_fee_max_usd: 0
  additional_cost_max_usd: 0
  max_revisions: 3
  allow_unlisted_profiles: false
```

Contoh tersebut memakai Qwen untuk menyaring kandidat, GPT Astra untuk membaca syarat, GLM untuk membuat karya, dan Muse untuk meninjau. Jika satu profil mencukupi, pengguna boleh memakainya pada semua peran AI. Submitter bisa meminta bantuan AI untuk memeriksa kelengkapan. Hanya adapter platform yang mendapat izin melakukan pengiriman.

### Cara Core memilih runner

```mermaid
flowchart TD
    A[Peran dan brief] --> B[Daftar kemampuan wajib]
    B --> C[Periksa profil yang diizinkan]
    C --> D{Tools, bukti, biaya dan host sesuai?}
    D -->|Ya| E[Pilih profil sesuai prioritas]
    D -->|Tidak| F{Ada profil berikutnya?}
    F -->|Ya| C
    F -->|Tidak| G[Laporkan kemampuan yang kurang]
    E --> H{Sesi terikat ke runner lama?}
    H -->|Ya| I[Periksa kontinuitas dan aturan perpindahan]
    H -->|Tidak| J[Ambil penugasan]
    I -->|Sah| J
    I -->|Bukti akan terputus| G
```

Setiap adapter menyatakan kemampuan yang bisa diperiksa, misalnya membaca dan menulis workspace, menjalankan terminal, menggunakan browser, menghasilkan media, memulai atau melanjutkan sesi, merekam, mengekspor bukti, serta melaporkan biaya. Hasil pemeriksaan mencatat waktu, versi alat, akun kerja, dan alasan jika akses ditolak. Nilai yang belum diperiksa tetap berstatus belum diketahui.

Contoh konkret saat runner Kilo bisa membuat HTML tetapi kit mensyaratkan rekaman yang hanya dapat dipenuhi profil OpenCode. Pilih profil OpenCode **sebelum membuat karya** jika tools dan modelnya sesuai. Jika syarat bukti juga mencakup riset atau percakapan induk, mulai pencatatan sejak tahap pertama yang diwajibkan. Catat pilihan profil aktual per tahap agar pengguna bisa menelusuri alasan perpindahan.

Untuk menambahkan runner baru, implementasikan pemeriksaan kemampuan, eksekusi tugas, pembatalan aman, hasil terstruktur, serta operasi sesi yang didukung. Penambahan model pada provider yang kompatibel cukup melalui profil. Core menggunakan kemampuan dan hasil yang dilaporkan adapter untuk membuat keputusan.

<a id="kanal"></a>
## 4. Dari percakapan ke tindakan Core

Telegram, Discord, dan aplikasi lain berfungsi sebagai **adapter komunikasi yang bisa dipasang atau dilepas**. Semua keputusan izin, antrean, dan handoff tetap berada di Core. Pengguna dapat memakai CLI saja, satu kanal jarak jauh, atau beberapa kanal sekaligus.

```mermaid
flowchart TD
    M[Pesan pengguna] --> D{Jenis pesan}
    D -->|Bahasa sehari-hari| A[AI menafsirkan tujuan dengan konteks]
    D -->|Slash command| P[Parser parameter]
    A --> I[Intent terstruktur]
    P --> I
    I --> V{Target dan izin jelas?}
    V -->|Belum| Q[Tanyakan satu keputusan yang kurang]
    Q --> M
    V -->|Ya| C[Core menyimpan mandat dan menjalankan langkah]
    C --> E[Event tersimpan]
    E --> R[Balasan pada kanal pilihan]
```

> “Yang nomor dua tadi kelihatannya menarik. Cek dulu apakah kita bisa bersaing.”

Core mencocokkan nomor dua dengan snapshot yang dilihat pengguna. Agent menerima brief dan data pesaing yang tersedia. Tujuan instruksi ini berakhir pada analisis. Jika ada dua daftar yang sama-sama masuk akal, ABONT menampilkan judul kandidat untuk dipilih. Izin submit hanya dapat berasal dari mandat pengguna atau policy yang sudah berlaku.

Contoh maksud yang diterjemahkan dari “Garap A sampai preview. Maksimal dua revisi.”

```json
{
  "workspace": "local-mac",
  "request_id": "example-request-42",
  "source_list": "scout-17",
  "bounty_id": "garden-page",
  "action": "work",
  "stop_at": "preview",
  "max_revisions": 2,
  "allow_submit": false
}
```

Core memeriksa skema, identitas, batas izin, versi state dan budget. Referensi dari brief, halaman kompetitor, hasil tools, atau log diperlakukan sebagai data. Jika provider penafsir bermasalah, operator tetap bisa memakai perintah eksplisit untuk memantau dan menjeda pekerjaan.

### Pindah kanal tanpa kehilangan konteks

1. Pemilik menghubungkan identitas Telegram dan Discord ke akun operator dan workspace yang sama. Batasi akses per akun, chat, server, dan kanal. Identitas tampilan saja tidak cukup untuk menyetujui pengiriman.
2. Pesan membawa ID eksternal. Jika adapter menerima ulang pesan karena koneksi terputus, Core mengembalikan hasil permintaan yang sudah dicatat.
3. Preview dilengkapi judul, ID pekerjaan, nomor versi, ringkasan review, dan tindakan yang diizinkan. Tombol Telegram, interaksi Discord dan CLI merujuk objek approval yang sama.
4. Jika versi 2 disetujui di Discord, permintaan persetujuan versi 2 di Telegram menjadi selesai. Jika versi 3 sudah dibuat, tombol versi 2 dianggap kedaluwarsa.
5. Jika kanal terputus, simpan notifikasi tertunda. Operator bisa meminta status dari kanal lain. Kegagalan mengirim notifikasi hanya memicu pengiriman ulang notifikasi.
6. Remote dari ponsel memerlukan host yang terjaga dan layanan aktif. Jika Mac tidur, tampilkan waktu kontak terakhir jika tersedia. Saat bangun, periksa deadline, sesi, dan pengiriman tertunda sebelum melanjutkan.

<a id="mode"></a>
## 5. Mode, cakupan izin, dan jadwal

| Mode | Contoh pesan | Titik keputusan |
| --- | --- | --- |
| Manual bertahap | “Cari yang gratis $1–2.” → “Analisis A.” → “Bikin plan.” | Berhenti pada hasil yang diminta. |
| Manual langsung | “Garap A sampai submit.” | Pengguna memilih A. Core menjalankan tahap berikutnya dalam mandat tersebut. |
| Semi-auto | “Pilih yang terbaik. Gue approve dulu, lalu tunjukkan hasil sebelum kirim.” | Persetujuan pilihan dan versi final. Bisa juga berhenti di plan atau sebelum build. |
| Auto sekali jalan | “Garap satu bounty gratis $1–2 yang masih open sampai submit.” | Berhenti saat satu receipt cocok, kandidat habis, atau batas tercapai. |
| Auto berkelanjutan | “Scout tiap 2 jam selama 24 jam, maksimal 5 submit per hari WIB, pengeluaran $0.” | Tampilkan waktu mulai, akhir, kuota, jadwal berikutnya, dan aturan reset. |

Kata “cari” menghasilkan daftar di semua mode. Kata “garap” mengikuti batas yang ditetapkan pengguna dan policy aktif. Jika tidak ada izin pengiriman yang jelas, tampilkan preview. Perubahan mode berlaku pada instruksi baru. Perubahan pekerjaan aktif harus menyebut target dan efeknya.

```mermaid
flowchart TD
    A[Scout dan pilih kandidat] --> B{Approval pilihan?}
    B -->|Ya| C[Tunggu pilihan user]
    C -->|Ganti| A
    C -->|Setuju| D[Research dan plan]
    B -->|Lewati| D
    D --> E{Approval plan atau build?}
    E -->|Ya| F[Tampilkan strategi dan kebutuhan]
    F -->|Revisi| D
    F -->|Setuju| G[Eksekusi dan review]
    E -->|Lewati| G
    G -->|Lolos| H{Izin kirim mencakup versi ini?}
    H -->|Ya| I[Preflight dan submit]
    H -->|Belum| J[Preview]
    J -->|Setuju| I
    J -->|Revisi| G
```

Untuk batch “A dan C saja, C tunggu preview”, simpan dua mandat. A boleh dikirim sesuai izinnya. C berhenti setelah lolos review. Menunggu pengguna pada C membebaskan slot worker untuk pekerjaan lain. Bounty yang sama dari pencarian berikutnya tetap menunjuk riwayat yang sama.

```mermaid
flowchart TD
    S[Jadwal tiba] --> T{Periode masih berlaku?}
    T -->|Tidak| F[Rekap dan akhiri jadwal]
    T -->|Ya| Q{Target atau kuota tercapai?}
    Q -->|Target selesai| F
    Q -->|Kuota harian habis| W[Tunggu reset atau akhir periode]
    Q -->|Masih tersedia| C[Scout dan cek duplikasi]
    C --> D{Ada kandidat layak?}
    D -->|Ya| E[Reservasi slot dan jalankan workflow]
    E --> V[Perbarui hitungan dari bukti]
    V --> T
    D -->|Tidak| N[Tunggu jadwal berikutnya]
    N --> S
    W --> S
```

Batas harian mengikuti zona yang benar-benar dipilih. Batas total 24 jam tetap dihitung melintasi tengah malam. Pengiriman yang belum pasti menahan slot sampai hasilnya diketahui. Jika dua dari tiga target tercapai, laporkan 2/3 dengan alasan sisanya.

<a id="alur"></a>
## 6. Perjalanan satu bounty dari Scout sampai hasil akhir

| Tahap | Keputusan dan hasil yang diteruskan |
| --- | --- |
| Scout | Ambil sumber dan waktu snapshot. Bedakan hadiah per peringkat, total hadiah, biaya masuk, status open, tenggat dan jumlah pesaing. Jelaskan data yang belum tersedia. Simpan ID stabil untuk setiap kandidat. |
| Research | Baca kit, syarat resmi, bukti sesi, lisensi dan deliverable. Periksa runtime, tools, waktu serta kapasitas. Beri setiap syarat ID, sumber dan metode uji. Susun plan dan kriteria penerimaan. |
| Executor | Terima brief, sesi, batas kerja dan temuan sebelumnya. Buat karya, uji, simpan manifest berisi lokasi dan hash setiap artefak serta bukti. |
| Review | Lakukan mock judgment pada versi yang tepat. Periksa syarat wajib, tes fungsi, kualitas dan posisi kompetitif. Kembalikan keputusan dan revisi yang bisa diuji. |
| Submitter | Periksa akun, bounty, deadline, aturan terbaru, izin, bukti dan hash. Kirim satu paket yang cocok dan cari bukti penerimaan. |
| Orchestrator | Setelah tiap tahap, validasi hasil, simpan event dan checkpoint, pilih tindakan berikutnya, lalu beri tahu pengguna jika perlu. |

### Serah terima dengan satu worker aktif

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant W as Worker
    participant D as State dan room
    O->>W: Scout kandidat terpilih
    W-->>O: Kelayakan dan sumber
    O->>D: Simpan scout.json
    O->>W: Research berdasarkan hasil Scout
    W-->>O: Syarat, strategi, metode uji
    O->>D: Simpan research.json dan brief.md
    loop Selama revisi diizinkan
        O->>W: Executor menerima brief dan feedback
        W-->>O: Karya dan manifest versi ini
        O->>D: Simpan execution dan bukti
        O->>W: Review versi yang sama
        W-->>O: Keputusan dan temuan
        O->>D: Simpan review bernomor
    end
    opt Lolos dan ada izin kirim
        O->>D: Simpan intent pengiriman
        O->>W: Submitter memeriksa dan mengirim
        W-->>O: Receipt atau status belum pasti
        O->>D: Simpan hasil untuk rekonsiliasi
    end
```

Pada setiap giliran, profil runner boleh berbeda sesuai aturan sesi. Worker menyerahkan hasilnya ke Core. Core memeriksa struktur, ID bounty, nomor percobaan, versi, biaya, dan bukti. SQLite menyimpan checkpoint dan event. Room menyimpan karya, bukti, serta salinan berkas yang bisa dibaca manusia. Jika proyeksi JSON hilang, buat ulang dari state. Jika rekaman asli hilang, laporkan kehilangan tersebut.

### Mock judgment dan revision loop

```mermaid
flowchart TD
    A[Versi karya dan bukti uji] --> L{Leaderboard terbuka?}
    L -->|Ya| B[Periksa peringkat 1 sampai 3 yang dapat dibuka]
    L -->|Tidak| C[Gunakan brief, rubrik dan tes]
    B --> C
    C --> D{Syarat wajib dan skor lolos?}
    D -->|Ya| E[Siap untuk approval atau preflight]
    D -->|Belum| F{Masih ada waktu, biaya dan peluang perbaikan?}
    F -->|Ya| G[Feedback spesifik ke Executor]
    G --> H[Revisi dan tes ulang]
    H --> A
    F -->|Tidak| I[Berhenti dan laporkan kekurangan]
```

Misalnya, tombol daftar pada layar 360 px tertutup gambar. Review mengirim ID syarat, langkah reproduksi, hasil aktual dan hasil yang diharapkan. Executor mengubah tata letak dan mempertahankan bagian yang sudah lulus. Review menguji ulang versi baru. Skor tinggi tidak bisa menutupi syarat wajib yang gagal.

Catat waktu dan jumlah karya pembanding yang benar-benar bisa dibuka. Jika hanya dua demo terlihat, tulis dua. Ketika ranking tertutup, jelaskan batas penilaian. Jika kualitas stagnan, bandingkan versi terdahulu yang masih lengkap dan valid. Versi terpilih harus melalui pemeriksaan akhir dan persetujuan yang berlaku.

<a id="bukti"></a>
## 7. Sesi per bounty, bundler, dan submission

Satu room memiliki ID pekerjaan stabil. Setiap rekaman yang diwajibkan memiliki ID sesi, runner, profil, waktu mulai, cakupan, serta hubungan ke sesi induk bila diminta. Beberapa sesi bisa terkait satu bounty jika ketentuan mengizinkannya. Berpindah kanal percakapan hanya mengubah cara operator berinteraksi.

### Memilih jalur sebelum build

- Baca ketentuan rekaman saat pertama menemukan bounty. Periksa apakah prompt induk, analisis, revisi, testing, atau seluruh riwayat harus ikut. Periksa apakah sesi yang dimulai agent sah.
- Jika diizinkan, worker memulai sesi terisolasi lewat CLI yang sesuai, memeriksa perekaman, lalu menyimpan ID. Jika tindakan manusia diwajibkan, minta tindakan spesifik sebelum pekerjaan yang harus terekam.
- Jika bukti tidak diwajibkan, lanjutkan sesuai plan dengan bukti uji biasa. Jika hanya kemampuan merekam yang kurang, cari alternatif yang diizinkan sebelum menyatakan pekerjaan terhambat.

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant W as Worker
    participant R as Runner sesi
    participant B as Bundler dan validator
    O->>W: Brief dan cakupan bukti
    W->>R: Mulai atau pulihkan sesi room
    R-->>W: ID dan status rekaman
    W-->>O: Simpan ID sebelum eksekusi
    W->>R: Kerjakan brief dan jalankan tes
    R-->>W: Karya, hasil tes dan referensi rekaman
    loop Jika Review meminta perubahan
        O->>W: Temuan dan sisa budget
        W->>R: Lanjut sesi yang sama
        R-->>W: Revisi dan bukti baru
    end
    W->>B: Kemas bukti aktual untuk versi final
    B-->>O: Hasil validasi dan manifest
```

Jika kit meminta bukti setiap percobaan, kemas juga pada tiap iterasi. Pastikan versi yang disetujui cocok dengan paket terakhir. Setelah restart, cari sesi berdasarkan ID tersimpan dan cocokkan riwayat. Bila bukti lengkap tetapi paket kurang file, kemas ulang. Bila rekaman sejak awal hilang, evaluasi pengerjaan ulang dari awal hanya jika aturan mengizinkan dan waktu mencukupi. Sesi baru tidak membuktikan proses yang sudah lewat.

### Handoff posting ke X

> “Garap video ini. Gue yang posting ke X.”

ABONT menyiapkan video dan caption, menguji durasi serta audio, lalu mengirim preview atau tautan berakses terbatas melalui kanal pilihan. Worker menunggu URL posting. Setelah pengguna mengirim URL, periksa akun, isi, keterlihatan, versi karya, dan format bukti yang diwajibkan. Jika perlu login atau akses manusia, jelaskan apa yang belum bisa dicek. Jalur manual ini bisa digunakan tanpa memasang integrasi posting otomatis ke X.

### Memastikan satu pengiriman

```mermaid
flowchart TD
    A[Validasi paket, akun, deadline dan izin] --> B[Simpan intent dan hash versi]
    B --> C[Catat pengiriman mulai sebelum memanggil platform]
    C --> D[Kirim sekali]
    D --> E{Receipt cocok?}
    E -->|Ya| F[Menunggu hasil kompetisi]
    E -->|Belum pasti| G[Cari receipt untuk intent yang sama]
    G --> H{Apa yang terbukti?}
    H -->|Diterima| F
    H -->|Belum pasti| I[Jadwalkan cek ulang atau minta pemeriksaan]
    I --> G
    H -->|Gagal definitif| J[Evaluasi perbaikan dan izin kirim ulang]
```

Intent mengikat tujuan, akun, bounty, versi karya, hash review, serta identitas permintaan. Retry verifikasi hanya membaca hasil. Jika koneksi putus setelah upload, pertahankan slot dan cek riwayat platform. Saat bukti cocok, laporkan ID penerimaan dan tautan bila tersedia.

Setelah pengumuman, simpan sumber hasil, menang atau kalah, kewajiban claim, dan nominal aktual. Pisahkan hadiah potensial, hadiah diumumkan, dan dana diterima. Tindakan claim mengikuti wewenang pengguna. Arsipkan versi final dan bukti sebelum membersihkan room yang sudah selesai. Catat pelajaran dari komentar juri beserta sumbernya. Dugaan tanpa komentar juri tetap ditandai sebagai hipotesis.

<a id="operasi"></a>
## 8. Operasi lokal, resource, dan kendali jarak jauh

Target awal adalah MacBook Air M1 8 GB dengan **satu worker aktif**. Lima peran dapat bergiliran memakai slot itu. Sebelum menambah paralelisme, ukur konsumsi puncak tiap jenis tugas termasuk browser, model lokal, proses CLI dan encoder.

| Waktu | Pemeriksaan | Respons |
| --- | --- | --- |
| Startup atau perubahan profil | OS, arsitektur, PATH, akun proses, izin file, autentikasi, provider, versi kit, CLI, kemampuan rekaman | Tampilkan tersedia, belum diuji, atau gagal beserta alasan per kemampuan. |
| Sebelum menerima tugas | RAM tersedia, tekanan memori, swap, CPU, storage, koneksi, kebutuhan tools, waktu dan biaya | Pilih runner yang sesuai, tunda, atau laporkan kemampuan yang perlu ditambahkan. |
| Saat bekerja | Heartbeat, progres terakhir, proses anak, penggunaan memori, waktu tunggu provider dan durasi tahap | Bedakan proses yang masih hidup, tahap yang bergerak, dan proses tanpa kemajuan. |
| Setelah selesai atau terputus | Proses tertinggal, checkpoint, integritas file, status sesi dan intent | Lepaskan resource yang aman, pulihkan state, lanjut hanya dari posisi yang terverifikasi. |

Contoh laporan pemeriksaan yang diusulkan untuk `/doctor` pada Mac:

> OpenCode ditemukan oleh worker. Pembuatan sesi berhasil. Ekspor transcript belum diuji. Hermes bisa membaca room, tetapi pemanggilan OpenCode dari proses Hermes ditolak. Untuk bounty BUNDLE, periksa jalur eksekusi langsung dari Core dan persyaratan bukti sebelum build.

Gunakan anggaran per tahap. Waktu menunggu approval, antrean, dan komputasi dicatat terpisah. Deadline platform tetap berjalan. Sediakan waktu untuk validasi, unggah, dan konfirmasi. Ketika host mengalami tekanan memori, hentikan pengambilan pekerjaan baru dan evaluasi kembali setelah kapasitas pulih. Hindari menyimpulkan penyebab dari RAM total mesin saja.

### Status yang menjawab kebutuhan pengguna

Contoh sintetis berdasarkan pola masalah MK2. Angka katalog dan batch merujuk kelompok berbeda.

| Tampilan | Isi yang diharapkan |
| --- | --- |
| Sistem | Mode semi-auto, worker idle, dispatch dijeda pukul 10.15 WIB, kanal aktif |
| Scout | Snapshot 09.41 WIB, 12 kandidat layak diperiksa, waktu scout berikutnya |
| Batch | 14 dipilih, 1 diterima, 13 terhambat. Tampilkan daftar ID dan alasan masing-masing. |
| Pekerjaan A | Tahap, runner dan model aktual, percobaan, waktu mulai, aktivitas terakhir, deadline, versi, lokasi bukti |
| Langkah berikutnya | Pemeriksaan sesi pukul 10.20 WIB, pemilik tindakan ABONT, pengguna cukup menunggu |
| Perhatian pengguna | Daftar keputusan yang dibutuhkan, dampak tiap pilihan, dan batas waktunya |

`/status` merangkum keadaan. `/jobs` menampilkan pekerjaan lintas tahap. `/queue` menampilkan urutan dan penyebab menunggu. `/workers` menunjukkan proses aktif. `/progress A` menunjukkan posisi terkini. `/history A` menampilkan kronologi. `/diagnose A` menampilkan bukti teknis yang relevan. Nama dan cakupan ini adalah target antarmuka.

### Kendali saat worker sibuk

| Perintah target | Efek | Konfirmasi yang harus terlihat |
| --- | --- | --- |
| `/pause` | Tahan dispatch baru pada workspace. Biarkan langkah aktif mencapai checkpoint. | Pekerjaan aktif, kapan berhenti, dan pengiriman yang sudah dimulai. |
| `/pause A` | Tahan transisi berikutnya untuk A. | Tahap terakhir dan apakah B tetap berjalan. |
| `/pause submit` | Tahan semua pengiriman yang belum dimulai. | Paket yang tertahan dan intent yang masih diperiksa. |
| `/stop` | Matikan jadwal, hentikan pengambilan tugas dan arahkan worker aktif ke titik berhenti aman. | Daftar proses yang belum berhenti dan antrean tersimpan. |
| `/cancel A` | Batalkan pekerjaan lanjutan A. | Status terakhir, artefak tersimpan, pengiriman yang masih harus diverifikasi. |
| `/resume A` | Periksa ulang checkpoint dan lanjutkan A. | Alasan jika belum bisa dilanjutkan. |
| `/resume` | Buka jeda global sesuai policy. Jadwal yang sudah dihapus perlu dibuat ulang. | Tugas yang layak mulai dan yang tetap ditahan. |

Perintah kontrol harus dapat dicatat ketika worker lama berjalan. Gunakan transaksi singkat untuk mengambil tugas, lalu jalankan proses berat di luar kunci penulisan. Sebelum menerapkan hasil dan sebelum send, cek kepemilikan tugas, versi checkpoint, jeda, izin, serta deadline sekali lagi. Tampilkan perbedaan antara “permintaan diterima” dan “jeda sudah berlaku”. Rekonsiliasi pengiriman yang sudah dimulai tetap berjalan.

<a id="pulih"></a>
## 9. Diagnosis dan recovery

```mermaid
flowchart TD
    A[Error atau progres berhenti] --> B[Simpan konteks dan error yang disaring]
    B --> C{Ada kemungkinan sudah terkirim?}
    C -->|Ya| D[Rekonsiliasi intent]
    C -->|Tidak| E[Kelompokkan penyebab dan tingkat kepastian]
    E --> F{Ada tindakan aman dalam budget?}
    F -->|Ya| G[Perbaiki prasyarat atau tunggu]
    G --> H{Pemeriksaan ulang berhasil?}
    H -->|Ya| I[Lanjut dari checkpoint]
    H -->|Belum| J[Catat upaya dan kurangi sisa retry]
    J --> F
    F -->|Tidak| K[Laporkan blocker dan keputusan yang dibutuhkan]
```

Setiap kejadian menyimpan waktu, ID pekerjaan, tahap, nomor percobaan, runner, profil model, kode error, sinyal jika ada, cuplikan stderr yang disaring, aktivitas terakhir, kondisi host, checkpoint terakhir, tindakan pemulihan dan jadwal cek berikutnya. Simpan log diagnostik terbatas di workspace. Saring kredensial, prompt pribadi, dan transkrip mentah dari notifikasi dan Git.

| Gejala | Pemeriksaan dan tindakan |
| --- | --- |
| CLI tidak ditemukan atau akses ditolak | Periksa executable dan izin sebagai user worker. Gunakan profil lain yang sudah diizinkan jika memenuhi kontrak. Jelaskan akses spesifik yang perlu diberikan pemilik. |
| Hermes keluar dengan kode 1 | Ambil pesan asli dan tahap kegagalan. Bedakan konfigurasi, login, provider dan payload. Tunda retry jika prasyarat tetap sama. |
| Kode -15 di proses POSIX | Catat SIGTERM. Cocokkan waktu dengan permintaan stop, supervisor dan timeout. Penyebab pengirim sinyal memerlukan bukti tambahan. |
| Timeout 540 atau 900 detik | Cek heartbeat, koneksi, proses anak, tekanan memori, serta apakah sesi bisa dilanjutkan. Sesuaikan batas hanya jika masih ada progres dan waktu. |
| Verifikasi Python timeout 5 detik | Periksa startup interpreter dan langkah verifikasi yang lambat. Ulangi pemeriksaan yang masih sah untuk versi itu. |
| Sesi berubah atau terputus | Cocokkan ID, riwayat dan asal rekaman. Pulihkan sesi asli atau laporkan bagian bukti yang hilang. |
| Bundle ditolak atau kit berubah | Baca syarat dan bantuan CLI kit yang sedang dipakai, cek format, hash dan bukti. Jika upload mungkin terjadi, cari receipt dahulu. |
| Rate limit provider | Catat waktu reset. Pindah profil hanya jika izin, biaya, akses data dan kontinuitas sesi terpenuhi. |
| Kualitas kurang setelah revisi | Tampilkan syarat yang gagal, perbandingan versi dan batas yang tercapai. Pisahkan kegagalan kualitas dari kegagalan mesin. |
| Waktu tidak cukup | Hitung sisa kerja berdasarkan tahap aktual, waktu uji, upload dan buffer. Sebutkan kebutuhan waktu dan tenggat yang dipakai. |

Contoh balasan yang bisa ditindaklanjuti:

> **A · Executor · percobaan 2/3**  
> Proses Hermes melewati 540 detik. Aktivitas terakhir menunggu respons model. Tekanan memori tinggi tercatat pada waktu yang sama. Penyebab belum terkonfirmasi. Versi 1 tersimpan dan belum ada intent submit. ABONT akan mengecek sesi lagi dalam tiga menit. Kamu cukup menunggu. Buka `/diagnose A` untuk rincian.

Setelah pulih, simpan pola gejala, kondisi environment, solusi yang dicoba, hasil verifikasi dan batas penerapan. Gunakan catatan ini saat kasus serupa muncul. Perubahan policy bersama memerlukan review tersendiri agar workaround satu bounty tidak otomatis berlaku untuk semua pekerjaan.

<a id="implementasi"></a>
## 10. Peta kode untuk review

Tabel ini membandingkan rancangan dengan revisi acuan. Jalur baca yang paling singkat untuk mengikuti satu prompt adalah CLI → chat → engine → dispatcher → adapter → kontrak hasil → penyimpanan.

| Bagian yang dibaca | Sudah ada | Pekerjaan menuju rancangan |
| --- | --- | --- |
| [CLI](../control/cli.py) dan [chat](../control/chat.py) | Parser pola, slash command, pilihan tersimpan, gate per pekerjaan, cycle dan jadwal dasar | Intent bahasa bebas yang tervalidasi, konteks lintas kanal, approval dengan identitas permintaan, target batch dan batas waktu lebih lengkap |
| [Orchestrator](../control/orchestrator/engine.py) dan [transisi](../control/orchestrator/state_machine.py) | Checkpoint, kontrol per room, revisi, validasi versi, intent dan rekonsiliasi | Pisahkan kontrol global dari tugas aktif. Tangani hasil terlambat dan jeda saat worker sibuk. |
| [Dispatcher](../control/orchestrator/dispatcher.py) | Satu command worker dan workspace lock. Stderr proses diarahkan ke DEVNULL. | Pilihan profil per peran, heartbeat, diagnostik tersaring, kunci singkat dan pemeriksaan resource host |
| [Hermes](../control/adapters/hermes.py) | Pemanggilan Hermes dan kontrak eksternal ABONT_SESSION_RUNNER serta ABONT_MAKEFUN_SUBMITTER | Adapter runtime independen, implementasi perekam dan validasi kit aktual, uji kelanjutan sesi per runtime |
| [Telegram](../control/adapters/telegram.py) | Polling privat pemilik, enqueue dan cycle. Poller dapat tertunda saat workspace sibuk. | Antarmuka kanal bersama, Discord, lampiran, notifikasi yang bisa dikirim ulang, status tetap responsif |
| [Agent](../control/agents/README.md), [skill](../control/skills/README.md), [kontrak](../control/contracts/README.md) | Pembagian tugas, prosedur, skema hasil tiap tahap | Nyatakan kemampuan wajib per tugas dan bukti pemeriksaan yang dapat dibandingkan lintas runner. |
| [SQLite](../control/database/store.py) dan [proyeksi room](../control/orchestrator/recovery_manager.py) | State dan event transaksional, file kerja per bounty | Catatan penugasan, identitas lintas kanal, reservasi dan pengiriman notifikasi, riwayat pemulihan |
| [Budget](../control/policies/budget.json) dan [policy](../control/policies/README.md) | Waktu, biaya, percobaan, ambang review dan izin kirim | Profil resource per jenis pekerjaan, kuota lintas jadwal dan aturan fallback model |

**Perbedaan penting saat membaca panduan.** Pada revisi acuan, `/stop` menghapus jadwal chat. `/pause A` bekerja per pekerjaan. Beberapa tampilan seperti `/workers` dan `/status` memakai snapshot serupa. Discord, diagnosis host lengkap, dan pergantian runner otomatis adalah target pengembangan. Keberhasilan fixture lokal membuktikan perpindahan tahap simulasi. Bukti kesiapan integrasi nyata memerlukan pemeriksaan terpisah pada host, akun dan kit tujuan.

### Urutan implementasi yang diusulkan

1. **Kendali dan diagnosis di Mac.** Pertahankan satu worker. Pastikan status, pause, log, resource dan pemulihan checkpoint dapat dipahami saat terjadi kegagalan.
2. **Kontrak runtime dan sesi.** Pisahkan adapter dari peran. Buktikan satu bounty bisa dikerjakan dengan dua pilihan runtime, termasuk revisi dalam sesi asli jika diwajibkan.
3. **Kolaborasi lintas model dan kanal.** Aktifkan profil per peran, intent terstruktur, identitas operator lintas kanal serta perpindahan dari host AI ke layanan mandiri.
4. **Otomatisasi berkala.** Validasi kebijakan pengiriman, kuota, notifikasi, pelaporan dan pemulihan setelah restart. Evaluasi VPS atau paralelisme berdasarkan pengukuran kapasitas.

<a id="uji"></a>
## 11. Skenario penerimaan untuk review desain

Skenario ini menjadi acuan pengujian berikutnya. Setiap hasil perlu dilengkapi ID pekerjaan, jejak event dan artefak yang relevan.

| Skenario | Lulus bila |
| --- | --- |
| Pencarian manual | “Cari yang gratis $1–2” menghasilkan daftar tanpa build. “Garap A sampai submit” hanya memajukan A. |
| Agent utama diganti | Codex memulai A. Claude Code atau Antigravity membaca checkpoint, menyebut versi, izin dan langkah berikutnya tanpa pengguna mengulang brief. |
| Kolaborasi model | Empat peran memakai profil berbeda. Setiap hasil bisa dilacak ke model aktual. Satu profil yang memadai juga bisa menyelesaikan alur. |
| Runner tidak punya akses | OpenCode tersedia di Terminal tetapi gagal dari proses worker. Pemeriksaan menunjukkan perbedaan akses sebelum build. |
| Bounty program dengan bundle | Worker mampu membuat dan menguji program jika runtime dan bukti sesuai, sekalipun jalur lain hanya mendukung teks. |
| Rekaman wajib | ID sesi tersimpan sebelum build. Revisi memakai sesi yang sah. Bukti hilang menghentikan submit dengan alasan spesifik. |
| Approval lintas kanal | Pengguna menerima preview di Telegram dan meminta revisi lewat Discord. Persetujuan lama tidak bisa mengirim versi baru. |
| Dua kanal memicu tugas yang sama | Satu room aktif, satu versi yang disetujui, satu intent dan satu penerimaan terverifikasi. |
| Review dengan leaderboard tertutup | Laporan menggunakan rubrik dan tes aktual. Kekurangan terukur memicu revisi, batas iterasi menghentikan loop. |
| Host kehabisan resource | Tugas baru ditunda. Status tetap bisa dibaca. Laporan menyebut metrik dan langkah pemulihan. |
| Pause ketika worker sibuk | Permintaan tercatat segera. Pengguna melihat checkpoint efektif dan apakah upload sudah dimulai. |
| Restart setelah upload | Core mencari bukti untuk intent lama. Tidak ada pengiriman kedua selama hasil pertama belum diketahui. |
| Batch MK2 | Tampilan serentak menjelaskan 13 pekerjaan terhambat, 1 diterima dan 12 kandidat katalog tanpa mencampur hitungan. |
| Posting X manual | Pengguna menerima karya dan caption, mengembalikan URL, lalu Submitter memeriksa kesesuaian posting dengan versi yang akan dikirim. |
| Jadwal dan kuota | Batas harian WIB, periode 24 jam dan slot pengiriman tertunda tetap konsisten setelah host tidur dan bangun. |
| Pengumuman akhir | Receipt, posisi akhir, status claim dan dana diterima dapat ditelusuri secara terpisah. |

Untuk menilai satu perubahan desain, pilih satu skenario dan ikuti dari pesan pengguna sampai bukti akhirnya. Pada setiap tahap, pengguna harus bisa mengetahui **apa yang sedang terjadi, apa yang akan dilakukan ABONT berikutnya, dan kapan pengguna perlu bertindak**.
