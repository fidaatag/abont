# Blueprint ABONT — satu workspace, banyak agent dan model

**Konsep utama dan spesifikasi arsitektur hybrid · 14 Desember 2026 · revisi 9**

**Ruang lingkup rilis pertama** · ABONT adalah alat pribadi untuk satu pemilik yang mengerjakan bounty MakeFun dari Mac. Satu aplikasi Python memakai SQLite lokal, satu workspace, satu scheduler dan satu worker aktif. Scout, Research, Executor, Reviewer dan Submitter menjalankan peran masing-masing secara bergantian. Model dan runtime dipilih lewat konfigurasi. CLI menjadi pintu masuk lokal dan Telegram menjadi kanal jarak jauh pertama.

**Target 100% hands-off** berlaku untuk bounty yang memenuhi mandat, biaya, deadline, kemampuan runtime dan syarat bukti. Setelah policy ditetapkan, alur normal berjalan dari pencarian sampai receipt terverifikasi dan laporan tanpa keputusan per bounty. Kemenangan, klaim dan dana diterima dicatat terpisah. Bounty yang membutuhkan posting manual masuk jalur bantuan atau dilewati sejak seleksi otomatis. Jika bukti hilang atau akun meragukan, tahan pengiriman. Jika hasil upload belum jelas, cari receipt dengan intent lama.

**Batas pengembangan.** Tambahkan fitur ketika manfaatnya jelas bagi peluang menang, jumlah pekerjaan selesai, pengurangan intervensi, biaya atau pencegahan kegagalan nyata. Tunda Discord, banyak pengguna, worker terdistribusi, platform lain, pemilihan model otomatis dan penemuan kemampuan dinamis. Contoh lintas aplikasi di bawah menggambarkan kemungkinan pengembangan. [Matriks implementasi](#matriks) menentukan prioritas rilis dan membedakan kemampuan yang sudah diuji dari rencana.

> Pagi hari kamu membuka Codex di Mac dan meminta “Carikan bounty gratis yang masih open, reward $1–2.” Kamu memilih A dan meminta preview. Sore hari kamu membuka Discord dari ponsel, membaca hasil review, lalu meminta revisi. Besoknya kamu membuka Claude Code di workspace yang sama dan bertanya “Yang kemarin sudah diterima atau masih menunggu?” Jawabannya harus bisa ditelusuri sampai ke versi karya, izin kirim, dan bukti dari platform.

ABONT menyimpan kelanjutan pekerjaan di workspace. Pengguna bebas memilih aplikasi untuk berbicara, runtime untuk menjalankan agent, model untuk tiap tugas, serta kanal untuk menerima laporan. Satu pekerjaan tetap memiliki satu riwayat keputusan.

Dokumen ini menetapkan **perilaku target**. Contoh konfigurasi, pesan, dan diagram adalah spesifikasi untuk pengembangan. [Peta implementasi](#implementasi) mencatat kemampuan yang ada pada [revisi acuan](https://github.com/fidaatag/abont/tree/e5e48fd358ed1db39433fe70463413598df93575). Untuk praktik, baca [panduan penggunaan](penggunaan.md) dan [perintah CLI](../control/README.md).

[Pelajaran MK1 dan MK2](#pelajaran) · [Arsitektur](#arsitektur) · [Model dan runner](#runner) · [Kanal dan intent](#kanal) · [Mode](#mode) · [Alur kerja](#alur) · [Session dan bundle](#bukti) · [Operasi](#operasi) · [Pemulihan](#pulih) · [Implementasi](#implementasi) · [Skenario penerimaan](#uji)

**Cara memakai blueprint ini.** Untuk memahami produk, baca dua peta di bab 2 dan perjalanan satu pekerjaan di bab 6. Untuk merancang perubahan `control/`, mulai dari [batas modul](#modul), lalu cocokkan dengan [kontrak Core](#core), [kendali saat sibuk](#busy) dan [kasus regresi](#regresi). Jika implementasi acuan berbeda, perilaku target dan syarat penerimaan menjadi pedoman perubahan.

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

ABONT menyediakan tiga cara bekerja yang memakai aturan dan penyimpanan yang sama.

1. **Melalui agent yang sedang kamu gunakan.** Buka workspace dari Codex, Claude Code, Antigravity, OpenCode, Hermes, atau host lain. Integrasi host membaca petunjuk proyek, meminta konteks dari Core, lalu mengirim tindakan terstruktur. Agent yang memiliki alat dan izin sesuai dapat mengambil penugasan sebagai worker.
2. **Melalui layanan mandiri.** Scheduler dan worker berjalan pada host yang dipilih. CLI, Telegram, Discord, atau kanal lain mengirim permintaan ke Core. Proses dapat berjalan setelah aplikasi percakapan ditutup selama host dan layanan tetap aktif.
3. **Hybrid.** Mulai dari agent langsung, serahkan pekerjaan ke layanan, lalu buka hasilnya dari kanal lain. Core mengembalikan ID dan checkpoint yang sama. Peralihan baru selesai setelah layanan menerima tanggung jawab. Jika layanan mati, tampilkan “tersimpan, menunggu pelaksana”. Menutup aplikasi saat itu dapat menghentikan progres.

### 2.1 Peta sistem dari sudut pengguna

Panah menunjukkan komponen yang dipakai. Satu instalasi cukup memiliki satu jalur masuk dan satu runtime yang memenuhi kebutuhan. Cabang lain menunjukkan pilihan integrasi.

```mermaid
flowchart TD
    U[Pengguna] --> H[Conversation host]
    U --> C[Adapter kanal]
    H --> A[ABONT Core]
    C --> A
    A --> O[Orchestrator]
    A --> P[Policy dan approval]
    A --> S[(State dan event)]
    O --> F[Peran agent dan skill]
    O --> R[Runtime registry]
    O --> E[Sesi dan bukti]
    O --> T[Adapter platform]
    R --> OC[OpenCode]
    R --> HE[Hermes]
    R --> CC[Codex atau Claude Code]
    R --> X[Runtime lain]
    T --> M[MakeFun]
    T --> Y[Platform lain]
```

Telegram dan Discord mengangkut pesan. OpenCode atau Hermes menjalankan tugas. MakeFun menyediakan peluang dan menerima karya. Mengganti salah satu pilihan hanya mengubah integrasi terkait. Scheduler bertindak atas mandat tersimpan dan masuk lewat operasi Core yang sama. Balasan berasal dari event yang sudah tersimpan, melalui adapter kanal pilihan operator.

### 2.2 Peta eksekusi dari sudut Orchestrator

Diagram kedua memperbesar bagian di dalam Core. Jalur langsung dari pengguna ke Orchestrator selalu melewati pemeriksaan Core pada diagram pertama. Registry menyediakan pilihan. Capability Manager memeriksa apakah pilihan itu layak sekarang. Worker Manager mengawasi proses yang benar-benar dijalankan.

```mermaid
flowchart TD
    I[Host AI, CLI, Telegram atau Discord] --> C[Core memvalidasi permintaan]
    C --> O[ABONT Orchestrator]
    O --> P[Policy, approval dan state]
    O --> K[Capability Manager]
    K --> R[Runtime registry]
    K -->|Hasil pemeriksaan| O
    O -->|Penugasan dengan profil layak| W[Worker Manager]
    W --> A[Runner Adapter]
    A --> X[Codex atau Claude Code]
    A --> Y[Hermes atau OpenCode]
    A --> Z[Runner lain]
    W --> E[Session dan Evidence Manager]
    E --> B[Bundle Validator]
    B -->|Laporan validasi| G{Core mengizinkan kirim?}
    P --> G
    G -->|Ya, setelah reservasi| S[Submission Adapter]
    G -->|Belum| H[Tahan dan jelaskan alasan]
    S --> M[MakeFun]
```

Runner mengembalikan hasil dan bukti melalui Worker Manager. Orchestrator memeriksa hasil tiap tahap sebelum menugaskan tahap berikutnya. Untuk bounty tanpa bundle, pengelola bukti mencatat dasar pengecualian dan tetap memeriksa manifest karya serta tes. Validator hanya menghasilkan laporan. Hak memanggil `send` tetap memerlukan keputusan Core setelah Review dan pemeriksaan akhir.

### 2.3 Siapa berwenang melakukan apa?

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

<a id="core"></a>
### 2.4 Kontrak Core untuk semua pintu masuk

Nama operasi di bawah menjelaskan tanggung jawab. Implementasi lokal dapat memanggil fungsi Python melalui CLI. Layanan jangka panjang dapat membungkus fungsi yang sama. Pemakaian langsung tidak mengharuskan server web atau bot.

| Operasi target | Input minimum | Hasil dan batas |
| --- | --- | --- |
| `context` | Workspace, identitas terverifikasi, referensi pekerjaan atau daftar | ID stabil, versi, mandat, checkpoint, bukti yang boleh dibaca, hambatan, tindakan berikutnya. Membaca konteks tidak mengambil slot. |
| `request` | ID pesan, sumber, maksud, target, batas tindakan | Kembalikan hasil sebelumnya untuk duplikat, atau simpan keputusan, mandat dan event bersama. Tolak pemakaian ID sama dengan isi berbeda. |
| `claim_assignment` | Identitas pelaksana, kemampuan teruji, versi checkpoint | Orchestrator memilih tugas layak. Core memberikan satu ID penugasan dengan masa berlaku dan batas akses. |
| `heartbeat` | ID penugasan, pelaksana, aktivitas, waktu kemajuan terakhir | Perbarui tanda hidup, kembalikan sinyal kontrol. Tanda hidup sendiri tidak membuktikan progres. |
| `complete` | ID penugasan, versi asal, hasil, biaya dan manifest | Validasi, simpan hasil dan event satu kali, lepaskan slot. Hasil terlambat disimpan terpisah untuk pemeriksaan. |
| `decide` | ID approval, keputusan, operator, versi dan hash terkait | Konsumsi keputusan sekali, catat alasan, tutup tombol lama di semua kanal. |
| `control` | Cakupan, tindakan, ID permintaan | Catat perubahan kendali dan laporkan waktu diminta serta waktu efektif. |
| `inspect` | Cakupan, posisi event terakhir, hak baca | Tampilkan snapshot dan perubahan setelah posisi tersebut tanpa menjalankan worker. |

**Aturan tetap.** Hanya Core yang mengesahkan perubahan state. Orchestrator menentukan langkah menurut aturan workflow. Worker mendapat ruang kerja terbatas untuk satu tugas. Model dapat mengusulkan tindakan tetapi tidak dapat memperluas izin. Isi brief, komentar pesaing, keluaran tools dan teks di dalam artefak diperlakukan sebagai data eksternal. Rahasia platform hanya diberikan kepada adapter yang membutuhkan.

### 2.5 Apa yang ikut berpindah saat host diganti?

Misalkan Codex membuka pekerjaan `job-42`. Saat Claude Code membaca konteks keesokan hari, Core harus bisa menjawab seperti berikut meski riwayat chat Codex tidak tersedia.

> **Garden Page · job-42 · checkpoint 18**  
> Versi 2 lolos review. Mandat berhenti di preview. Bukti tes dan rekaman tersedia. Persetujuan `ap-9` masih terbuka. Belum ada pengiriman. Kamu bisa meminta revisi atau mengizinkan versi 2.

Host baru memakai ringkasan tersebut dan hanya mengambil artefak yang dibutuhkan. Jika Executor masih aktif, host baru dapat memantau atau meminta jeda. Pengambilalihan tugas menunggu penugasan lama selesai atau dipulihkan. Mengganti host percakapan tidak memindahkan sesi runtime yang diwajibkan oleh kit.

Jika yang dipindahkan adalah **mesin pemilik workspace**, hentikan pengambilan tugas di mesin asal, simpan snapshot SQLite yang konsisten beserta manifest artefak, lalu periksa salinan di mesin tujuan. Nonaktifkan penulis lama sebelum mengaktifkan penulis baru. Uji izin, sesi dan akses akun dari proses baru. Rekonsiliasi upload tertunda terlebih dahulu. Bila sesi wajib hanya tersedia di Mac, tandai tugas terkait menunggu Mac. Untuk kembali ke mesin asal, gunakan state terbaru dan pastikan hanya satu penulis aktif.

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

### Implementasi fase 3

[Konfigurasi JSON](../control/adapters/README.md#model-per-peran) memilih satu profil tetap untuk setiap peran AI. Profil aktif mengisi peran yang tidak dipetakan. Recorder mengikuti Executor dan transport mengikuti kit aktif. `/context` membedakan permintaan, laporan adapter dan identitas yang belum diketahui. Pergantian otomatis, pemilihan berbasis kuota dan daftar preferensi YAML di bawah tetap berupa rancangan.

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

### Pemeriksaan kemampuan dan pemilihan alternatif

| Komponen | Keputusan yang dihasilkan | Bukti yang disimpan |
| --- | --- | --- |
| Registry | Profil apa yang terdaftar dan diizinkan untuk peran ini? | ID profil, adapter, provider, alias model dan versi konfigurasi |
| Capability Manager | Mampukah proses worker menjalankan seluruh tahap yang dibutuhkan? | Hasil uji per kemampuan, lingkungan, waktu, versi alat dan batas validitas |
| Pemilih profil | Profil mana yang memenuhi syarat wajib dengan anggaran tersisa? | Profil terpilih, alternatif gugur beserta alasan, estimasi waktu dan biaya |
| Worker Manager | Adakah slot, ruang disk dan kapasitas untuk memulai? | ID penugasan, proses, aktivitas, konsumsi resource dan status akhir |
| Runner Adapter | Apa yang benar-benar berjalan? | Model aktual jika provider melaporkannya, ID sesi, hasil, pemakaian dan diagnosis |

Gunakan tiga nilai pemeriksaan, yaitu **lulus**, **gagal**, dan **belum diketahui**. Kemampuan wajib yang belum diketahui perlu diuji sebelum tugas diterima. Ulangi pemeriksaan setelah perubahan akun, versi CLI, kit, izin atau konfigurasi. Jika identitas model aktual tidak tersedia, laporkan profil yang diminta dan tandai model aktual belum terverifikasi. Biaya yang tidak diketahui tidak boleh diasumsikan nol.

**Contoh keputusan untuk video sepuluh detik.** Research memerlukan render, pemeriksaan durasi dan audio, ekspor transcript, serta posting manual. Profil pertama bisa merender tetapi tidak bisa mengekspor sesi. Profil kedua mampu melakukan keduanya namun memori sedang tidak cukup. Tunda sampai kapasitas tersedia jika tenggat masih memungkinkan. Jika mandat melarang tindakan manual, keluarkan kandidat dari pemilihan otomatis. Alasan tetap dapat dilihat di daftar.

**Saat provider gagal di tengah revisi**, simpan hasil terakhir, pemakaian aktual dan status sesi. Periksa apakah alternatif diizinkan menerima data, memenuhi sisa anggaran, dapat membuka sesi sah dan menghasilkan bukti yang diterima. Jika seluruh syarat terpenuhi, catat pergantian profil dan lanjutkan dari checkpoint. Jika tidak, tampilkan waktu reset atau tindakan yang diperlukan. Penggantian model tidak menghapus pemakaian, batas revisi atau keputusan sebelumnya.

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

### Aturan interpretasi yang mengikat implementasi

Core membedakan **maksud pengguna** (`request`), **cakupan kerja yang disetujui** (`mandate`) dan **niat pengiriman satu paket** (`submission_intent`). Satu pencarian cukup memiliki request. Satu request untuk A dan C menghasilkan dua mandat dengan batas masing-masing. Intent pengiriman baru dibuat ketika paket tertentu siap dikirim.

1. Adapter memverifikasi asal pesan dan memetakan operator. Core membuat kunci unik dari workspace, kanal, akun integrasi dan ID pesan eksternal. CLI membuat ID permintaan yang bisa dipakai lagi saat koneksi terputus.
2. Simpan daftar kandidat dengan ID snapshot, waktu dan urutan. Huruf A hanya berlaku di daftar asal. Jika daftar berganti, gunakan referensi balasan atau ID tetap. Tampilkan pilihan saat target ambigu.
3. Tafsirkan kata kerja, larangan, batas biaya, waktu, jumlah dan titik berhenti. Normalisasi angka dalam bahasa yang didukung. Jika batas penting gagal dibaca, tahan tindakan terkait dan sebutkan bagian yang perlu diperjelas.
4. Hitung izin efektif dari hak operator, policy workspace, mandat aktif, aturan platform dan persetujuan yang masih berlaku. Terapkan batas paling ketat. Pesan baru yang memperluas mandat harus menyebut target dan efeknya dengan jelas.
5. Simpan maksud tervalidasi, versi policy, hasil keputusan dan event dalam transaksi singkat. Balasan menyebut ID, apa yang akan dilakukan, batas berhenti serta syarat meneruskan. Saat tidak ada perubahan, sebutkan alasannya.

| Masukan | Interpretasi yang harus tersimpan | Efek yang dilarang |
| --- | --- | --- |
| “Cari bounty gratis, jangan garap dulu” di Auto | Hanya katalog, biaya masuk nol | Membuat room kerja, build, review atau submit |
| “Analisis A dulu” | Berhenti pada rekomendasi. Catatan plan internal boleh tersedia. | Menjalankan Executor |
| “Garap A sampai preview, maksimal dua revisi” | `stop_at=preview`, `max_revisions=2`, `allow_submit=false` | Mengabaikan kata “dua” atau mengirim setelah lolos |
| “Garap A” tanpa mandat kirim yang berlaku | Preview | Menyimpulkan izin kirim hanya dari mode Auto |
| “A boleh submit, C preview saja” | Dua mandat terpisah untuk ID yang dikonfirmasi | Mewariskan izin A ke C |
| “Scout tiap 2 jam selama 24 jam” | Jadwal pencarian dengan interval dan akhir eksplisit | Mengubah pencarian menjadi mandat build |
| “Lanjut yang tadi” dengan dua target masuk akal | Minta pengguna memilih judul atau ID | Memilih berdasarkan daftar terbaru secara diam-diam |

### Persetujuan yang dapat ditelusuri

Approval menyimpan ID, ruang lingkup keputusan, operator yang berwenang, pekerjaan, versi objek, hash objek, waktu dibuat, waktu kedaluwarsa dan keputusan akhir. Approval pilihan mengikat snapshot kandidat. Approval plan mengikat strategi dan biaya. Approval pengiriman mengikat versi karya, hash manifest, review, akun serta tujuan. Jika paket baru mengubah isi yang disetujui, buka permintaan baru.

Pada Semi-auto, pengguna boleh menyetujui pilihan sambil tetap meminta preview sebelum pengiriman. Pada Auto, Core mencatat mandat atau policy yang menggantikan persetujuan manual untuk langkah tertentu. Uji kembali seluruh batas saat akan menjalankan tindakan. Jika pengguna meminta revisi dari kanal lain, tutup approval lama sebelum membuat versi baru. Dua keputusan yang datang bersamaan diperiksa terhadap versi yang sama. Hanya transaksi pertama yang sah diterapkan. Balasan kedua menunjukkan keputusan yang sudah tersimpan.

### Pindah kanal tanpa kehilangan konteks

**Cakupan fase 4.** [CLI dan Telegram privat](../control/adapters/README.md#keputusan-dan-notifikasi) memakai perintah teks, satu pemilik dan satu workspace. Approval Telegram memerlukan ID dari Core. Antrean SQLite memisahkan pengiriman notifikasi dari pekerjaan. Lokasi preview masih lokal. Tombol, Discord, lampiran dan pemantauan host dari luar tetap berupa rancangan.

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
    D --> K{Mandat mencakup build?}
    K -->|Ya| E{Approval plan atau build?}
    K -->|Tidak| L[Tampilkan analisis atau plan]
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

Untuk batch “A sampai submit, C tunggu preview”, simpan dua mandat. A boleh dikirim sesuai izinnya. C berhenti setelah lolos review. Menunggu pengguna pada C membebaskan slot worker untuk pekerjaan lain. Bounty yang sama dari pencarian berikutnya tetap menunjuk riwayat yang sama.

```mermaid
flowchart TD
    S[Jadwal tiba] --> T{Periode masih berlaku?}
    T -->|Tidak| F[Rekap dan akhiri jadwal]
    T -->|Ya| Q{Target atau kuota tercapai?}
    Q -->|Target selesai| F
    Q -->|Kuota harian habis| W[Tunggu reset atau akhir periode]
    Q -->|Masih tersedia| C[Scout dan cek duplikasi]
    C --> L{Mandat mencakup kerja?}
    L -->|Hanya cari| N
    L -->|Ya| D{Ada kandidat layak?}
    D -->|Ya| E[Reservasi slot dan jalankan workflow]
    E --> V[Perbarui hitungan dari bukti]
    V --> T
    D -->|Tidak| N[Tunggu jadwal berikutnya]
    N --> S
    W --> S
```

Batas harian mengikuti zona yang benar-benar dipilih. Batas total 24 jam tetap dihitung melintasi tengah malam. Pengiriman yang belum pasti menahan slot sampai hasilnya diketahui. Jika dua dari tiga target tercapai, laporkan 2/3 dengan alasan sisanya.

**Implementasi fase 5.** [Satu jadwal](../control/README.md#operasi-berkala) menggunakan kuota harian WIB per workspace dan mode, batas per periode dan target receipt unik. Kiriman yang tidak pasti tetap menahan slot. [Pemantauan](../control/orchestrator/outcomes.py) memerlukan interval eksplisit dan kit yang mendukung lookup untuk live. Klaim dan pembayaran dicatat manual berdasarkan bukti. Pengawas host, validasi sumber provider dan operasi selama 24 jam menunggu fase 6.

### Tiga batas yang harus dihitung terpisah

| Batas | Contoh | Cara menghitung |
| --- | --- | --- |
| Target pekerjaan | Satu submission terverifikasi | Hitung receipt yang cocok dan unik dalam mandat. Jika A gugur sebelum upload, pilih C bila pemilihan otomatis diizinkan. Jika A belum pasti, tahan penggantinya untuk slot itu. |
| Kuota harian | Maksimal lima pengiriman per hari WIB | Gunakan tanggal lokal zona kebijakan dan waktu mulai kirim. Semua jadwal dalam cakupan akun yang sama memakai catatan bersama. |
| Batas periode | Maksimal lima selama 24 jam sejak mulai | Simpan awal dan akhir absolut. Tengah malam tidak menghapus pemakaian periode. Jendela bergulir hanya berlaku bila diminta secara eksplisit. |

**Contoh perhitungan.** Jadwal berjalan Senin 20.00 sampai Selasa 20.00 WIB dengan batas tiga per hari dan empat selama periode. Senin sudah ada dua receipt dan satu upload belum pasti. Senin tidak ada slot bebas. Selasa 00.05, upload tertunda tetap menahan satu slot. Batas periode menyisakan satu kesempatan tambahan. Ketika receipt tertunda ditemukan, ubah reservasi yang sama menjadi terkonfirmasi tanpa menghitung ulang kiriman tersebut sebagai kiriman Selasa.

Saat memilih kandidat, reservasi kapasitas kerja dapat dilepas jika kandidat gugur sebelum send. Tepat sebelum memulai pengiriman, Core memeriksa semua batas bersama dan mengikat reservasi kuota ke intent dalam transaksi yang sama. Slot pengiriman yang belum pasti tetap tertahan setelah restart. Bukti gagal definitif diproses menurut aturan kuota platform. Simpan alasan tiap pelepasan.

**Scheduler setelah host bangun.** Baca jadwal aktif, akhir periode, waktu terakhir, kuota, upload tertunda dan tenggat. Gabungkan putaran pencarian yang terlewat menjadi satu pemeriksaan terbaru selama mandat masih berlaku. Jangan mengejar semua putaran sekaligus. Saat periode berakhir, hentikan pekerjaan baru dan tahan pengiriman yang izinnya telah habis. Lanjutkan pencarian receipt lama. Laporan terjadwal memakai zona dan ID periode sendiri agar pengulangan notifikasi tidak mengulang pekerjaan.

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
        O->>W: Submitter memanggil adapter yang diizinkan
        W-->>O: Receipt atau status belum pasti
        O->>D: Simpan hasil untuk rekonsiliasi
    end
```

Pada setiap giliran, profil runner boleh berbeda sesuai aturan sesi. Worker menyerahkan hasilnya ke Core. Core memeriksa struktur, ID bounty, nomor percobaan, versi, biaya, dan bukti. SQLite menyimpan checkpoint dan event. Room menyimpan karya, bukti, serta salinan berkas yang bisa dibaca manusia. Jika proyeksi JSON hilang, buat ulang dari state. Jika rekaman asli hilang, laporkan kehilangan tersebut.

### Kontrak perpindahan tahap

Pisahkan tahap pekerjaan, keadaan pelaksana dan alasan menunggu. Contohnya, A dapat berada di tahap Review, tanpa worker aktif, sambil menunggu kuota model sampai 18.00. Ketiga informasi tersebut harus terlihat bersamaan.

| Checkpoint atau kondisi | Langkah yang diizinkan | Syarat beralih atau berhenti |
| --- | --- | --- |
| Daftar Scout | Filter, pilih atau akhiri | Belum ada pekerjaan aktif. Simpan snapshot untuk referensi. |
| `DISCOVERED` | Verifikasi kandidat terpilih | Persetujuan pilihan bila diminta, data open, sumber dan biaya konsisten. Tolak kandidat yang tidak memenuhi mandat. |
| `RESEARCHING` | Baca syarat, pesaing, kit dan kemampuan | Hentikan di analisis jika diminta. Simpan keputusan kelayakan dan sumber tiap syarat. |
| `PLANNED` | Tetapkan plan, estimasi dan jalur bukti | Periksa gate plan dan izin build secara terpisah. Pastikan sesi yang diwajibkan sudah aktif. |
| `EXECUTING` | Buat versi dan uji | Simpan artefak terisolasi, manifest dan bukti. Kegagalan proses diperiksa sebelum mengulang. |
| `REVIEWING` | Nilai versi spesifik | Lolos menuju `APPROVED`, temuan menuju `REVISION_REQUIRED`, syarat tak dapat dinilai menuju `BLOCKED`. |
| `REVISION_REQUIRED` | Kembali ke Executor dengan temuan | Cek waktu, biaya, cakupan sesi dan sisa revisi. Simpan alasan jika loop berakhir. |
| `APPROVED` | Tampilkan preview, tunggu posting atau periksa izin | Status ini menyatakan kualitas lolos. Otorisasi pengiriman diperiksa tersendiri. |
| `SUBMITTING` | Periksa intent dan reservasi | Selama send belum dimulai, jeda dan pembatalan masih bisa menahannya. |
| `RECONCILING` | Cari hasil dari intent yang sudah ditandai mulai | Hanya proses yang memenangkan reservasi awal boleh memulai send. Pemulihan hanya melakukan lookup. |
| `SUBMITTED` → `AWAITING_RESULT` | Simpan receipt dan pantau hasil | Receipt yang cocok menyelesaikan target kirim. Penilaian kompetisi masih terbuka. |
| `COMPLETED` | Catat hasil bersumber dan tindak lanjut | Kewajiban klaim, sengketa atau pembayaran dapat tetap terbuka setelah kompetisi selesai. |

Untuk `WAITING_HUMAN` dan `BLOCKED`, simpan tahap kembali, alasan, prasyarat, pihak yang bisa menyelesaikan dan waktu cek berikutnya. Lepaskan slot worker. Untuk `REJECTED`, `EXPIRED` atau `FAILED`, catat hasil akhir upaya dan alasan. Jangan menutup upload yang belum pasti hanya karena tenggat lomba lewat.

**Bedakan empat nomor.** Versi checkpoint mengurutkan keputusan Core. Nomor penugasan membedakan pelaksana. Nomor retry menghitung pemulihan teknis. Versi karya berubah saat ada kandidat baru yang dinilai. Dua revisi berarti satu build awal dan paling banyak dua perubahan karya. Percobaan membaca receipt tidak menggunakan jatah revisi.

### Contoh serah terima yang bisa diuji

| Pengirim → penerima melalui Core | Isi minimum untuk pekerjaan Garden Page |
| --- | --- |
| Scout → Research | ID platform, URL aturan, snapshot, tenggat, status pendaftaran, biaya, hadiah dan bagian yang belum diketahui |
| Research → Executor | `REQ-04` dari brief, tombol daftar dapat dipakai pada lebar 360 px, metode tes, estimasi, batas dua revisi dan sesi wajib |
| Executor → Review | Versi 1, hash manifest, hasil tes, screenshot 360 px, ID sesi dan bagian yang belum diuji |
| Review → Executor | `REQ-04` gagal, langkah reproduksi, gambar menutupi tombol, hasil yang diharapkan dan tes regresi |
| Review → Submitter | Versi 2, hash karya dan review, hasil tes ulang, cakupan pembanding dan keputusan lolos |
| Submitter → Core | Akun tujuan, identitas paket, ID intent, status penerimaan, receipt atau alasan belum pasti |

Jika revisi berikutnya menurunkan kualitas, Core boleh menawarkan versi terdahulu yang masih lengkap. Periksa ulang aturan, hash, sesi, hasil tes dan izin untuk versi yang dipilih. Pertahankan seluruh riwayat. Persetujuan untuk versi yang lebih baru tidak otomatis berlaku pada versi lama.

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

### Kontrak adapter platform dan bukti pengiriman

| Operasi | Tanggung jawab adapter | Keputusan Core |
| --- | --- | --- |
| `discover`, `requirements`, `leaderboard` | Kembalikan ID platform, sumber, waktu baca dan keterbatasan akses | Simpan snapshot. Bedakan data tertutup, kosong dan gagal diambil. |
| `preflight` | Baca akun efektif, aturan terbaru, format kit, kelayakan paket dan batas waktu tanpa mengunggah | Cocokkan dengan mandat, approval, manifest, tujuan, kuota dan jeda. |
| `send` | Kirim paket yang ditetapkan lewat kredensial akun tujuan. Gunakan kunci idempotensi bila tersedia. | Catat awal pengiriman sebelum memanggil adapter. Hanya satu pemilik reservasi boleh memanggilnya. |
| `reconcile` | Baca riwayat platform untuk intent lama tanpa mengunggah | Cocokkan bukti atau tahan untuk pemeriksaan berikutnya. |
| `results` | Ambil pengumuman, posisi, nominal, tenggat dan sumber | Catat hasil, kewajiban, status claim dan dana masuk secara terpisah. |

**Bukti minimum sesi.** Catat ID sesi dan induk bila diwajibkan, profil aktual, versi tool, waktu pembukaan, tahap yang tercakup, referensi ekspor, hash dan hasil validasi terhadap versi kit. Untuk setiap persyaratan, catat bukti pemenuhannya atau alasan belum terpenuhi. Kehadiran sebuah file transcript saja belum membuktikan seluruh proses terekam.

**Identitas paket.** Bekukan manifest berisi path relatif, ukuran dan hash setiap file karya serta bukti. Simpan hash manifest, review, paket akhir, tautan posting yang diperiksa dan laporan validasi. Gunakan paket yang sama saat send. Jika isinya berubah, hentikan send dan ulangi pemeriksaan yang terpengaruh. Hubungkan intent ke platform, akun, bounty, pekerjaan, versi, request, dasar izin dan identitas paket.

| Titik putus | Tindakan setelah restart |
| --- | --- |
| Intent tersimpan, tanda mulai belum ada | Periksa ulang semua syarat dan kendali sebelum mencoba mengambil reservasi. |
| Tanda mulai tersimpan, belum jelas apakah proses sempat mengirim | Cari receipt dari akun tujuan. Simpan status belum pasti walaupun proses mungkin berhenti sebelum panggilan jaringan. |
| Platform merespons, penyimpanan receipt gagal | Cari ulang hasil untuk intent yang sama. Cocokkan ID eksternal dan bukti lokal. |
| Receipt tidak memuat hash lokal | Gunakan rantai bukti dari permintaan, ID entri dan riwayat akun. Bila dua entri masih mungkin cocok, minta verifikasi. Jangan mengarang field dari platform. |
| Receipt cocok, balasan Telegram gagal | Ulangi notifikasi dari event tersimpan. Pekerjaan tetap menunggu hasil kompetisi. |

Tujuan pemulihan adalah menghindari pengiriman ganda. Tanpa dukungan idempotensi atau bukti yang cukup dari platform, Core dapat menghadapi hasil yang belum bisa dipastikan. Setelah batas pemeriksaan otomatis tercapai, tampilkan intent, bukti terakhir dan tindakan verifikasi yang diperlukan. Pengiriman baru memerlukan kepastian bahwa kiriman lama gagal, aturan platform mengizinkan dan mandat masih berlaku.

**Setelah menang.** Simpan pengumuman dan nominal per mata uang. Tandai apakah perlu tindakan manusia, tujuan pembayaran, tenggat dan bukti claim. Izin submit tidak memberi hak menerima perjanjian, menandatangani transaksi atau mengubah tujuan pembayaran. Tandai dana diterima hanya berdasarkan bukti penerimaan. Sebelum pembersihan room, periksa kewajiban terbuka dan uji pemulihan arsip.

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

<a id="busy"></a>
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

### Saat pause bertepatan dengan hasil worker

```mermaid
sequenceDiagram
    participant U as Operator
    participant C as Core
    participant D as SQLite
    participant W as Worker
    C->>D: Reservasi tugas dan versi input
    C->>W: Jalankan tugas di luar transaksi
    W-->>C: Heartbeat dan progres
    U->>C: /status
    C-->>U: Executor aktif dan checkpoint terakhir
    U->>C: /pause A
    C->>D: Simpan permintaan jeda
    C-->>U: Jeda tercatat, proses masih aktif
    W->>C: Hasil tugas dan manifest
    C->>D: Periksa kepemilikan dan simpan hasil sah
    C->>D: Terapkan jeda tanpa dispatch berikutnya
    C-->>U: Jeda efektif, versi tersimpan
```

**Pengambilan tugas.** Dalam transaksi singkat, cek jeda, slot, versi input dan kepemilikan, lalu simpan penugasan beserta masa berlaku. Lepaskan kunci sebelum memanggil model, browser, encoder atau jaringan. Status membaca snapshot terakhir dan menampilkan umur data. Penulisan heartbeat tidak mengubah versi input karya.

**Penerapan hasil.** Periksa ID penugasan, pemilik, versi input, biaya dan manifest. Pisahkan perubahan kendali dari perubahan isi brief. Pause tetap mengizinkan penyimpanan hasil valid pada checkpoint tanpa memulai tahap baru. Jika instruksi baru mengubah brief atau tugas sudah dialihkan, simpan hasil lama terpisah dan catat biayanya sekali. Hasil lama tidak boleh mengganti versi aktif.

**Worker kehilangan kontak.** Setelah masa berlaku habis, periksa proses anak, direktori kerja, sesi dan kemungkinan efek eksternal. Jangan menugaskan ulang ke folder yang masih ditulis. Isolasi keluaran tiap penugasan. Jika upload mungkin dimulai, pilih rekonsiliasi. Jika proses lama sudah berhenti dan checkpoint aman, buat ID penugasan baru.

**Urutan kendali.** Transaksi yang lebih dahulu tersimpan menentukan apakah send sudah dimulai. Jeda lebih dahulu menahan send. Reservasi mulai lebih dahulu membuat pengiriman masuk daftar yang wajib diperiksa. `/resume A` tidak membuka jeda global. `/resume submit` hanya melepas tahan kirim. `/resume` tidak menghidupkan kembali jadwal yang dimatikan oleh `/stop`. Setelah restart, baca semua kendali persisten sebelum memilih pekerjaan.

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
## 10. Peta perubahan `control/` dan rencana implementasi

Tabel historis ini membandingkan rancangan dengan e5e48fd, sebelum fase 0 dan 1. Untuk kondisi terkini lihat [matriks](#matriks). Jalur baca yang paling singkat untuk mengikuti satu prompt adalah CLI → chat → engine → dispatcher → adapter → kontrak hasil → penyimpanan.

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

<a id="modul"></a>
### 10.1 Batas modul untuk refactor

**Keputusan desain** mencakup otoritas Core, kontrak lintas adapter, penyimpanan persisten dan invarian pengiriman. Nama file, tabel dan pembagian paket berikut adalah **usulan implementasi**. Gabungkan file kecil jika tanggung jawab tetap jelas. Seluruh jalur relatif terhadap `control/`. Hindari membuat dua pengelola state yang bersaing selama migrasi.

| Tujuan modul | Isi yang disarankan | Perubahan dari implementasi acuan |
| --- | --- | --- |
| `core/` | `service.py`, `context.py`, `commands.py`, `permissions.py`, `approvals.py`, `assignments.py`, `events.py` | Satukan validasi, operasi tulis dan konteks. CLI, bot, host langsung dan scheduler memanggil layanan yang sama. |
| `interaction/` | `intent.py`, `resolver.py`, `validation.py`, `commands.py`, `conversation.py`, `responses.py` | Pecah parser, referensi daftar, interpretasi, klarifikasi dan format balasan dari `chat.py`. Pertahankan jalur eksplisit saat AI tidak tersedia. |
| `orchestrator/` | Engine, FSM, scheduler, dispatcher, retry dan recovery | Pertahankan transisi yang valid. Pisahkan pemilihan langkah dari pengawasan proses dan keputusan izin. |
| `agents/`, `skills/` | Lima peran, kontrak worker, prosedur tiap tindakan | Nyatakan input, kemampuan, alat, bukti, hasil, kondisi berhenti dan tindakan terlarang per tugas. |
| `runtimes/` | `base.py`, `registry.py`, `profiles.py`, `capabilities.py`, `router.py` dan adapter runtime | Pindahkan pemanggilan model dari adapter gabungan. Dukung satu profil, banyak profil, CLI generik dan fallback terukur. |
| `sessions/` | `manager.py`, `recorder.py`, `recovery.py`, `evidence.py`, `bundler.py`, `validator.py` | Pisahkan pengelolaan bukti dari Hermes. Runtime menyediakan operasi sesi. Platform menyediakan aturan kit. |
| `adapters/channels/` | Terminal, Telegram, Discord dan antarmuka bersama | Verifikasi identitas, pesan, tombol, lampiran dan pengiriman balasan. Tidak memilih tahap workflow. |
| `adapters/platforms/makefun/` | Discovery, requirements, leaderboard, submission, reconciliation, results | Pisahkan format dan akses MakeFun dari logika umum. Penambahan platform cukup memenuhi kontrak yang didukung. |
| `adapters/testing/` | Fixture, kegagalan sintetis, waktu dan respons terkontrol | Isolasi bukti latihan dari akun nyata. Jalur nyata tidak boleh diam-diam kembali ke fixture. |
| `database/`, `contracts/`, `policies/` | Migrasi, transaksi, skema dan kebijakan berversi | Pindahkan kuota dan keputusan bersama dari parser ke operasi Core yang teruji. |
| `services/`, `diagnostics/` | Proses latar, pengawas worker, pengiriman notifikasi, pemeriksaan host dan penyaringan log | Pisahkan siklus worker, polling kanal dan diagnosis agar kendali tetap tersedia. |
| `cli.py`, `tests/` | Penerjemah argumen dan pengujian kontrak | Pertahankan pintu masuk lama selama migrasi. Uji perilaku yang sama melalui CLI dan adapter. |

### 10.2 Model data dan sumber kebenaran

SQLite pada host pemilik menyimpan keputusan. Room menyimpan byte karya dan bukti. File JSON yang diturunkan dari SQLite dapat dibuat ulang. Karya dan rekaman asli memerlukan salinan terverifikasi. Satu transaksi mencatat perubahan state, event dan notifikasi yang perlu dikirim. Pengiriman notifikasi berjalan setelah transaksi selesai.

| Kelompok data logis | Kunci, hubungan dan aturan |
| --- | --- |
| `workspaces`, `operators`, `channel_identities` | Pemilik workspace, host aktif, hak dan identitas kanal terverifikasi. Nama tampilan tidak cukup. |
| `requests`, `catalog_snapshots`, `mandates` | ID pesan unik per sumber, isi ternormalisasi, urutan daftar, batas per target dan versi policy. |
| `rooms`, `events` | ID pekerjaan stabil. Cegah dua pekerjaan aktif untuk workspace, platform, akun dan bounty yang sama. Event berurutan memuat aktor, sumber, alasan dan versi. |
| `assignments`, `worker_runs` | Pemilik tugas, masa berlaku, checkpoint asal, retry, profil, proses, heartbeat, biaya dan hasil. Satu pemilik aktif per tugas. |
| `sessions`, `artifacts`, `reviews` | Hubungan sesi induk, cakupan, versi karya, hash, tes dan review yang menilai versi tersebut. |
| `approvals` | Objek, cakupan, operator, versi, kedaluwarsa, alasan dan keputusan tunggal lintas kanal. |
| `schedules`, `quota_reservations` | Zona, awal, akhir, putaran, cakupan kuota, intent dan alasan perubahan slot. |
| `submissions`, `receipts` | Intent unik, waktu mulai, identitas akun dan paket, upaya lookup, ID penerimaan eksternal dan bukti kecocokan. |
| `notifications` | Event, tujuan, status, waktu coba berikutnya dan ID balasan. Kegagalan pengiriman tidak mengulang tindakan asal. |
| `outcomes`, `claims`, `payments` | Sumber pengumuman, nominal, mata uang, kewajiban, bukti klaim dan dana aktual. |

**Urutan penyimpanan artefak.** Worker menulis ke ruang sementara khusus penugasan. Core memeriksa path, hash dan kelengkapan sebelum menerbitkan versi tetap. Setelah file siap, Core menyimpan referensi dan checkpoint. Jika proses mati di antaranya, tandai file yang belum terhubung untuk pemeriksaan. Jika hash file aktif berubah, hentikan promosi dan send. Jangan menyimpan token, database aktif atau transkrip mentah dalam Git.

### 10.3 Kontrak dan kebijakan yang perlu diwujudkan

| Kelompok skema target | Syarat validasi utama |
| --- | --- |
| `intent-request`, `approval` | Identitas, daftar asal, target, batas, versi, izin dan waktu. Larangan pengguna tetap berlaku setelah normalisasi. |
| `runtime-profile`, `capability` | Referensi konfigurasi tanpa rahasia, kemampuan wajib, hasil uji, waktu dan lingkungan. |
| `assignment`, `heartbeat`, `diagnostic` | Pemilik, versi input, batas waktu, kemajuan, penyebab terverifikasi atau dugaan dan langkah aman berikutnya. |
| `session`, `evidence-manifest` | Asal bukti, rantai sesi, cakupan tahap, hash dan validator kit. |
| `intent`, `submission`, `receipt` yang diperluas | Tujuan, akun, versi, paket, review, dasar otorisasi, kaitan intent dan bukti penerimaan. |
| `notification`, `outcome`, `claim`, `payment` | Event pemicu, tujuan, sumber, nominal dan status terpisah. |

Pertahankan kebijakan budget, quality dan submission. Tambahkan kelompok **automation** untuk interval, target dan kuota, **resources** untuk kebutuhan tiap jenis tugas, **runtimes** untuk profil serta fallback, **permissions** untuk kewenangan dan akses data, **recovery** untuk retry dan waktu tunggu, serta **notifications** untuk kanal dan periode laporan. Catat versi aturan yang dipakai saat keputusan dibuat. Saat aturan berubah, periksa kembali izin yang masih berlaku sebelum efek eksternal. Perubahan yang melonggarkan policy tidak memperluas mandat lama.

<a id="matriks"></a>
### 10.4 Roadmap dan matriks implementasi

[Handover Phase 6 untuk Codex PC](phase-6-handover.md) memetakan langkah 6A–6H ke INT-01 sampai INT-06. Status integrasi tetap menunggu bukti dari host.

[Audit fase 0–5](../control/changes/2026-12-14-audit-0-5.md) mencatat 108 tes lokal lulus. Pekerjaan dengan ID spesifik dan pencarian terjadwal memiliki aturan target terpisah. Preflight berlaku sejak awal pemeriksaan. Hasil worker terlambat dan reservasi lookup terputus tetap tunduk pada batas percobaan. INT-01 sampai INT-06 belum diuji secara eksternal.

[Audit fase 0–2](../control/changes/2026-12-14-audit-0-2.md) mencatat 66 tes lokal. Izin kirim harus cocok dengan instruksi lengkap atau keputusan eksplisit atas preview. Sebelum reservasi, periksa ulang mandat lama. Sesudah reservasi, lookup tidak menghitung kiriman baru. ZIP internal wajib cocok dengan seluruh manifest. Pada jalur MakeFun berbasis kode, commit Git dan arsip transcript native tetap perlu dibuktikan terpisah di INT-03 dan INT-04.

**Posisi per 14 Desember 2026** · Fase 0–5 sudah diuji secara lokal. Fase 2 menangani kontrak runtime, sesi, versi, kit dan transport. Perekam serta kit aktual perlu disediakan dan diuji pada host. Bukti offline di bawah mencakup simulasi, proses Python, SQLite dan data sintetis. Seluruh pengujian layanan eksternal menunggu fase 6.

| Fase dan kebutuhan | Kondisi kode | Bukti internal atau kriteria berikutnya | Verifikasi eksternal |
| --- | --- | --- | --- |
| 0 · Baseline | [Acuan 26 tes](../control/changes/2026-12-14-phase-0.md) tersimpan | [Workflow](../control/tests/test_workflow.py) mempertahankan revisi, hash, deadline dan lookup sesudah restart | Ulangi kasus relevan di fase 6 |
| 1A · Core lokal | [Store](../control/database/store.py) dan [Core](../control/core.py) mengelola versi, pesan dan konteks | [Tes Core](../control/tests/test_core.py) mencakup migrasi, penolakan versi lama dan pesan duplikat. Request terputus masih perlu pemeriksaan operator | Restart host dan pesan asli |
| 1B · Mandat | [Chat](../control/chat.py) dan [parser](../control/intent.py) memakai pola terbatas, snapshot, batas dan approval | Cari tanpa build, izin eksplisit, revisi v2 ke v3, kuota WIB. Instruksi ambigu perlu perintah terpisah | Periksa akun dan target sebenarnya |
| 1C · Kendali | [Dispatcher](../control/orchestrator/dispatcher.py) memisahkan slot worker dan kunci kontrol | Pause saat sibuk, stop, heartbeat dan penolakan hasil lama. Heartbeat belum membuktikan progres model | Mac M1, proses macet dan sleep |
| 2A · Runtime | [Profil lokal](../control/orchestrator/runtime.py) menetapkan worker, recorder dan kit | Dua profil sintetis memberi hash eksekusi sama. Perubahan profil ditolak selama job aktif. Pemeriksaan Hermes masih deklaratif | INT-01 tertunda |
| 2B · Sesi | [Engine](../control/orchestrator/engine.py) menyimpan session_key dan ID sebelum build | Restart dan revisi memakai ID yang sama. Sesi berubah dan rekaman yang membutuhkan riwayat sebelumnya ditahan | INT-02 tertunda |
| 2C · Artefak dan bukti | [Versi terpisah](../control/orchestrator/artifacts.py), draft dan paket dengan hash | Tes worker terlambat menjaga kandidat dan mencatat biaya. Perubahan paket membatalkan jalur kirim | INT-02 dan INT-03 tertunda |
| 2D · Kit MakeFun | [Kontrak adapter](../control/adapters/README.md#kontrak-proses) untuk inspect, bundle dan preflight | Kit sintetis menguji versi salah, bukti hilang, pengemasan ulang dari draft dan masa berlaku preflight | INT-03 tertunda |
| 2E · Pengiriman | [Validasi identitas](../control/orchestrator/evidence.py) mengikat paket, akun, tujuan dan versi | Receipt dari akun lain ditolak. Lookup sesudah restart tidak mengulang send. [Bukti uji](../control/changes/2026-12-14-phase-2.md) | INT-04 tertunda |
| 3 · Model per peran | [Profil statis](../control/orchestrator/runtime.py) dan [kontrak adapter](../control/adapters/README.md#model-per-peran) | [Satu dan empat profil sintetis](../control/changes/2026-12-14-phase-3.md), penguncian sesi, biaya, laporan berbeda dan identitas belum diketahui | INT-01 menunggu akses serta identitas provider aktual |
| 4 · Kendali jarak jauh | CLI dan [Telegram privat](../control/adapters/telegram.py) berbagi Core dan [antrean notifikasi](../control/adapters/notifications.py) | [Simulasi lintas kanal](../control/changes/2026-12-14-phase-4.md) mencakup pesan duplikat, versi lama, status, pause dan pemulihan balasan | INT-05 menunggu bot dan host aktual |
| 5 · Operasi hands-off | [Jadwal dan kuota](../control/orchestrator/operations.py), [hasil dan laporan](../control/orchestrator/outcomes.py) | [Simulasi](../control/changes/2026-12-14-phase-5.md) meliputi timeout, rollover WIB, restart, periode, hasil dan pembayaran terpisah | INT-06 menunggu host dan provider |
| 6 · Integrasi dan stabilisasi | Belum dimulai. Implementasi lokal fase 0–5 tersedia | Tinjau ulang kontrak lintas fase, jalankan [rencana uji](../control/tests/README.md#integrasi), perbaiki akar masalah dan ulangi regresi | Catat hasil aktual, kegagalan dan batas yang tersisa |

**Urutan kerja.** Dahulukan satu bounty dari pencarian sampai receipt. Setiap fase memeriksa ulang pembaca dan penulis data yang berubah. Gunakan tes lokal untuk jalur sukses, gagal dan pemulihan. Simpan kekurangan yang memerlukan sistem nyata di rencana uji. Hasil lokal dan verifikasi provider memiliki status terpisah.

**Migrasi bertahap.** Sebelum mengubah skema, buat salinan konsisten dan uji pembacaan pada workspace terpisah. Pertahankan ID room, event, intent, receipt dan hash lama. Tandai data akun atau izin yang belum tersedia sebagai belum terverifikasi. Jangan memberi izin baru melalui migrasi. Cocokkan jumlah, status dan referensi sebelum mengalihkan CLI. Jika perlu kembali ke versi lama, hentikan penulis baru dan pastikan semua efek eksternal sejak snapshot sudah diperhitungkan. Jangan memutar ulang pengiriman dari backup.

**Sinkronisasi dokumentasi.** Setiap fase memperbarui panduan dan referensi perintah setelah ada bukti. Bedakan tersedia, sebagian, perlu konfigurasi dan direncanakan. Pisahkan mode keputusan Manual, Semi-auto dan Auto dari lingkungan pengujian atau akun nyata. README menjelaskan pintu masuk, panduan menjelaskan cara operasi, blueprint menetapkan perilaku dan batas komponen.

<a id="uji"></a>
## 11. Skenario penerimaan dan pengujian regresi

Untuk rilis pertama, gunakan CLI dan Telegram dalam skenario lintas kanal. Variasi Discord dan aplikasi lain ditunda sesuai [matriks](#matriks). Setiap hasil perlu dilengkapi ID pekerjaan, jejak event dan artefak yang relevan.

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

<a id="regresi"></a>
### Kasus regresi dari audit 14 Desember 2026

Pengamatan berikut berasal dari CLI lokal dengan data sintetis pada [revisi e5e48fd](https://github.com/fidaatag/abont/tree/e5e48fd358ed1db39433fe70463413598df93575). Kondisi sibuk direproduksi dengan menahan kunci workspace. Hasil simulasi tidak membuktikan akses provider, perekaman kit atau penerimaan nyata oleh platform.

| Langkah uji | Pengamatan acuan | Syarat lulus target |
| --- | --- | --- |
| Cari gratis $1–2, lalu “Garap A sampai submit” | Fixture mencapai `AWAITING_RESULT` pada percobaan 2 | Pertahankan jalur sukses, satu receipt simulasi dan riwayat revisi. |
| Auto, “Cari bounty gratis, jangan garap dulu” | Sampai `APPROVED` percobaan 2 dengan preview | Hanya daftar. Nol penugasan Executor, Review dan Submitter. |
| “Garap satu bounty gratis $1–2 sampai preview. Maksimal dua revisi.” | Preview aktif, batas dua tidak tersimpan | Simpan angka 2. Paksa tiga kegagalan kualitas dan pastikan tidak ada build keempat. |
| “Scout tiap 2 jam selama 24 jam, maksimal 5 submit per hari WIB, pengeluaran $0.” | Hanya daftar, jadwal kosong | Simpan jadwal pencarian dan batas. Tidak ada izin kirim tersirat. |
| Antrekan tugas terjadwal, jalankan `/stop` lalu satu siklus | `DISCOVERED` maju ke `RESEARCHING` | Tahap tetap, jadwal mati, tidak ada dispatch baru setelah restart. |
| Pilih A lalu `/pause` | Hanya A bertanda jeda | Tambahkan B pada pengujian target. Keduanya tertahan. Bandingkan dengan `/pause A` yang tetap mengizinkan B. |
| Tahan kunci seperti saat worker sibuk, minta status dan pause | Kedua perintah mengembalikan `workspace busy` | Ulangi dengan worker lambat nyata atau tiruan. Status dan permintaan jeda diterima sebelum worker berakhir. |

### Satu skenario lintas komponen dari awal sampai akhir

Contoh jangka panjang. Pada rilis pertama, operator bisa memakai CLI untuk langkah yang menyebut Discord.

1. **Codex di Mac.** Operator meminta daftar gratis dan menerima `scout-17`. A mengacu ke Garden Page. Belum ada build.
2. **Telegram.** Operator merujuk daftar itu dan meminta preview dengan dua revisi. Core mencatat `job-42`. Pengiriman ulang pesan menghasilkan ID yang sama.
3. **Layanan lokal.** Research menetapkan bukti wajib sejak build. Worker Manager menguji akses, menyimpan ID sesi sebelum Executor berjalan, lalu menyerahkan versi 1 ke Review. Temuan `REQ-04` menghasilkan versi 2 dalam sesi yang sama.
4. **Discord.** Operator melihat preview versi 2 dan meminta revisi terakhir. Core menutup `ap-9`. Tombol versi 2 di Telegram ditolak. Versi 3 memerlukan review dan persetujuan baru.
5. **Telegram.** Operator yang berwenang secara eksplisit mengizinkan kirim versi 3 ke akun yang ditampilkan. Core mencatat perluasan mandat, memvalidasi paket akhir dan mereservasi satu slot.
6. **Proses terputus setelah upload.** Saat hidup kembali, Core mencari receipt untuk intent lama. Respons notifikasi yang hilang tidak memicu send baru.
7. **Claude Code.** Host baru menampilkan versi 3, sumber izin, satu receipt dan status menunggu hasil. Setelah pengumuman, operator dapat membedakan nominal yang dimenangkan, kewajiban klaim dan pembayaran aktual.

Simpan jejak request, mandat, penugasan, sesi, versi, keputusan, event pengiriman dan receipt untuk skenario ini. Jalankan juga jalur tanpa bot dan dengan satu profil agar instalasi minimal tetap teruji.

Untuk menilai satu perubahan desain, pilih satu skenario dan ikuti dari pesan pengguna sampai bukti akhirnya. Pada setiap tahap, pengguna harus bisa mengetahui **apa yang sedang terjadi, apa yang akan dilakukan ABONT berikutnya, dan kapan pengguna perlu bertindak**.
