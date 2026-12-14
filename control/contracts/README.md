# Kontrak JSON

Kontrak Draft 2020-12 mendefinisikan hubungan antar-role. Dispatcher membaca satu envelope input. Worker menulis satu JSON ke stdout dengan dua field `payload` dan `cost_usd`. Orchestrator memvalidasi kontrak dan aturan lintas file, lalu menyimpan hasilnya. Field yang tidak didefinisikan ditolak oleh sebagian besar skema objek.

| Skema | Pemilik dan tujuan |
| --- | --- |
| [`opportunity.schema.json`](opportunity.schema.json) dan [`catalog.schema.json`](catalog.schema.json) | Satu peluang bersumber atau daftar impor yang dikembalikan Scout pada `discover`. |
| [`scout.schema.json`](scout.schema.json) | Shortlist dengan reward, effort, persaingan, kelayakan, keputusan, dan alasan. Room menerima keputusan untuk satu ID aktif. |
| [`research.schema.json`](research.schema.json) | Strategi, daftar syarat dengan sumber dan metode, acceptance criteria, markdown brief, dan kanal submission. |
| [`execution.schema.json`](execution.schema.json) | Manifest artefak, SHA-256 bukti, cek yang dijalankan, dan nomor attempt. |
| [`review.schema.json`](review.schema.json) | Satu keputusan untuk attempt yang sama, hard requirement, skor dimensi, isu, keterbatasan, dan bagian yang dipertahankan. |
| [`intent.schema.json`](intent.schema.json) | Identitas yang ditulis Orchestrator, hash review dan eksekusi, tujuan, waktu, serta mode pengiriman. |
| [`submission.schema.json`](submission.schema.json) dan [`receipt.schema.json`](receipt.schema.json) | Hasil adapter dan bukti penerimaan dengan binding yang sama seperti intent. |
| [`budget.schema.json`](budget.schema.json), [`quality.schema.json`](quality.schema.json), dan [`submission-policy.schema.json`](submission-policy.schema.json) | Tipe dan nilai yang diterima untuk konfigurasi operator. |

## Aturan lintas kontrak

- `bounty_id` berupa slug huruf kecil, angka, dan tanda hubung. Room yang sama menggunakan ID itu hingga laporan hasil.
- `decision` dicatat oleh worker. Status FSM ditentukan Orchestrator dari payload, anggaran, hash, dan posisi workflow.
- `execution_sha256` adalah SHA-256 JSON UTF-8 dengan key diurutkan dan pemisah tanpa spasi. Setiap hash file di manifest berasal dari byte asli berkas. Seluruh isi `deliverables/` dan `evidence/` masuk manifest. Path relatif memakai garis miring.
- Target review adalah satu laporan per nomor iterasi. Orchestrator mengisi skor agregat dan ambang yang berlaku. `hard_requirements` harus mencakup semua ID syarat tepat sekali.
- Outcome `VERIFIED` harus memuat receipt dan mengikat nilai intent yang sama. `PENDING` dan `REJECTED` hanya melaporkan hasil dan alasan.
- Waktu menggunakan RFC 3339 dengan zona waktu. Log mengikuti UTC dan berasal dari DB.

Gunakan [contoh room](../../rooms/example-bounty/README.md) untuk melihat file yang terhubung satu sama lain. Ketika menambah field wajib, perbarui seluruh runner, default, dan contoh lama yang masih dipakai.

## Kontrak fase 2

- Opportunity dapat menetapkan kit_version. Research dapat mengisi recording.scope dengan execution atau full, parent_id dan human_required. Syarat transcript tetap wajib bila requires_bundle aktif. Riwayat full dan tindakan manusia ditahan sebelum build.
- [Laporan runtime dan kit](../adapters/README.md#kontrak-proses) diperiksa di [evidence.py](../orchestrator/evidence.py). Cek lintas objek meliputi identitas sesi, versi kit, ekspor dan hash yang dihitung kembali.
- Intent baru mencakup platform, request_id, authority, policy_sha256, post_url, account_id, submission_channel, attempt, manifest_sha256 dan package_sha256. intent_id berasal dari canonical_sha atas seluruh field lain. Hash eksekusi tetap mewakili execution JSON, sedangkan hash paket dihitung dari file yang benar-benar dikirim.
- Contoh lama tetap bisa dibaca skema. Untuk intent baru, engine mewajibkan kecocokan akun, tujuan, attempt dan kedua hash pada submission maupun receipt, termasuk sesudah restart. Receipt live lama yang identitasnya tidak lengkap perlu verifikasi operator.

Paket internal memakai [format ZIP ABONT](../adapters/README.md#audit-lokal-sebelum-integrasi). Kesamaan hash arsip dengan laporan adapter saja belum cukup. Core memeriksa daftar file dan byte terhadap manifest. Metadata pengiriman MakeFun asli harus divalidasi terpisah sesuai jenis bounty.

[Identitas model fase 3](../adapters/README.md#model-per-peran) berada pada envelope proses. Skema payload peran, bukti sesi dan receipt tetap sama. Dispatcher memeriksa identitas sebelum Engine menerima payload.

[Fase 4](../adapters/README.md#keputusan-dan-notifikasi) menambahkan judul dan keputusan `authorize` ke konteks operator. Keputusan Telegram mengikat `ap-ID` pada tahap, versi, paket dan policy yang relevan. Kontrak worker dan receipt tetap sama.

[Hasil kompetisi](outcome.schema.json) diterima melalui `results lookup` setelah receipt terverifikasi. Core memeriksa kecocokan dengan room dan receipt, sumber, nominal serta mata uang. [Budget](budget.schema.json) menerima interval opsional `result_check_minutes`. [Panduan adapter](../adapters/README.md#hasil-kompetisi).
