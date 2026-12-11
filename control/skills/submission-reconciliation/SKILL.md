---
name: submission-reconciliation
description: "Cari penerimaan MakeFun untuk intent yang statusnya belum pasti. Gunakan pada Submitter reconcile setelah timeout, resume, atau hasil pengiriman tertunda."
---

# Rekonsiliasi receipt

## Masukan

Gunakan action `reconcile`, intent asli, mode, akun provider yang sama, serta referensi yang sudah tersedia dari upaya pengiriman.

## Langkah

1. Cari dengan operasi baca. Gunakan ID submission jika diketahui, lalu kombinasikan referensi intent, bounty, akun, hash kandidat, dan waktu untuk mengikat hasil ke permintaan.
2. Pastikan kecocokan receipt. Jika ada beberapa hasil atau metadata tidak cukup untuk membedakan karya, pertahankan status belum terverifikasi.
3. Untuk kecocokan pasti, catat `receipt_id`, `receipt_url`, `verified_at`, dan empat binding dari intent. Gunakan `VERIFIED` dengan objek receipt yang valid.
4. Gunakan `PENDING` jika provider belum memberi bukti yang cukup. Jelaskan indikator, tenggat, atau akses yang relevan. Pakai `REJECTED` hanya untuk penolakan definitif yang terikat pada intent.
5. Kembalikan payload. Orchestrator mengatur jadwal pencarian ulang dan batas percobaannya. Setiap panggilan `reconcile` tetap operasi baca, termasuk setelah restart.

## Contoh

Timeout terjadi sesudah submit. Lookup dengan intent asli menemukan receipt dan hash paket yang cocok, sehingga hasil berubah dari `PENDING` ke `VERIFIED`. [Log contoh](../../../rooms/example-bounty/logs/events.jsonl) · [Skema Receipt](../../contracts/receipt.schema.json)
