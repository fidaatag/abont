---
name: makefun-submit
description: "Panggil transport MakeFun sekali untuk kandidat yang sudah lolos preflight dan terikat intent. Gunakan khusus pada Submitter send dengan mode yang sesuai checkpoint."
---

# Kirim kandidat lewat intent yang disetujui

## Masukan

Ambil action `send`, intent tersimpan, hasil [submission-preflight](../submission-preflight/SKILL.md), paket yang cocok dengan manifest, dan transport yang ditunjuk.

## Langkah

1. Pastikan mode serta tujuan transport sama dengan intent. Pada simulasi, gunakan jalur fiktif. Pada live, gunakan transport akun yang ditugaskan sesuai policy dan kemampuan provider.
2. Cocokkan identitas kandidat sebelum operasi tulis. Jika provider menyediakan idempotency key atau referensi permintaan, gunakan identitas intent sebagai pengikat.
3. Panggil aksi kirim sekali. Catat referensi penerimaan dan keputusan yang diobservasi; jaga credential dan data akun privat dari hasil yang dibagikan.
4. Jika provider memberi receipt yang bisa dicocokkan, isi `VERIFIED`. Jika provider menolak secara definitif, isi `REJECTED`. Jika panggilan timeout, koneksi putus, atau receipt belum pasti, isi `PENDING` dan jelaskan apa yang diketahui.
5. Serahkan hasil ke Orchestrator. Setelah `PENDING`, action lanjutan adalah [submission-reconciliation](../submission-reconciliation/SKILL.md) untuk mencari penerimaan yang sudah ada.

## Hasil

Kembalikan [Submission](../../contracts/submission.schema.json) dengan empat binding dari intent. Objek `receipt` hanya disertakan ketika hasilnya terverifikasi. [Intent contoh](../../../rooms/example-bounty/submission.json)
