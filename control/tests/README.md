# Pengujian workflow

Jalankan suite dari akar checkout setelah memasang `requirements.txt`.

```sh
python -m unittest discover -s control/tests -v
```

Tes membuat SQLite dan room di direktori sementara. Runner fixture memakai data sintetis. Tambahkan pemeriksaan ketika mengubah kontrak atau kondisi transisi.

| Skenario | Invarian yang diperiksa |
| --- | --- |
| Loop eksekusi dan review | Skor pertama memicu revisi dan kandidat berikutnya dapat lolos. |
| Deadline, biaya, dan batas revisi | Tahap berhenti sebelum send saat anggaran habis. |
| Syarat wajib | Skor 100 tidak meloloskan transkrip wajib yang hilang. |
| Isi kandidat berubah | Hash yang berbeda kembali ke Executor sebelum send. |
| Restart dan receipt tertunda | Intent persisten dan proses berikutnya menjalankan lookup. |
| Proses mati pada reservasi send | Orchestrator memulai rekonsiliasi tanpa mengulang send. |
| Receipt salah dan approval live | Receipt hanya disimpan bila binding cocok, dan persetujuan menempel pada kandidat. |
| Perbaikan proyeksi dan state ilegal | Checkpoint membuat ulang JSON dan FSM menolak lompatan yang tidak diizinkan. |

Pemeriksaan ini menguji engine dengan fixture. Saat memasang runner atau provider yang sungguhan, lakukan uji integrasi pada akun dan workspace yang sesuai.

[Regresi Core](test_core.py) menjalankan CLI pada workspace sementara dengan worker lambat, proses gagal, dua bounty, revisi, migrasi dan permintaan berulang. [Tes workflow](test_workflow.py) memakai waktu sintetis untuk memeriksa tengah malam WIB serta tiga review gagal berturut-turut. Lihat [riwayat](../changes/README.md) untuk acuan dan batas pengujian.

<a id="integrasi"></a>
## Rencana integrasi fase 6

Ikuti [handover Codex PC](../../docs/phase-6-handover.md) untuk menjalankan tahap 6A–6H di Mac. Tabel INT di bawah menjadi acuan bukti penerimaan.

Selama fase 0–5, gunakan SQLite sementara, worker sintetis dan respons tiruan. Setelah implementasi lengkap, periksa konsistensi kontrak antarperan dan jalankan skenario berikut di workspace uji terpisah. Semua skenario eksternal di tabel ini **belum dijalankan**.

| ID | Langkah | Bukti lulus |
| --- | --- | --- |
| INT-01 | Jalankan tugas setara di dua runtime yang dikonfigurasi pada Mac, masing-masing di room berbeda. Uji juga profil tanpa akses. | Peran, runtime, model yang dapat diverifikasi dan status akses tercatat. Kegagalan akses terdeteksi sebelum build. |
| INT-02 | Pilih bounty dengan rekaman wajib. Buat v1, restart, revisi ke v2, lalu kembalikan hasil lama. | Parent session tetap sah. Artefak v1 dan v2 dapat diperiksa terpisah. Hasil terlambat tidak mengubah kandidat, biaya tetap terlacak. |
| INT-03 | Periksa kit MakeFun, akun dan format bukti. Validasi paket lengkap lalu ulangi dengan bukti hilang atau berubah. | Paket valid cocok dengan versi yang direview. Paket cacat ditolak sebelum upload dan alasannya dapat dilacak. |
| INT-04 | Cocokkan izin, akun, paket dan tujuan. Pada pengiriman yang diizinkan, uji kehilangan respons setelah reservasi lalu mulai ulang. | Satu intent, maksimal satu send, lookup pada restart. Receipt harus cocok dengan target. Hasil belum pasti tetap tertahan. |
| INT-05 | Antrekan melalui Telegram privat. Baca status lewat CLI ketika worker aktif. Ulangi pesan dan coba approval lama setelah revisi. | Satu room, kontrol responsif, versi lama ditolak dan hanya pemilik yang bisa memutuskan. |
| INT-06 | Jalankan jadwal 24 jam di Mac. Sertakan pergantian hari WIB, sleep, restart, satu kandidat manual dan satu kegagalan worker. | Kuota konsisten, tidak ada pengiriman ganda, tugas yang layak tetap maju. Laporan membedakan receipt, hasil lomba dan pembayaran. |

Catat commit, lingkungan, konfigurasi tanpa rahasia, ID room dan assignment, hasil yang diharapkan dan aktual serta bukti yang sudah disaring. Untuk setiap kegagalan, reproduksi secara lokal jika memungkinkan, tambah regresi, perbaiki penyebabnya dan ulangi skenario terkait. Jangan melakukan send tambahan untuk membuktikan recovery. Jika izin atau prasyarat live belum tersedia, tandai skenario tertunda.

Untuk menilai hands-off, laporkan jumlah kandidat yang layak, yang mencapai receipt tanpa intervensi, yang tertahan dan yang membutuhkan bantuan. Catat alasan pengecualian sejak seleksi. Jangan mengeluarkan kegagalan setelah seleksi dari hitungan keberhasilan.

## Regresi fase 2

Jalankan `python -m unittest control.tests.test_phase2 -v`. Dua profil Python sintetis memakai input yang sama. [Worker uji](phase2_worker.py) membatasi titik masuk prosesnya ke simulation. Tes engine juga memakai policy berlabel live dengan transport tiruan di memori. Tidak ada permintaan jaringan. Periksa [hasil dan batas fase 2](../changes/2026-12-14-phase-2.md).

[Audit fase 0–2](test_audit.py) menguji mandat bersyarat, antrean lama, versi eksplisit, slot lintas hari, enam bentuk paket salah dan kecocokan commit Git sintetis. Jalankan `python -m unittest control.tests.test_audit -v`. Untuk INT-03, cocokkan commit sumber serta arsip transcript asli dengan aturan kit tujuan secara terpisah. Pemeriksaan ZIP internal tidak membuktikan kelulusan check pada kit.

## Fase 3

Jalankan `python -m unittest control.tests.test_phase3 -v`. [Tes profil](test_phase3.py) mencakup konfigurasi tunggal, empat profil, izin, perubahan konfigurasi, biaya, restart sesi dan identitas yang tidak diketahui, rusak atau berbeda. Pada INT-01 cocokkan laporan dengan metadata provider di host dan cek akses ditolak sebelum build. [Catatan uji](../changes/2026-12-14-phase-3.md).

## Fase 4

Jalankan `python -m unittest control.tests.test_phase4 -v`. [Tes lintas kanal](test_phase4.py) menggunakan proses CLI lokal, SQLite sementara dan API Telegram tiruan. Untuk INT-05, ulangi pada Mac dengan pemilik privat, pengirim lain, worker aktif, pesan terulang, versi lama dan jaringan terputus. Cek juga pemulihan notifikasi lewat `--flush` dan jumlah intent. [Bukti offline](../changes/2026-12-14-phase-4.md).

## Fase 5

Jalankan `python -m unittest control.tests.test_phase5 -v`. [Tes operasi](test_phase5.py) memakai waktu sintetis, subprocess lokal, fixture dan SQLite sementara. Periksa [catatan bukti](../changes/2026-12-14-phase-5.md). INT-06 tetap memerlukan 24 jam nyata, sleep Mac, restart, rekonsiliasi serta kecocokan pengumuman provider. Lakukan hanya setelah peninjauan konfigurasi dan izin yang berlaku.

## Audit sebelum fase 6

Jalankan `python -m unittest control.tests.test_audit05 -v` dan suite penuh. [Kasus lintas fase](test_audit05.py) mencakup salah target, batas waktu preflight, biaya respons invalid, retry dan restart pada batas lookup. Skenario gabungan memakai Telegram tiruan, dua profil sintetis dan pemutaran ulang pesan saat receipt tertunda. Lihat [hasil audit dan prasyarat host](../changes/2026-12-14-audit-0-5.md).
