# Handover Phase 6 untuk Codex di Mac

**Mulai di 6A.** Per 14 Desember 2026 semua pengujian eksternal INT-01 sampai INT-06 masih **BELUM DIUJI**. Dasar kode [ebeae42](https://github.com/fidaatag/abont/commit/ebeae42359c3d14ed6700caaa0906deced2f5c9b). [Audit 0–5](../control/changes/2026-12-14-audit-0-5.md) meluluskan 108 tes offline. Catat SHA checkout aktual dan tinjau perubahan sejak audit sebelum memakai hasil tersebut sebagai acuan.

## Prompt awal untuk Codex PC

Salin blok ini setelah membuka checkout `fidaatag/abont` di Mac.

```text
Lanjutkan ABONT dari docs/phase-6-handover.md. Baca AGENTS.md dan rujukan wajib di dokumen itu. Mulai dengan 6A pada Mac ini. Periksa perubahan lokal tanpa menimpa pekerjaan saya, inventaris runtime dan bridge, lalu ulangi baseline di workspace baru. Catat versi, bukti, kekurangan dan langkah berikutnya di control/changes/ dengan waktu WIB.

Gunakan Codex sebagai engineer dan OpenCode sebagai kandidat runtime pertama. Pertahankan satu worker. Lanjutkan langkah yang tersedia dalam cakupan izin saya. Jika bridge belum ada, periksa kontrak dan CLI terpasang, buat perbaikan minimal, tambah regresi dan uji ulang. Kerjakan pemeriksaan independen saat jalur lain terhambat. Bedakan simulasi, proses lokal dan bukti provider.

Mulai dengan biaya tambahan nol. Jangan mengirim ke MakeFun, mengirim pesan eksternal, memublikasikan karya, memakai layanan berbayar atau mengaktifkan operasi persisten tanpa mandat yang mencakup tindakan itu. Jangan melakukan transaksi wallet. Sebelum tindakan yang belum diizinkan, jelaskan tindakan dan batas yang memerlukan keputusan saya. Jika upload belum pasti, hanya lakukan rekonsiliasi dengan intent lama. Jangan menyalin token atau transkrip mentah ke chat atau Git.

Laporkan hasil per INT, perubahan, bukti, risiko tersisa dan posisi melanjutkan. Jangan menyatakan hands-off terbukti hanya dari tes lokal.
```

## Tujuan dan pembagian tugas

Buktikan satu bounty yang memenuhi mandat dapat bergerak dari pencarian sampai receipt terverifikasi, lalu dipantau tanpa intervensi per bounty pada jalur normal. Catat kemenangan, klaim dan dana masuk secara terpisah. Setelah setup, tutup sesi Codex yang membangun sistem dan periksa apakah supervisor masih dapat menjalankan ABONT.

- Codex PC menginspeksi, memperbaiki dan menguji. Core dan Orchestrator tetap mengendalikan izin, antrean, revisi, paket, reservasi dan status.
- Mulai dengan OpenCode untuk keempat peran AI secara bergantian. Setelah jalur pertama stabil, coba runtime kedua seperti Codex CLI pada tugas setara di workspace lain. Hermes opsional. Uji kombinasi model terakhir. Jangan mengaktifkan dua scheduler atau dua poller untuk pekerjaan yang sama.
- [Pelajaran MK1 dan MK2](blueprint.md#pelajaran) menjelaskan pilihan ini. MK1 pernah memakai sesi OpenCode sampai submit. Akses Hermes berbeda menurut proses. MK2 mengalami kendala bundle native, tekanan memori VPS 1 GB dan timeout. Periksa akses dari proses worker sebenarnya dan ukur RAM, swap serta aktivitas terakhir saat kegagalan.
- Target awal MacBook Air M1 8 GB, satu pemilik, satu worker, CLI dan Telegram privat. Hindari menambah layanan baru tanpa kegagalan nyata yang membutuhkannya.

**Rujukan wajib** · [Instruksi repo](../AGENTS.md) · [README](../README.md) · [Control](../control/README.md) · [Matriks blueprint](blueprint.md#matriks) · [Kontrak adapter](../control/adapters/README.md) · [Kriteria resmi INT-01–06](../control/tests/README.md#integrasi)

| Fase | Yang sudah ada | Yang perlu dibuktikan di Mac |
| --- | --- | --- |
| 0–1 | Regresi, SQLite, snapshot, mandat, satu slot worker | Izin proses, restart dan kontrol saat sibuk |
| 2 | Kontrak sesi, draft, versi, kit, preflight, receipt | Recorder, ekspor native dan transport MakeFun aktual |
| 3 | Profil statis dan pencatatan identitas | Model benar-benar dipilih dan dilaporkan provider |
| 4 | Telegram privat, approval lintas kanal, antrean notifikasi | Pengirim, putus jaringan, kendali selama worker aktif |
| 5 | Jadwal, kuota WIB, pemantauan opsional dan laporan | Supervisor, sleep, pengumuman bersumber dan periode 24 jam |

## 6A · Inventaris dan baseline

Jika ini sesi lanjutan, buka catatan terbaru di [riwayat](../control/changes/README.md). Periksa SHA, policy dan status workspace asal, terutama intent yang sudah direservasi. Jangan mengulang pilot atau membuat jadwal baru hanya karena sesi Codex berganti.

Dari akar repo jalankan pemeriksaan baca-saja ini. Periksa juga supervisor, LaunchAgent dan poller lama yang mungkin masih aktif. Catat konflik sebelum mengubah proses lain. Jangan mencetak isi environment atau konfigurasi rahasia.

```sh
git status --short --branch
git rev-parse HEAD
git diff --stat ebeae42359c3d14ed6700caaa0906deced2f5c9b HEAD
sw_vers
uname -m
sysctl -n hw.memsize
df -h .
python3 --version
for tool in git node opencode codex hermes; do
  command -v "$tool" || printf 'Tidak ditemukan di PATH: %s\n' "$tool"
done
```

Gunakan Python 3.11+ dan lingkungan virtual proyek. Jika belum ada dependensi, ikuti [instalasi lokal](../README.md#coba-simulasi-lokal). Pada checkout dangkal yang tidak memiliki SHA audit, laporkan keterbatasan perbandingan. Jangan reset atau membersihkan perubahan pengguna.

Blok berikut khusus baseline sintetis. Jalankan di shell yang memakai Python proyek. Ia membuat direktori baru di luar repo dan menyalin tiga policy dasar tanpa profil worker lokal. Jalankan ulang seluruh blok untuk percobaan baru.

```sh
(
  set -eu
  umask 077
  base="$(mktemp -d "$HOME/abont-6a.XXXXXXXX")"
  printf 'Workspace baseline %s\n' "$base"
  mkdir "$base/policy"
  cp control/policies/budget.json control/policies/quality.json control/policies/submission.json "$base/policy/"
  python -c 'import json,sys; assert json.load(open(sys.argv[1]))["mode"] == "simulation"' "$base/policy/submission.json"
  unset ABONT_FIXTURE_RECEIPT ABONT_FIXTURE_OUTCOME
  python -m unittest discover -s control/tests -v
  python -m control.cli --workspace "$base/cli" --policies "$base/policy" chat /doctor
  python -m control.cli --workspace "$base/cli" --policies "$base/policy" discover
  python -m control.cli --workspace "$base/cli" --policies "$base/policy" run
  python -m control.cli --workspace "$base/cli" --policies "$base/policy" chat '/context example-bounty'
  python -m control.cli --workspace "$base/chat" --policies "$base/policy" chat /scout
  python -m control.cli --workspace "$base/chat" --policies "$base/policy" chat 'Garap A sampai submit'
)
```

**Lulus** bila seluruh suite pada SHA yang diuji lulus, kedua workspace mencapai `AWAITING_RESULT` pada attempt 2, mode receipt `simulation` dan hash paket cocok dengan receipt masing-masing. Jelaskan selisih jumlah tes dari 108. `/doctor` hanya menunjukkan kondisi lokal. Simpan lokasi workspace dengan aman untuk pemeriksaan ulang.

## 6B · Runtime dan model · INT-01

1. Catat versi dan bantuan CLI aktual dari proses yang akan dipakai supervisor. Cari implementasi worker, recorder dan kit di checkout dan host. Catat masing-masing sebagai tersedia, belum cocok atau belum ada. Konfigurasi `runtime.json` memakai direktori policy lokal tersendiri. Pertahankan workspace berbeda untuk tiap profil yang dibandingkan.
2. Periksa [protokol proses](../control/adapters/README.md#model-per-peran). ABONT menambahkan `ROLE ACTION` ke argv, mengirim JSON melalui stdin dan mengharapkan satu envelope JSON di stdout. CLI interaktif mungkin memerlukan bridge. Bila perlu, buat adapter tipis yang menerjemahkan kontrak ke perintah yang benar-benar didukung versi terpasang. Jangan menebak flag atau mengubah FSM untuk menyesuaikan satu merek.
3. Gunakan input sintetis identik, lalu uji akses ditolak. Periksa `executor probe`, kemampuan terminal, baca/tulis file tugas dan hasil terstruktur. Bandingkan `/context ID` dengan metadata provider. Jika identitas aktual tidak tersedia, pertahankan `unverified`. Wrapper Hermes bawaan belum menjamin pilihan model diterapkan. Mode simulation tetap bisa memanggil provider nyata bila worker diganti. Pastikan biaya dan cakupan data lebih dulu.

**Lulus** bila dua runtime menghasilkan keluaran sesuai kontrak, izin yang kurang terdeteksi sebelum build dan identitas yang bisa dibuktikan tercatat. Jika baru satu tersedia, catat INT-01 parsial. Lanjutkan pemeriksaan sesi yang bisa dilakukan secara independen.

## 6C · Sesi dan bundler · INT-02 dan INT-03

- Baca aturan serta kit bounty yang tepat. Tentukan kapan rekaman wajib dimulai. Jika bukti harus mencakup riset terdahulu atau aksi manusia, tahan pekerjaan yang tidak memenuhi cakupan. Jangan membuat riwayat pengganti.
- Uji `session start` dengan session_key stabil, buat v1, simpan checkpoint, tutup proses, lalu `session resume` dan revisi ke v2. Cocokkan parent, session_id, versi tool, ID bounty, artefak dan hash. Uji keluaran terlambat menggunakan data sintetis. Versi lama tidak boleh menggantikan versi aktif.
- Gunakan [pemeriksa kit dan commit](../control/adapters/README.md#audit-lokal-sebelum-integrasi) hanya jika pemetaan file sesuai. Periksa bantuan kit lokal untuk perbedaan argumen check dan submit. Di MK2, flag transcript pernah ditolak saat submit. Verifikasi command tanpa upload sebelum pengiriman apa pun.
- `package.bin` adalah ZIP internal ABONT. Petakan kandidat yang direview ke commit sumber dan arsip transcript native yang diminta kit. Rekam hash masing-masing dan hubungan antarbukti. Jangan mengirim ZIP internal sebagai pengganti arsip native. Uji paket rusak pada salinan sementara.

**Lulus** bila sesi asli berlanjut, v1 dan v2 bisa diperiksa, kit aktual menerima bukti yang sesuai pada pemeriksaan tanpa upload dan perubahan isi ditolak. Tandai INT-02 dan INT-03 secara terpisah.

## 6D · Satu bounty aktual · INT-04

Gunakan workspace baru dan policy lokal terpisah. Untuk uji pertama pilih satu bounty gratis, terbuka, tanpa posting manual, dengan waktu cukup, bukti yang tersedia dan biaya tambahan nol. Periksa identitas akun efektif, tujuan, versi aturan dan izin pengguna. Pertahankan `live_approval` pada `per-room` untuk pilot. Catat tindakan manusia ini sebagai intervensi pilot.

1. Periksa hasil Scout, brief Research, versi Executor dan review. Cocokkan kandidat akhir dengan manifest, akun, tujuan dan mandat. Baca `/progress ID` untuk versi dan ap-ID aktual. Persetujuan preview dan otorisasi per room dapat muncul di tahap berbeda.
2. Sebelum izin kirim, uji kehilangan respons dan restart dengan transport tiruan di workspace terpisah. Saat live, preflight harus masih berlaku, anggaran tersedia dan identitas paket sama. Bila belum ada mandat kirim yang sesuai, berhenti pada preview dan lanjutkan tes independen.
3. Setelah reservasi send, bila respons tidak jelas, gunakan hanya `reconcile` atas intent yang sama. Jangan mengulangi submit untuk memperoleh bukti. Saat batas lookup habis, periksa akun dan riwayat sebelum melanjutkan lookup.

**Lulus** bila ada satu intent, maksimal satu send dan satu receipt provider terverifikasi yang cocok. PENDING tetap tertunda. Catat simulasi gangguan terpisah dari hasil provider nyata.

## 6E–6H · Kendali, pemulihan dan stabilisasi

| Tahap | Prosedur | Kriteria lulus |
| --- | --- | --- |
| 6E · INT-05 | Dengan izin pemilik, gunakan [poll dan cycle Telegram](../control/adapters/README.md#antrean-chat) di workspace uji. Baca status CLI saat worker aktif. Ulangi pesan, uji pengirim lain, pause, revisi dan approval lama. | Satu room, pemilik saja bisa memutuskan, versi lama ditolak. `--flush` hanya mengirim notifikasi. Preview masih menunjuk lokasi di Mac. |
| 6F · INT-02/04/05 | Simulasikan timeout, putus setelah draft, restart setelah reservasi, kehilangan balasan dan perubahan profil. Gunakan salinan atau transport tiruan untuk gangguan yang berisiko. | Satu worker, biaya tercatat sekali, draft dapat dipakai kembali, tugas lain tetap maju, upload yang belum pasti hanya direkonsiliasi. |
| 6G · INT-06 | Setelah supervisor dan mandat periode disetujui, jalankan satu jadwal 24 jam nyata melintasi tengah malam WIB. Tetapkan kuota harian, batas periode dan target eksplisit. Uji sleep, restart, satu pekerjaan manual dan satu kegagalan. | Tidak ada putaran susulan beruntun atau send ganda. Slot belum pasti tetap tertahan. Jadwal berakhir sesuai izin. Cocokkan laporan dengan receipt dan pengumuman aktual. |
| 6H · Evaluasi | Tinjau semua bukti INT, perbaiki penyebab, tambah regresi, ulangi jalur terkait dan suite penuh. Tutup sesi setup Codex lalu amati supervisor. | Catatan dapat diaudit, risiko tersisa jelas, operasi mandiri dibuktikan di host. Tunda klaim siap live jika syarat penting belum terbukti. |

Untuk 6G, `cycle` perlu dipanggil supervisor secara berkala. Gunakan path absolut Python, checkout, workspace dan policy yang sama. Pilih satu penggerak cycle. Jangan menggandakan cycle dari Telegram dan scheduler lokal. `/stop` menghapus jadwal. `/pause submit` menahan kiriman baru. Keduanya tetap memungkinkan lookup yang sudah direservasi. Kebijakan untuk pilot tidak otomatis memberi izin operasional tanpa persetujuan per bounty. Pisahkan workspace pilot dan periode hands-off.

Pemantauan hasil perlu `result_check_minutes` positif dan `results lookup` yang sesuai. Atur sebelum pekerjaan baru. Klaim dan pembayaran dicatat manual dari bukti yang ada. Jangan menyimpulkan kemenangan dari receipt atau dana masuk dari reward katalog.

## Bila terjadi kegagalan

| Gejala | Tindakan pertama |
| --- | --- |
| Worker tidak bergerak | Cek `/workers`, `/diagnose ID`, waktu heartbeat, proses anak, RAM, swap dan aktivitas terakhir. Bedakan akses ditolak, waktu tunggu provider dan tekanan memori sebelum menaikkan timeout. |
| Bundle ditolak | Pertahankan draft dan sesi. Cocokkan cakupan, parent, versi kit, format ekspor, commit dan hash. Jangan menjalankan ulang build jika masalah hanya pada pengemasan. |
| Profil atau policy berubah | Pulihkan konfigurasi asli. Gunakan workspace baru untuk eksperimen berbeda. Jangan hapus hash atau mengedit checkpoint secara manual. |
| Respons kirim hilang | Cek intent, send_reserved_at, akun dan receipt. Pertahankan RECONCILING atau WAITING_HUMAN sampai ada bukti. |
| Balasan Telegram hilang | Lihat status lewat CLI. Gunakan `--flush` dan periksa antrean notifikasi tanpa mengulang instruksi kerja. |

Sebelum perubahan yang berisiko terhadap state, hentikan penggerak kerja, amankan [backup konsisten](../control/database/README.md) dan identifikasi upload yang belum pasti. Jangan memulihkan snapshot lama untuk mengulang send. Untuk tiap bug, simpan reproduksi minimal, tes yang gagal, perbaikan terkecil, hasil tes ulang dan risiko sisa. Bahas konflik arsitektur mendasar dengan pemilik.

## Catatan untuk sesi berikutnya

Buat catatan bertanggal di [control/changes](../control/changes/README.md) dan perbarui indeks serta matriks berdasarkan bukti aktual. Jangan menaruh token, akun lengkap, SQLite aktif, transkrip mentah atau karya privat di Git. Simpan bukti mentah hanya di lokasi privat yang sesuai. Gunakan format berikut untuk tiap skenario.

```text
Tahap dan INT | LULUS / PARSIAL / GAGAL / TERHALANG / BELUM DIUJI
Mulai–akhir WIB | SHA | host | versi tool | mode | profil | batas izin
Tujuan | input | hasil yang diharapkan | hasil aktual | jenis bukti
Room dan attempt | assignment | session | intent | receipt | hash tersaring
Gejala | penyebab terkonfirmasi atau dugaan | perubahan dan alasan
Tes regresi | hasil pengulangan | biaya tambahan | intervensi manusia
Risiko tersisa | posisi terakhir | tindakan aman berikutnya
```

Laporkan jumlah kandidat ditemukan, dikecualikan beserta alasan, layak, tertahan, perlu bantuan, memperoleh receipt tanpa bantuan, menang dan dibayar. Hitung rasio hands-off dari bounty layak yang mencapai receipt tanpa intervensi dibagi seluruh bounty layak selama periode. Jika tidak ada kandidat layak, tulis *belum dapat diukur*. Jangan mengeluarkan kegagalan setelah seleksi dari penyebut.
