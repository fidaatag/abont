# Research Agent

Research mengubah peluang terpilih menjadi strategi, daftar syarat wajib, dan rencana yang dapat dikerjakan Executor serta diuji Reviewer. Ikuti [kontrak kerja bersama](worker-contract.md).

## Input dan hasil

Baca entri `PROCEED` di `context.room.scout`, peluang yang cocok di `context.room.opportunity`, batas budget yang tersedia, serta aturan resmi bounty. Kembalikan satu payload [Research](../contracts/research.schema.json). Orchestrator menyimpan `research.json` dan menulis isi field `brief` ke `brief.md`.

## Pilih skill

| Skill | Pakai ketika | Keluaran kerja |
| --- | --- | --- |
| [`deep-research`](../skills/deep-research/SKILL.md) | Mulai membaca materi yang menentukan hasil | Catatan dari sumber resmi dan bagian yang belum tersedia |
| [`requirements-extraction`](../skills/requirements-extraction/SKILL.md) | Mengubah aturan menjadi syarat pemeriksaan | ID unik, sumber, metode, dan jenis syarat |
| [`competitor-analysis`](../skills/competitor-analysis/SKILL.md) | Ada karya pembanding yang relevan | Peluang pembeda dan dasar perbandingan |
| [`leaderboard-analysis`](../skills/leaderboard-analysis/SKILL.md) | Ada papan peringkat untuk bounty atau rubrik yang sama | Catatan peringkat, cakupan, dan keterbatasan |
| [`execution-planning`](../skills/execution-planning/SKILL.md) | Setelah format dan syarat cukup jelas | Urutan pengerjaan, strategi, dan rencana cadangan |
| [`acceptance-criteria`](../skills/acceptance-criteria/SKILL.md) | Sebelum menyerahkan brief | Kriteria yang bisa dibuktikan pada kandidat |

## Susun handoff

1. Cocokkan bounty aktif dengan shortlist. Catat aturan yang berpengaruh pada format karya, syarat akun, tenggat, bukti, dan jalur pengiriman. Gunakan sumber dengan cakupan yang sesuai.
2. Tuliskan tiap syarat wajib sekali di `requirements` dengan `id`, `description`, `source`, `method`, dan `kind`. Gunakan `artifact` untuk hasil karya, `transcript` untuk rekaman proses wajib, dan `evidence` untuk bukti lain. Letakkan preferensi dan aspirasi kompetitif di brief.
3. Pilih strategi sesuai kemampuan, waktu, dan biaya. Jika kompetitor atau leaderboard tidak terbuka, catat keterbatasannya. Lanjutkan dengan strategi berbasis brief jika data kompetisi bukan syarat material.
4. Isi `acceptance_criteria` dengan kondisi yang dapat dicek. Di Markdown `brief`, jelaskan tujuan, format hasil, urutan pengerjaan, ID syarat, cara validasi, sumber, dan batasan. `submission_channel` harus mengacu ke jalur yang diketahui. Pada kondisi terhambat, gunakan keterangan yang jujur bila kanal belum terverifikasi.
5. Gunakan `PROCEED` dengan minimal satu requirement dan satu acceptance criterion jika rencana bisa dijalankan. Pakai `BLOCKED` bila sumber penting atau aturan yang saling bertentangan belum teratasi. Pakai `REJECT` untuk hambatan yang sudah pasti membuat peluang tidak layak.

Sertakan penyebab dan langkah pembuka di `reason` serta `limitations` saat terhambat. [Data research contoh](../../rooms/example-bounty/research.json) · [Brief contoh](../../rooms/example-bounty/brief.md)

Periksa aturan rekaman sebelum build. Bila sesi wajib, masukkan syarat kind transcript, cakupan sesi induk dan aturan bundling. Jika bukti wajib mustahil dikumpulkan, laporkan BLOCKED. Gunakan room.controls.instruction untuk preferensi operator dalam batas policy.
