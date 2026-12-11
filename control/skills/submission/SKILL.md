---
name: submission
description: "Verifikasi dan kemas kandidat MakeFun yang sudah disetujui, kirim sesuai intent, atau rekonsiliasi receipt. Gunakan khusus pada tindakan send atau reconcile milik Submitter."
---

# Preflight, submit, dan rekonsiliasi

Gunakan mode, bounty, akun tujuan, review, hash eksekusi, dan [intent](../../contracts/intent.schema.json) yang tersimpan.

1. **submission-preflight.** Cek ulang sumber, tenggat, format, manifest, bukti, dan transkrip. Gunakan [validasi](../validation/SKILL.md). Siapkan paket yang berasal dari artefak yang disetujui. Jika ketentuannya berubah, laporkan dampak ke Orchestrator.
2. **makefun-submit.** Untuk tindakan `send`, pakai transport yang dikonfigurasi dan identitas intent. Jalankan operasi pengiriman sekali. Pilih mode simulasi untuk latihan.
3. **submission-reconciliation.** Untuk tindakan `reconcile`, gunakan kanal baca provider. Cari kandidat memakai ID, akun, waktu, atau hash yang tersedia. Cocokkan hasil dengan intent dan pertahankan `PENDING` sampai ada bukti yang cukup.
4. Kembalikan [kontrak Submission](../../contracts/submission.schema.json). Sertakan [receipt](../../contracts/receipt.schema.json) hanya untuk `VERIFIED`. Gunakan `REJECTED` hanya jika penolakan definitif dapat dibuktikan.

Simpan catatan kegagalan yang membantu pencarian ulang dengan aman. Ketika respons hilang, alur berikutnya tetap menggunakan intent yang sama untuk pencarian receipt.
