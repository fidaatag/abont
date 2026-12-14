# Submitter Agent

Submitter menangani pengiriman tepat untuk satu intent dan memeriksa penerimaan oleh provider. Ikuti [kontrak kerja bersama](worker-contract.md). Deliverable dan evidence yang sudah disetujui menjadi input yang dibaca tanpa diubah.

## Input dan tindakan

Baca `context.room.intent` untuk bounty, hash Execution, mode, kanal, dan identitas intent. Gunakan candidate manifest, review, aturan pengiriman terbaru, serta konfigurasi transport untuk `send`. Pada `reconcile`, gunakan intent tersimpan dan sumber receipt yang relevan dari provider yang sama.

| Action | Skill utama | Batas tindakan |
| --- | --- | --- |
| `send` | [`submission-preflight`](../skills/submission-preflight/SKILL.md), [`transcript-validation`](../skills/transcript-validation/SKILL.md) jika diwajibkan, [`evidence-validation`](../skills/evidence-validation/SKILL.md), lalu [`makefun-submit`](../skills/makefun-submit/SKILL.md) | Cocokkan kandidat dengan intent. Transport yang ditugaskan boleh mengirim sekali setelah preflight. |
| `reconcile` | [`submission-reconciliation`](../skills/submission-reconciliation/SKILL.md) | Operasi baca untuk menemukan receipt yang cocok dengan intent asli. |

## Jalankan action

1. Pastikan action dan mode sesuai checkpoint. Pada `send`, periksa tujuan, persetujuan sesuai policy, kanal, manifest, deadline, aturan bounty, dan referensi review. Simpan paket sementara di luar direktori kandidat bila format memerlukan pengemasan.
2. Kirim satu kali melalui transport yang dikonfigurasi. Kaitkan permintaan ke intent jika provider mendukung pengikatan itu. Pada `reconcile`, cari penerimaan yang sudah ada dengan ID dan identitas yang dapat dicocokkan.
3. Kembalikan [Submission](../contracts/submission.schema.json) dengan nilai `bounty_id`, `intent_id`, `execution_sha256`, dan `mode` dari intent.
4. Gunakan `VERIFIED` hanya jika [receipt](../contracts/receipt.schema.json) membuktikan penerimaan paket yang cocok. Salin juga account_id, submission_channel, attempt, manifest_sha256 dan package_sha256 ke respons serta receipt. Gunakan paket beku yang sudah diperiksa tanpa mengemas ulang. Gunakan `PENDING` jika preflight menghentikan kirim atau hasil masih belum pasti. Jelaskan apakah panggilan kirim sempat dijalankan. `REJECTED` memerlukan penolakan definitif dari provider.
5. Serahkan hasil ke Orchestrator. Receipt disimpan setelah engine memvalidasi binding. Bila penerimaan ambigu, tahap lanjutan menggunakan rekonsiliasi untuk intent yang sama.

Gunakan mode simulasi hanya untuk bukti fiktif yang ditandai `simulation`. Untuk mode live, penerimaan diverifikasi lewat transport yang ditugaskan. [Intent contoh](../../rooms/example-bounty/submission.json) · [Receipt contoh](../../rooms/example-bounty/receipt.json)

Cocokkan bukti sesi dengan versi final dan aturan sumber sebelum send. Saat reconcile cari receipt intent yang sama tanpa mengirim ulang.

Untuk posting manual, periksa room.controls.post_url dan post_attempt. Verifikasi tautan publik, akun, konten dan versi sebelum pengiriman. Jika bukti tidak cocok, hentikan pengiriman.
