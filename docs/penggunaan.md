# ABONT — Panduan teknis pengguna

**Persetujuan sebelum kirim.** Gunakan “Garap A sampai preview”, lalu tinjau /context A dan kirim /submit A v2 sesuai versi. Untuk live tambahkan ap-ID. Kalimat “Garap A dan submit hanya setelah gue approve” juga berhenti di preview. Lihat [audit fase 0–2](../control/changes/2026-12-14-audit-0-2.md).

**Panduan rilis pertama.** Gunakan [perintah Control](../control/README.md) untuk pola yang sudah didukung dan [matriks](blueprint.md#matriks) untuk status tiap fitur. Contoh percakapan panjang, VPS dan kanal tambahan menggambarkan arah pengembangan. Prioritas awal adalah satu Mac, CLI dan Telegram. Uji integrasi eksternal dilakukan di fase 6.

> **Kamu** · Carikan bounty gratis yang masih open, reward $1–2.
>
> **ABONT** · Ada tiga kandidat. A dan C bisa dikerjakan di server ini. B perlu kamu unggah ke X. Mau lihat detail atau pilih salah satu?
>
> **Kamu** · Garap A sampai submit.
>
> **ABONT** · Aku kerjakan A. Aku cek syarat bukti dulu, lalu buat dan uji hasilnya. Kalau review minta revisi, aku perbaiki dan cek lagi. Kamu bisa tinggal dulu.

Dua pesan itu cukup untuk menjalankan satu pekerjaan manual dalam rancangan ABONT. Kalau kamu ingin melihat hasil dulu, tambahkan **“tunjukkan preview sebelum submit”** pada pesan kedua.

> **Cara membaca panduan ini**  
> Panduan ini mendefinisikan perilaku yang dituju dari sisi pengguna. Semua percakapan, nama bounty, hasil penilaian, dan bukti di sini adalah ilustrasi. Gunakan [contoh CLI yang bisa dijalankan dan batas dukungan](../control/README.md#chat-abont) untuk mencoba alur dengan data lokal. Periksa dukungan integrasi sebelum mengandalkannya untuk pekerjaan nyata. Implementasi CLI saat ini menjalankan tahap secara berurutan dengan satu worker aktif per workspace. Lihat [perintah yang tersedia](../control/README.md#cara-operasi) dan [aturan Orchestrator](../control/orchestrator/README.md).

**Mulai** · [1. Cara kerja](#cara-kerja) · [2. Persiapan](#persiapan)  
**Praktik** · [3. Manual](#manual) · [4. Semi-auto](#semi) · [5. Auto](#auto)  
**Operasi** · [6. Worker](#worker) · [7. CLI dan bundle](#bundle) · [8. Mengatasi masalah](#kendala)  
**Referensi** · [9. Contoh prompt](#prompt) · [10. Slash command](#command) · [11. Studi kasus](#kasus) · [12. Setelah submit](#hasil)

<a id="cara-kerja"></a>
## 1. Mengenal ABONT

ABONT mengelola pekerjaan dari pencarian bounty sampai kamu bisa memastikan platform menerima hasilnya. Panduan ini memakai MakeFun sebagai contoh. Pilih mode berdasarkan keputusan yang ingin kamu pegang.

- **Manual** — Kamu memilih bounty dan menentukan sejauh mana ABONT bekerja. Kamu bisa berhenti setelah analisis atau langsung meminta pengerjaan sampai submit.
- **Semi-auto** — Kamu menentukan kapan ABONT harus meminta persetujuan. Misalnya, setujui pilihan bounty sekali lalu biarkan ABONT menyelesaikannya.
- **Auto** — Kamu memberikan kriteria dan izin di awal. ABONT memilih dan mengerjakan kandidat dalam batas itu, sekali jalan atau berkala.

Kata kerja menentukan tujuan. **“Cari”** menghasilkan daftar. **“Analisis”** menghasilkan rekomendasi. **“Garap sampai preview”** berhenti sebelum pengiriman. Dalam contoh auto dengan izin submit aktif, **“garap”** mencakup pengiriman. Mode menentukan siapa yang mengambil keputusan sepanjang perjalanan.

### Siapa yang sedang bekerja?

```mermaid
flowchart TD
    U[Pesan pengguna] --> O[Orchestrator membaca tujuan dan batas]
    O --> S[Scout menyaring kandidat]
    S --> R[Research membaca brief dan menyusun plan]
    R --> E[Executor membuat dan menguji karya]
    E --> V[Review melakukan mock judgment]
    V -->|Perlu revisi dan masih ada waktu| E
    V -->|Batas tercapai| H[Laporan kendala]
    V -->|Lolos| P{Izin submit tersedia?}
    P -->|Belum| A[Tampilkan preview dan tunggu]
    A -->|Setuju| T[Submitter memvalidasi dan mengirim]
    P -->|Ya| T
    T --> B[Cocokkan bukti penerimaan]
```

**Orchestrator** menyimpan progres dan menentukan tahap berikutnya. **Agent** adalah peran yang menangani keputusan tertentu. **Worker** menjalankan penugasan untuk peran itu. **Skill** adalah prosedur yang digunakan saat mengerjakannya. Contohnya, worker yang bertugas sebagai Review memakai prosedur mock judgment untuk menguji karya terhadap brief.

Satu bounty punya ruang kerja sendiri atau *room*. Setelah setiap tahap, Orchestrator menyimpan hasil yang sudah divalidasi sebagai *checkpoint*. Research meneruskan daftar syarat dan cara mengujinya. Executor meneruskan versi karya dan bukti pengujian. Review mengembalikan temuan yang menunjuk syarat yang sama. Dengan begitu, kamu bisa bertanya “kenapa harus revisi?” dan mendapat jawaban spesifik.

<a id="persiapan"></a>
## 2. Sebelum memberikan pekerjaan

Kirim `/status` di percakapan yang terhubung ke ABONT. Kamu juga bisa bertanya langsung.

> Server ini siap ngerjain bounty apa aja? Cek juga apakah bisa submit.

Contoh balasan yang perlu kamu bisa baca sebelum mulai:

```text
Mode manual · 0 aktif · 0 antre
Runner online · 1 worker tersedia · provider merespons
Katalog bisa dibaca · akun tujuan terhubung · izin kirim belum diuji
Siap untuk HTML statis dan pengujian browser
CLI agent tersedia · perekaman sesi belum diuji
Video perlu encoder · posting X perlu bantuan pengguna
```

- **Runner** menjalankan antrean. Jika offline, pesan yang diterima belum menjamin pekerjaan mulai. Cek kapan worker terakhir melaporkan aktivitas.
- **Provider** melayani permintaan model. Kalau kuotanya habis, minta ABONT menunjukkan pekerjaan yang tertunda dan waktu percobaan berikutnya.
- **Akun tujuan** menentukan identitas pengirim. Akses baca katalog dan kemampuan mengirim perlu diperiksa terpisah. Pada contoh di atas, kamu bisa mulai mencari dan meminta preview.
- **Kemampuan server** bergantung pada tools, RAM, ruang disk, CPU, dan akses yang tersedia. Minta hasil pemeriksaan untuk kebutuhan brief tertentu, misalnya render video 10 detik lengkap dengan audio.
- **Perekaman sesi** perlu diuji sebelum mulai mengerjakan bounty yang meminta bukti proses. Lihat [Bab 7](#bundle).

Untuk mencari saja, kamu bisa memakai kalimat biasa, filter eksplisit, atau gabungan keduanya.

```text
Carikan bounty gratis yang masih open, reward $1–2.
/scout --free --open --min-reward 1 --max-reward 2
/scout reward $1–2, gratis, masih open
```

Ketiganya seharusnya menampilkan filter yang diterapkan dan daftar yang sama untuk waktu pencarian yang sama. Periksa rentang reward dan biaya masuk sebelum memilih. **Free entry** berarti biaya pendaftaran nol. Tambahkan “total pengeluaran $0” bila kamu juga ingin membatasi layanan berbayar selama pengerjaan.

<a id="manual"></a>
## 3. Manual — dari daftar sampai submit

Kirim `/mode manual`. Cek balasan bahwa instruksi baru menggunakan mode manual. Pekerjaan aktif dan antrean mempertahankan batas yang sudah disepakati. Untuk mengubah salah satunya, sebut ID pekerjaan.

### 3.1 Cari dan persempit hasil

> Carikan bounty dengan reward $1–2 yang gratis dan masih open.

Scout memeriksa status pendaftaran, biaya, dan reward. Hasil contoh berikut diambil pada waktu yang sama. Huruf A–C merujuk ke daftar ini.

| Pilihan | Bounty | Reward | Sisa waktu | Entri terlihat | Kebutuhan |
| --- | --- | ---: | ---: | ---: | --- |
| A | Landing page kebun kota | $2 | 18 jam | 3 | HTML statis, bundle sesi |
| B | Video panen 10 detik | $1 | 9 jam | 8 | Video bersuara, unggah ke X |
| C | Poster jadwal tanam | $2 | 26 jam | 4 | PNG, ukuran sesuai brief |

**Sekarang giliranmu.** Scout sudah selesai. Kalau kamu diam, ketiga kandidat tetap berupa pilihan.

> Hilangkan yang wajib posting di X. Bandingkan sisanya berdasarkan peluang menang.

ABONT mempertahankan filter awal, mengeluarkan B, lalu menjelaskan alasan memilih A atau C. Jumlah entri hanya salah satu pertimbangan. Untuk A, server bisa menguji tampilan dan interaksi. Untuk C, kualitas visual lebih sulit diperiksa otomatis. Minta “cek ulang yang masih open” jika kamu kembali beberapa jam kemudian. Setelah daftar berubah, gunakan judul atau ID tetap agar pilihanmu jelas.

### 3.2 Pilih seberapa jauh agent bekerja

| Pesan kamu | Hasil yang harus muncul | Kapan kamu perlu membalas |
| --- | --- | --- |
| Analisis A dulu. | Ringkasan brief, syarat, risiko, pesaing, rekomendasi | Saat ingin meminta plan |
| Buat plan untuk A. | Urutan pekerjaan dan cara menguji setiap syarat | Saat strategi sudah sesuai |
| Kerjakan sesuai plan sampai preview. | Hasil yang bisa dibuka dan laporan uji | Setelah mengecek hasil |
| Garap A sampai submit. | Seluruh rangkaian hingga bukti penerimaan atau kendala spesifik | Jika ada kebutuhan yang hanya kamu bisa penuhi |

Pilih satu jalur. Kalau langsung menggunakan pesan terakhir, ABONT menjalankan tahap di bawah ini tanpa menunggu kamu mengetik ulang setiap instruksi.

### 3.3 Baca analisis dan koreksi plan

> Analisis A. Apa yang bisa bikin submission kita gugur?

Contoh jawaban Research:

> Halaman harus bisa dibuka tanpa server, punya tombol daftar yang berfungsi, dan nyaman dipakai di ponsel. Bukti sesi wajib sejak awal pengerjaan. Tiga entri teratas bisa dilihat, tetapi hanya dua yang menyediakan demo. Aku bisa menguji dua demo dan memakai informasi publik untuk entri ketiga. Risiko terbesar ada pada tautan daftar dan kelengkapan sesi.

> Bikin plan yang sederhana. Fokus pengalaman pengguna HP.

| Tahap | Hasil | Cara memeriksa |
| --- | --- | --- |
| Siapkan sesi | ID sesi dan cakupan rekaman | Pastikan format bukti diterima sebelum membuat karya |
| Buat halaman | HTML, CSS, aset lokal | Buka dari folder hasil tanpa layanan tambahan |
| Uji alur daftar | Tombol menuju formulir yang diminta | Klik dari layar kecil dan desktop |
| Review | Temuan per syarat dan pembanding | Cek ulang hasil setelah revisi |
| Siapkan paket | Versi final dan bundle yang cocok | Buka ulang paket yang akan dikirim |

Kalau arah desain terasa generik, sebut perubahan yang bisa diamati. Misalnya, “Tampilkan jadwal berkebun dan tombol daftar di layar pertama. Pakai foto lokal supaya tetap tampil saat offline.”

### 3.4 Jalankan dan pantau

> Lanjut kerjakan sesuai plan. Tunjukkan preview dulu.

Orchestrator memasukkan tugas ke antrean. Ketika worker tersedia, Executor membuka sesi yang sesuai, membuat karya di room A, menguji, lalu menyimpan versi dan hasil tes. Balasan “masuk antrean” berarti tugas sudah dicatat. Balasan “worker mulai” berarti proses benar-benar berjalan.

> **ABONT** · A sedang dibangun. Sesi sudah merekam pekerjaan. HTML selesai, tes layar kecil sedang berjalan. Aku akan berhenti di preview.

Kamu bisa menunggu atau mengetik `/progress A`. Saat preview tiba, buka tautan atau file yang dikirim, coba tombol daftar, lalu periksa versi yang tercantum. Jika mengirim koreksi selama build, cek konfirmasi apakah koreksi masuk versi sekarang atau iterasi berikutnya.

### 3.5 Mock judgment dan revisi

> Bandingin dengan tiga teratas. Kalau ada kekurangan, perbaiki lalu review lagi.

Review terlebih dulu menguji syarat wajib. Jika leaderboard terbuka, gunakan peringkat 1–3 yang tersedia dan catat waktu pengamatan. Bila hanya dua karya bisa diperiksa, sebutkan batasnya. Bila tertutup, pakai brief, rubrik resmi yang tersedia, dan hasil tes. Jelaskan setiap kriteria tambahan yang dibuat untuk evaluasi internal.

| Temuan versi 1 | Dasar penilaian | Tindakan Executor | Uji ulang versi 2 |
| --- | --- | --- | --- |
| Tombol tertutup pada lebar 360 px | Syarat akses ponsel | Ubah susunan bagian pembuka | Tombol terlihat dan bisa diklik |
| Jadwal sulit ditemukan | Dua demo pembanding menampilkan jadwal lebih awal | Pindahkan jadwal ke atas | Jadwal terlihat sebelum menggulir |
| Foto hilang saat offline | Syarat halaman mandiri | Sertakan aset lokal | Semua foto tampil tanpa jaringan |

Satu syarat wajib yang gagal menahan submit meskipun skor total tinggi. Setiap iterasi memakai waktu dan kuota model. Orchestrator memeriksa sisa revisi, biaya, waktu uji, dan waktu pengiriman **sebelum** menjadwalkan perbaikan berikutnya. Jika hasil berhenti membaik, minta perbandingan versi. Pilih versi terbaik yang memenuhi semua syarat dan masih punya bukti lengkap. Kalau tidak ada yang lolos, ABONT melaporkan kekurangan dan berhenti sebelum submit.

### 3.6 Kirim versi yang lolos

> Submit versi 2 yang tadi lolos review.

Submitter memeriksa bounty, akun, deadline, izin, isi paket, versi yang direview, dan bukti sesi. ABONT mencatat niat pengiriman (*intent*) sebelum mengirim. Sesudahnya, cocokkan bukti penerimaan dari platform (*receipt*) dengan pekerjaan yang dimaksud.

> **ABONT** · A versi 2 diterima. ID contoh SUB-042. Status menunggu penilaian. Bukti penerimaan dan tautan entri tersedia di riwayat A.

Kalau platform belum memberi kepastian, lihat [pemulihan pengiriman](#kendala). Kamu baru bisa menyimpulkan hasil kompetisi setelah pengumuman.

### 3.7 Jalur cepat untuk penggunaan harian

> Garap A sampai submit.

Atau tambahkan satu prioritas yang memang penting untuk pekerjaan itu.

> Garap A sampai submit. Utamakan pengalaman di HP dan sisakan 30 menit sebelum deadline.

Kedua pesan mencakup analisis, plan, pemeriksaan sesi, eksekusi, testing, mock judgment, revisi sesuai batas, validasi paket, pengiriman, dan verifikasi. Jika kamu hanya ingin melihat hasilnya, ganti akhir pesan menjadi “sampai preview”.

<a id="semi"></a>
## 4. Semi-auto — tentukan keputusan yang ingin kamu pegang

Kirim `/mode semi-auto`, lalu tentukan titik persetujuan. Kalau hanya ingin memilih kandidat, cukup kirim dua pesan berikut.

> Carikan yang gratis, open, $1–2. Gue approve pilihannya aja, setelah itu garap sampai submit.

> **ABONT** · Aku rekomendasikan A, landing page kebun kota, $2, sisa 18 jam. Server mendukung build dan tes. Bundle wajib, perekaman sesi sudah diuji. Setujui A sampai submit, termasuk revisi otomatis?

> Approve A.

Setelah jawaban itu, worker melanjutkan pekerjaan sampai bukti penerimaan. Jika kamu menjawab “cari yang lain”, A dilewati untuk pencarian itu dan ABONT menawarkan kandidat berikutnya dengan filter yang sama.

### 4.1 Memilih titik approval

| Kamu ingin memeriksa | Contoh instruksi | Yang ditampilkan saat proses berhenti |
| --- | --- | --- |
| Pilihan | Minta persetujuan gue sebelum ambil bounty. | ID, alasan, reward, biaya, tenggat, cakupan izin |
| Plan | Tunjukkan strategi dulu sebelum build. | Syarat utama, pendekatan, kebutuhan tools, rencana uji |
| Eksekusi | Simpan plan. Mulai kerja setelah gue kasih izin. | Plan terpilih dan perkiraan resource sebelum worker mulai |
| Submission | Kerjakan sampai lolos review, tunggu gue sebelum kirim. | Preview, versi, hasil tes, catatan review, isi paket |
| Pilihan dan submission | Gue mau pilih bounty dan cek hasil akhirnya. | Dua permintaan terpisah, masing-masing menyebut apa yang disetujui |

```mermaid
flowchart TD
    S[Scout merekomendasikan A] --> P{Persetujuan pilihan?}
    P -->|Ganti kandidat| S
    P -->|Setuju| E[Build dan review sampai lolos]
    E --> D{Perlu persetujuan hasil?}
    D -->|Ya| V[Preview versi yang lolos]
    V -->|Minta revisi| E
    V -->|Setujui versi ini| T[Validasi dan submit]
    D -->|Izin awal mencakup submit| T
```

### 4.2 Menanggapi preview

> **ABONT** · A versi 2 lolos. Paket berisi HTML, aset, dan bundle sesi. Menunggu persetujuan pengiriman versi 2.

- **“Approve A versi 2”** mengizinkan pengiriman versi itu. Submitter memeriksa kecocokan paket sekali lagi.
- **“Perbesar tombolnya dulu”** mengirim catatan ke Executor. Versi 3 menjalani review ulang dan muncul sebagai preview baru. Persetujuan versi 2 berlaku khusus untuk paket lama.
- **“Tahan A, lanjut C”** mempertahankan A di tahap persetujuan. C berjalan jika izinnya sudah lengkap. Deadline A tetap berjalan.

### 4.3 Memilih beberapa pekerjaan

> Cari 10 kandidat, rekomendasikan 3 terbaik. Gue pilih dulu.

> **ABONT** · A dan C bisa selesai di server. B perlu unggahan X dari kamu. Mau menyetujui yang mana sampai submit?

> A dan C aja. Untuk C gue mau lihat preview dulu.

Cek ringkasan keputusan. A boleh sampai submit, C berhenti di preview, B dilewati. Pada satu worker, keduanya mengantre. Saat C menunggu jawaban, pekerjaan lain yang sudah siap bisa diproses pada giliran berikutnya.

<a id="auto"></a>
## 5. Auto — sekali jalan atau berkelanjutan

Kirim `/mode auto` dan periksa aturan aktif lewat `/policy`. Sebelum menggunakan prompt pendek, pastikan sumber bounty, jumlah target, batas biaya, serta izin submit sesuai tujuanmu.

### 5.1 Sekali jalan

> Garap yang reward $1–2, free entry, masih open.

Contoh ini memakai aturan tersimpan untuk **satu bounty**, biaya total $0, dan izin mengirim otomatis. ABONT seharusnya mengulang cakupan tersebut dalam balasan awal agar kamu bisa melihat bagaimana instruksi ditafsirkan.

> **ABONT** · Target 1 submission terverifikasi. Aku pilih A. B butuh unggahan manual dan C jadi cadangan. Aku cek persyaratan sesi A sebelum mulai. Setelah satu bukti penerimaan cocok, pekerjaan selesai.

Kalau butuh tiga hasil, sebutkan “garap tiga sampai submit”. Bila hanya dua kandidat layak, laporan akhir menyebut 2 dari 3, alasan kandidat lain gugur, dan kapan pencarian berakhir. Pencarian berikutnya memerlukan jadwal atau instruksi baru.

### 5.2 Menentukan aturan dengan satu pesan

> Cari bounty gratis $1–2 yang bisa dikerjakan di server ini. Kalau butuh bundle, pakai CLI yang sesuai. Pilih satu, review sampai layak, langsung submit. Total biaya $0.

Scout menyaring kandidat yang masih terbuka. Research mengecek tenggat, syarat bukti, dan kelayakan teknis. Untuk A, kebutuhan bundle memicu pemeriksaan CLI. Untuk B, kewajiban posting manual membuatnya kurang sesuai dengan instruksi hands-off. C menjadi alternatif jika A benar-benar terhambat dan belum ada pengiriman yang perlu diverifikasi.

Urutan pertimbangan yang bisa kamu cek lewat “kenapa pilih A?” adalah syarat wajib, kemampuan server, waktu tersisa setelah menyisihkan waktu submit, biaya, lalu kualitas yang mungkin dicapai dibanding entri yang terlihat. Minta alasan berbasis bukti saat data pesaing terbatas.

### 5.3 Menjalankan pencarian berkala

Contoh berikut menggambarkan target lengkap. Untuk pola yang tersedia di CLI saat ini, lihat [panduan Control](../control/README.md). Kata “cari” hanya memperbarui daftar.

> Setiap 2 jam selama 24 jam garap yang gratis, reward $1–10. Maksimal 5 submit per hari WIB, biaya $0. Maksimal 3 revisi per bounty. Langsung submit kalau lolos. Kirim rekap jam 21.00 WIB.

| Yang perlu muncul dalam balasan | Cara memeriksanya |
| --- | --- |
| Waktu mulai, berakhir, dan scout berikutnya | Pastikan tanggal dan zona WIB sesuai |
| Batas harian | Lihat jumlah yang sudah terkirim dan slot yang sedang dipakai |
| Kandidat aktif | Bounty yang sama hanya punya satu pekerjaan aktif |
| Batas 3 revisi | Build awal diikuti maksimal tiga perbaikan, masing-masing direview |
| Laporan | Periksa jam laporan dan tujuan pengiriman |

```mermaid
flowchart TD
    A[Jadwal tiba] --> B{Masih ada kuota dan waktu?}
    B -->|Ya| C[Scout dan cek duplikasi]
    C --> D{Ada kandidat layak?}
    D -->|Ya| E[Kerjakan dan review]
    E --> F[Validasi izin dan kuota sebelum kirim]
    F --> G[Verifikasi hasil pengiriman]
    G --> B
    D -->|Belum| H[Tunggu jadwal berikutnya]
    H --> A
    B -->|Batas tercapai| I[Laporkan dan tunggu reset atau akhiri jadwal]
```

Jadwal berkala membutuhkan runner dan penjadwal yang tetap aktif di server. Periksa waktu eksekusi terakhir dan berikutnya. Ketika kuota habis, ABONT menunda pengiriman sampai reset selama jadwal masih berlaku. Pengiriman yang belum pasti tetap memakai satu slot hingga statusnya jelas.

### 5.4 Mengubah aturan saat pekerjaan berjalan

| Pesan | Efek yang perlu dikonfirmasi |
| --- | --- |
| Mulai scout berikutnya minimum reward $3. | Pencarian berikutnya memakai filter baru. A yang sudah aktif punya aturan awal. |
| Tahan semua pengiriman sekarang. | Paket yang belum dikirim ditahan. Pengiriman yang sudah dimulai tetap diperiksa hasilnya. |
| Selesaikan yang aktif lalu berhenti. | Tutup penerimaan tugas baru, tampilkan nasib antrean, selesaikan pekerjaan aktif sesuai izin. |
| Jangan ambil video lagi. | Keluarkan video dari seleksi berikutnya. Sebut ID jika ingin membatalkan video yang sedang dikerjakan. |

<a id="worker"></a>
## 6. Worker dan proses di background

### 6.1 Kapan perlu menunggu?

> Sekarang worker lagi ngapain? Kalau gue tutup Telegram, A lanjut?

Contoh jawaban untuk runner yang aktif di VPS:

> A sedang menjalani tes mobile versi 2. Aktivitas terakhir 16.08 WIB. C antre di belakang A. Runner berjalan di VPS, jadi kamu bisa menutup Telegram. Aku akan minta keputusan saat preview siap.

Jika proses dijalankan dari laptop, cek apakah runner tetap aktif saat laptop tidur atau terminal ditutup. Pada CLI, satu panggilan `tick` memajukan satu transisi. `run` dapat selesai ketika tidak ada langkah siap. Penjadwal diperlukan untuk membangunkan proses pada giliran berikutnya.

| Tahap yang dilaporkan | Apa yang terjadi | Tindakanmu |
| --- | --- | --- |
| Queued | Pekerjaan menunggu giliran | Cek posisi dan worker aktif |
| Researching / Planning | Brief diperiksa dan strategi disusun | Tunggu atau perjelas batasan |
| Building | Executor membuat dan menguji hasil | Lihat aktivitas terakhir |
| Reviewing / Revising | Review menguji versi atau Executor memperbaikinya | Cek temuan dan sisa revisi |
| Waiting approval | Keputusan pengguna dibutuhkan | Baca ID, versi, dan cakupan izin |
| Recovering | Ada langkah pemulihan terjadwal | Cek waktu percobaan berikutnya |
| Blocked | Langkah berikutnya membutuhkan prasyarat | Baca alasan dan tindakan yang diminta |
| Submitting / Reconciling | Paket dikirim atau bukti sedang dicari | Tunggu verifikasi sebelum meminta pengiriman lain |
| Submitted | Bukti penerimaan cocok | Buka bukti, pantau pengumuman |

Label di atas adalah bahasa tampilan yang diusulkan. Di CLI, `WAITING_HUMAN` juga bisa berarti pencarian bukti membutuhkan bantuan. `IDLE` berarti saat itu tidak ada tahap siap. Periksa waktu `not_before` untuk melihat kapan tugas boleh dicoba lagi.

### 6.2 Antrean, restart, dan perubahan instruksi

- Gunakan `/workers` untuk melihat siapa yang aktif, `/queue` untuk urutan tugas, dan `/jobs` untuk seluruh pekerjaan termasuk yang menunggu keputusan.
- Setelah server restart, minta “cek checkpoint terakhir A dan cocokkan file yang sudah ada”. Periksa versi, waktu aktivitas, dan tahap yang akan dilanjutkan sebelum meminta retry.
- Jika dua worker tampak mengambil A, cek ID bounty, room, dan intent pengiriman. Tahan pengiriman kedua sambil mencocokkan catatan. Beberapa peran dapat menangani A secara bergantian.
- Saat mengganti brief, minta konfirmasi versi yang terpengaruh. Perubahan isi paket memerlukan pengujian dan review ulang.

<a id="bundle"></a>
## 7. Agentic harness, CLI, session, dan bundler

**Agentic harness** adalah mekanisme yang dipakai ABONT untuk menjalankan agent lain, mengirim prompt, membaca hasil, dan melanjutkan sesi untuk revisi. **CLI** adalah antarmuka perintah yang dipakai worker untuk menjalankan agent itu.

Satu **session** menyimpan rangkaian interaksi. **Transcript** adalah catatan interaksi tersebut. Jika perekam menyediakan **recording ID**, ID itu menunjuk rekaman tertentu. **Bundler** mengemas bukti yang diminta menjadi **bundle** untuk diperiksa bersama karya.

### 7.1 Saat brief mewajibkan bukti proses

> Garap A. Kalau butuh bundle, pakai sesi CLI dari awal dan lanjutkan revisi di sesi itu.

Pemeriksaan ini termasuk perilaku default yang dituju. Kamu bisa memakai kalimat tadi untuk menegaskan kebutuhan bukti ketika mendiagnosis kegagalan.

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant W as Worker
    participant C as CLI agent
    participant B as Bundler
    O->>W: Brief, aturan bukti, dan batas kerja
    W->>C: Mulai sesi yang sesuai dan cek perekaman
    C-->>W: ID sesi dan status rekaman
    W->>C: Kirim instruksi pengerjaan
    C-->>W: Karya dan hasil tes
    loop Selama Review meminta revisi dan batas tersedia
        W->>C: Lanjutkan sesi dengan temuan Review
        C-->>W: Versi baru dan bukti uji
    end
    W->>B: Kemas catatan aktual dan versi final
    B-->>W: Hasil validasi atau syarat yang kurang
    W-->>O: Paket siap atau kendala spesifik
```

Research memeriksa apakah bounty menerima sesi yang dimulai agent, membutuhkan percakapan induk yang memicu CLI, atau mewajibkan tindakan manusia. Worker mencocokkan jenis rekaman, asal sesi, waktu mulai, dan versi karya dengan ketentuan tersebut. Bila alur agent diizinkan, worker dapat menjalankannya sendiri sampai validasi dan meneruskan paket ke Submitter.

**Perilaku CLI fase 2.** Lihat /context A untuk menemukan lokasi preview dan hash paket. Paket biasa dalam simulasi berupa ZIP lokal. Untuk rekaman wajib atau live, [profil](../control/adapters/README.md#profil-lokal-fase-2) harus menyediakan kit dan, bila wajib, recorder. Jika seluruh riwayat sebelum build harus direkam, sistem menahan pekerjaan karena tidak dapat memulihkan kejadian yang sudah lewat.

### 7.2 Ketika bundler meminta bukti tambahan

> Cek kenapa bundle ditolak. Pakai session yang sudah ada kalau lengkap. Lanjutkan sampai submit kalau valid.

| Temuan | Langkah pemulihan | Kapan kamu perlu bertindak |
| --- | --- | --- |
| CLI gagal dijalankan | Periksa lokasi executable, versi, dan opsi yang didukung kit | Saat butuh akses instalasi atau login |
| ID sesi salah | Cari sesi yang terkait dengan room dan versi pekerjaan | Jika rekaman berada di perangkat lain |
| Rekaman lengkap, paket kurang file | Kemas ulang dari rekaman asli lalu validasi | Tunggu hasil validasi |
| Perekaman baru dimulai setelah build | Cek apakah aturan menerima pengerjaan ulang penuh dalam sesi baru | Bila perlu mengubah batas waktu atau biaya |
| Percakapan induk wajib | Cari catatan pemicu asli dan cek format yang diterima | Jika pengguna memegang bukti yang diperlukan |
| Kit berubah versi | Periksa bantuan CLI versi aktif, cocokkan format dan periksa status pengiriman lama | Jika ada keputusan akun yang dibutuhkan |

Sesi baru hanya membuktikan pekerjaan yang dilakukan di sesi tersebut. Jika bukti wajib tidak bisa diperoleh, laporan harus menyebut persyaratan persisnya, upaya yang sudah dicoba, dan opsi yang masih sah.

<a id="kendala"></a>
## 8. Mengatasi masalah

Mulai dengan satu pesan yang meminta diagnosis spesifik.

> Cek A. Terakhir berhasil di mana, apa yang gagal, apa yang sudah dicoba, dan sekarang gue perlu ngapain?

| Gejala | Yang diperiksa ABONT | Cara melanjutkan |
| --- | --- | --- |
| Scout kosong | Sumber katalog, waktu pembaruan, jumlah gugur per filter | “Coba rentang $1–5, tetap gratis dan open.” |
| Kandidat ada tetapi dilewati | Tenggat, syarat bukti, akses, kapasitas server | “Tampilkan alasan A gugur dan kandidat penggantinya.” |
| Antrean diam | Runner, worker aktif, waktu percobaan berikutnya | Aktifkan runner bila offline, cek progres lagi |
| Provider membatasi permintaan | Waktu reset, jumlah retry, sisa waktu | Jadwalkan percobaan setelah reset bila deadline cukup |
| Build gagal atau disk penuh | Log terakhir, penggunaan memori, ruang disk, file hasil terakhir | “Pertahankan versi terakhir, coba build yang lebih ringan.” |
| Review berulang | Temuan yang sama, perubahan skor, sisa revisi | “Bandingkan dua versi terakhir dan tunjukkan syarat yang masih gagal.” |
| Bundle ditolak | Sesi, versi kit, cakupan rekaman | Ikuti [tabel pemulihan bundle](#bundle) |
| Auto aktif tetapi diam | Jadwal, kuota, kandidat baru, pause, approval | “Kapan scout terakhir dan apa alasan tiap kandidat dilewati?” |
| Konteks hilang setelah restart | ID room, checkpoint, artefak, log | “Pulihkan konteks A dari checkpoint dan laporkan versinya.” |
| Submit ditolak eksplisit | Pesan platform dan isi paket | Perbaiki syarat yang disebut, validasi ulang, cek izin versi terbaru |

### Kalau upload timeout

> Cek apakah A sudah diterima. Cari bukti pengiriman yang tadi dulu.

Saat status `RECONCILING`, Submitter mencari bukti untuk intent yang sudah tersimpan. Jika bukti cocok, pekerjaan masuk `AWAITING_RESULT`. Jika belum jelas, laporkan waktu pengecekan berikutnya dan pertahankan intent yang sama. Pengiriman ulang baru dipertimbangkan setelah ada kepastian pengiriman lama gagal dan aturan platform mengizinkannya.

Kalau status `BLOCKED`, periksa alasan terakhir di `logs/events.jsonl` dalam room. Setelah prasyarat dipenuhi, lanjutkan checkpoint yang bisa dipulihkan. Untuk tahap rekonsiliasi, melanjutkan berarti mencari bukti lagi.

<a id="prompt"></a>
## 9. Kumpulan prompt siap pakai

Gunakan kolom pertama untuk memulai. Tambahkan kalimat di kolom kedua jika hasilnya perlu dipersempit. Angka dan ID mengikuti contoh sebelumnya.

| Pesan pendek | Tambahan sesuai kebutuhan |
| --- | --- |
| Cari bounty gratis $1–2. | Hanya yang open dan sisa waktunya minimal 12 jam. |
| Saring hasil tadi. | Hilangkan yang perlu posting X atau layanan berbayar. |
| Pilih tiga terbaik. | Jelaskan risiko terbesar tiap kandidat. |
| Riset A. | Mana syarat yang bisa menggugurkan submission? |
| Bikin plan A. | Pakai tools yang sudah tersedia di server. |
| Garap A sampai preview. | Sertakan cara membuka dan menguji hasilnya. |
| Review A. | Bandingkan tiga teratas jika bisa diakses. |
| Perbaiki lalu cek lagi. | Maksimal dua revisi, sisakan 30 menit untuk submit. |
| Submit A versi 2. | Kirim ID dan tautan bukti setelah terverifikasi. |
| Worker lagi apa? | Tunjukkan aktivitas terakhir dan kapan perlu gue respons. |
| Pulihkan A. | Cek sesi dan bukti pengiriman sebelumnya dulu. |
| Garap A dan C. | Dahulukan deadline terdekat, satu per satu. |
| Scout tiap dua jam. | Berhenti jam 21.00 WIB hari ini. |
| Rekap hari ini. | Pisahkan yang diterima, menunggu bukti, dan menang. |

<a id="command"></a>
## 10. Referensi slash command

Daftar ini menetapkan perilaku yang dituju. Periksa [cakupan parser](../control/README.md#chat-abont) untuk sintaks yang didukung. Untuk terminal gunakan [referensi CLI](../control/README.md#cara-operasi). Ganti A dengan ID pekerjaan. Saat ada beberapa daftar aktif, sertakan judul atau ID tetap. Balasan yang menyebut target berbeda perlu dikoreksi sebelum memberi persetujuan.

| Contoh | Kapan dipakai dan efeknya | Respons yang diharapkan |
| --- | --- | --- |
| `/help scout` | Lihat parameter pencarian | Filter, satuan, dan contoh |
| `/status` | Cek kesiapan sistem | Mode, runner, akses, aktivitas |
| `/mode semi-auto` | Ubah mode untuk instruksi baru | Mode aktif dan titik approval |
| `/scout --free --open --min-reward 1 --max-reward 2` | Cari kandidat tanpa memulai build | Filter dan daftar ber-ID |
| `/filter --min-hours 12` | Saring daftar terakhir | Pilihan tersisa dan alasan gugur |
| `/select A` | Tetapkan fokus percakapan | Judul dan ID terpilih |
| `/research A` | Minta analisis | Syarat, risiko, kompetitor |
| `/plan A` | Susun strategi | Langkah dan metode uji |
| `/execute A` | Mulai build sesuai plan dan izin | Posisi antrean atau worker aktif |
| `/review A` | Evaluasi versi terkini | Versi, temuan, keputusan |
| `/revise A` | Perbaiki temuan lalu review lagi | Perubahan dan hasil tes |
| `/approve A` | Setujui pilihan atau plan | Cakupan izin dan tahap berikutnya |
| `/reject A` | Tolak permintaan aktif | Keputusan dicatat, tahap tertahan |
| `/submit A v2` | Kirim versi lolos yang diizinkan | Bukti atau status verifikasi |
| `/workers` | Periksa pelaksana | Peran, tugas, aktivitas terakhir |
| `/jobs` | Lihat pekerjaan lintas tahap | ID dan status masing-masing |
| `/queue` | Periksa antrean | Urutan dan alasan menunggu |
| `/progress A` | Periksa satu bounty | Checkpoint, revisi, langkah berikutnya |
| `/pause` atau `/pause submit` | Tahan kerja baru atau khusus pengiriman | Buka dengan `/resume` atau `/resume submit` |
| `/pause A` | Jeda pada titik aman | Langkah yang masih berjalan dan titik jeda |
| `/resume A` | Lanjut setelah prasyarat terpenuhi | Tahap yang dibuka kembali |
| `/retry A` | Coba lagi tahap gagal yang aman | Nomor percobaan atau pemeriksaan intent lama |
| `/cancel A` | Hentikan pekerjaan berikutnya untuk A | Tahap terakhir dan lokasi hasil tersimpan |
| `/stop` | Hentikan penjadwalan dan tugas baru | Daftar pekerjaan aktif dan keputusan untuk antrean |
| `/policy` | Tinjau batas otomatisasi | Filter, kuota, biaya, izin, jadwal |
| `/report today` | Rekap periode hari ini | Hasil per status dan zona waktu |
| `/history A` | Telusuri perubahan A | Versi, approval, peristiwa, bukti |

Pause dan cancel berlaku pada pekerjaan yang masih bisa dihentikan. Jika permintaan submit sudah keluar, cek status penerimaan. Untuk mulai lagi setelah stop, periksa kebijakan dan aktifkan kembali jadwal yang diinginkan secara eksplisit.

<a id="kasus"></a>
## 11. Sembilan contoh percakapan sampai hasil akhir

### 11.1 Manual singkat

> **Kamu** · Cari yang gratis $1–2.  
> **ABONT** · A landing page, B video, C poster. B butuh posting X.  
> **Kamu** · Garap A sampai submit.  
> **ABONT** · A lolos setelah satu revisi mobile. Bukti SUB-042 cocok dengan versi 2. Menunggu pengumuman.

### 11.2 Manual dengan kontrol tiap tahap

> **Kamu** · Riset A dulu.  
> **ABONT** · Wajib offline, tombol daftar aktif, dan bundle sesi.  
> **Kamu** · Buat plan.  
> **ABONT** · Rekam sesi, buat HTML lokal, uji tombol di HP, review, lalu kemas.  
> **Kamu** · Build sampai preview.  
> **ABONT** · Preview versi 1 siap. Tes desktop lulus.  
> **Kamu** · Mock judgment sekarang.  
> **ABONT** · Tombol tertutup di layar 360 px.  
> **Kamu** · Revisi, review ulang, kirim kalau lolos.  
> **ABONT** · Versi 2 lolos semua tes. Platform menerima versi 2.

### 11.3 Semi-auto dengan approval akhir

> **Kamu** · Pilih yang paling layak, tunjukkan hasil sebelum submit.  
> **ABONT** · A versi 2 lolos. Ini preview dan laporan uji. Menunggu izin kirim.  
> **Kamu** · Approve A versi 2.  
> **ABONT** · Paket sesuai versi yang kamu setujui. Bukti penerimaan sudah cocok.

### 11.4 Hands-off sekali jalan

> **Kamu** · Garap satu yang gratis $1–2 sampai submit, pilih yang bisa selesai di VPS.  
> **ABONT** · A dipilih. Sesi siap, tes mobile tersedia. Aku lanjut sampai verifikasi.  
> **ABONT** · Target 1 dari 1 tercapai. A diterima. Pencarian selesai.

### 11.5 Bundle perlu diperbaiki

> **Kamu** · Garap A sampai submit pakai CLI.  
> **ABONT** · Build dan revisi terekam. Validasi menemukan rekaman revisi belum masuk paket. Aku kemas ulang dari sesi yang sama.  
> **ABONT** · Bukti versi final lengkap. Submission diterima.

### 11.6 Pengguna perlu posting ke X

> **Kamu** · Garap B. Biar gue yang posting.  
> **ABONT** · Video 10 detik dan caption siap. Audio sudah diuji. Unggah ke X lalu kirim URL post di sini.  
> **Kamu** · Ini link postingannya, lanjut submit.  
> **ABONT** · URL dapat dibuka dan cocok dengan video B. Bukti posting dilampirkan. Submission diterima.

### 11.7 Beberapa pekerjaan dan kapasitas worker

> **Kamu** · Garap A dan C bersamaan kalau server kuat.  
> **ABONT** · Workspace ini punya satu worker aktif. A lebih dekat deadline, jadi C antre.  
> **ABONT** · A selesai. C mulai dikerjakan.  
> **ABONT** · Keduanya diterima. Ada dua bukti terpisah di riwayat.

Pada rancangan multi-worker, dua slot yang tersedia memungkinkan A dan C berjalan paralel dalam room terpisah. Cek penggunaan RAM dan kuota sebelum menambah pekerjaan.

### 11.8 Pemulihan setelah koneksi putus

> **ABONT** · Koneksi putus saat upload A. Aku sedang memeriksa pengiriman yang sama.  
> **Kamu** · Gue perlu kirim ulang?  
> **ABONT** · Tunggu pengecekan selesai. Aku menemukan entri dengan versi yang cocok.  
> **ABONT** · Bukti sudah terverifikasi. Total satu submission.

### 11.9 Operasi 24 jam

> **Kamu** · Mulai 08.00 WIB, scout tiap 2 jam selama 24 jam. Maksimal 3 submission selama periode ini. Rekap saat selesai.  
> **ABONT** · Jadwal aktif sampai besok 08.00 WIB. Batas tiga berlaku sepanjang periode, termasuk setelah tengah malam.  
> **ABONT** · Rekap akhir. Dua diterima, satu terhambat karena akses rekaman, empat dilewati karena biaya. Jadwal selesai. Detail kendala ada di riwayat.

<a id="hasil"></a>
## 12. Setelah submission

> Rekap submission minggu ini. Mana yang sudah diterima, masih dinilai, menang, dan perlu claim?

| Yang kamu lihat | Apa yang perlu diperiksa |
| --- | --- |
| Pengiriman belum pasti | Cari receipt pada intent yang sama |
| Diterima dan menunggu hasil | Buka entri, cocokkan versi dan tanggal pengumuman |
| Leaderboard berubah | Catat waktu dan posisi sementara, cek pengumuman final |
| Menang | Periksa sumber hasil, nominal, tenggat claim, dan tindakan yang diperlukan |
| Reward diklaim | Cocokkan bukti penerimaan dana dengan akun dan nominal |
| Selesai tanpa menang | Bandingkan hasil resmi dengan catatan mock judgment |

Gunakan [cycle berkala](../control/README.md#operasi-berkala) dengan [pemantauan opsional](../control/policies/README.md#pemantauan-hasil) atau catat hasil sendiri setelah ada receipt. Contoh berikut hanya untuk latihan pada room simulasi yang sedang AWAITING_RESULT.

```sh
python -m control.cli --workspace .runtime/demo result example-bounty WON --amount 2 --currency USDC --source 'Contoh pengumuman'
python -m control.cli --workspace .runtime/demo claim example-bounty --source 'Contoh bukti klaim'
python -m control.cli --workspace .runtime/demo payment example-bounty --amount 1.50 --currency USDC --source 'Contoh bukti penerimaan'
python -m control.cli --workspace .runtime/demo chat '/report today'
```

Gunakan WON, LOST atau CANCELLED sesuai sumber aktual. Jika pemantauan sudah mencatat hasil final, lewati perintah result. Claim dan payment hanya mencatat bukti yang sudah ada setelah kemenangan, masing-masing satu kali per room. Nominal pengumuman dan dana masuk boleh berbeda. `/report` memisahkan `simulation` dan `live`. `/report today` menghitung kejadian yang dicatat hari ini WIB, sedangkan `awaiting` menunjukkan jumlah room yang masih menunggu saat laporan diminta. `awarded` dan `received` dipisah per mata uang. Jangan menyertakan rahasia pada referensi bukti.

### Menutup pekerjaan

> Tunjukkan pekerjaan yang sudah selesai dan aman diarsipkan. Berapa ruang yang bisa dibebaskan?

Periksa apakah pengumuman, claim, atau sengketa masih berjalan. Simpan versi final, bukti submission, sumber hasil, dan bukti yang masih diperlukan. Verifikasi arsip bisa dibuka sebelum membersihkan salinan server. Permintaan rekap cukup menghasilkan daftar dan estimasi ruang.

> Bandingkan tiga hasil terakhir. Apa yang sering lolos mock judgment tapi kalah saat penilaian asli?

Minta ABONT menghubungkan setiap temuan ke bukti. Contohnya, dua karya lolos tes mobile tetapi juri menyoroti kejelasan instruksi. Untuk bounty serupa, tambahkan uji “pengunjung pertama bisa menemukan langkah berikutnya” ke plan dan mock judgment. Jika komentar juri tidak tersedia, catat dugaan sebagai hipotesis.

## Memilih model per peran

Mulai dengan satu profil di [runtime.json](../control/adapters/README.md#model-per-peran). Bila perlu, pilih profil khusus untuk Executor atau Reviewer. Simpan pilihan sebelum mendaftarkan bounty. Gunakan `/doctor` untuk memeriksa profil serta executable, lalu `/context A` untuk melihat `models`. `requested` adalah ID yang diminta, `reported` berasal dari adapter bila tersedia. `unverified` berarti identitas aktual belum diketahui. Jika ada `mismatch` atau `invalid`, periksa `/diagnose A`, pulihkan konfigurasi dan perbaiki bridge sebelum `/resume A` pada pekerjaan yang diblokir. Jangan mengirim ulang ketika status sudah `RECONCILING`.

## Pindah antara CLI dan Telegram

Misalnya kamu memilih bounty lewat Telegram dan meminta revisi lewat CLI. Gunakan `/progress ID` untuk melihat versi baru. Salin perintah persetujuan dari checkpoint terbaru sesudah memeriksa kandidat. Telegram meminta nomor versi dan ID approval untuk submit. Gunakan `/pause ID` untuk menjeda satu pekerjaan atau `/pause` untuk menahan pekerjaan baru. Host tetap perlu aktif menjalankan poll dan cycle. Jika balasan hilang, periksa status dan gunakan [pengiriman ulang notifikasi](../control/adapters/README.md#keputusan-dan-notifikasi). Jangan mengulang instruksi kirim untuk memulihkan balasan.
