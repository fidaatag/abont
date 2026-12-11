---
name: artifact-packaging
description: "Siapkan deliverable MakeFun dan manifest SHA-256 untuk Review. Gunakan saat Executor selesai menguji kandidat dan harus mengikat semua file hasil serta bukti ke satu attempt."
---

# Bekukan kandidat dan evidence

## Masukan

Gunakan hasil uji dari [testing](../testing/SKILL.md), format delivery pada brief, path room, dan attempt aktif.

## Langkah

1. Periksa isi `deliverables/` dan `evidence/`. Kandidat mencakup seluruh file reguler di kedua direktori. Simpan cache dan file sementara di luar keduanya. Hilangkan keluaran sementara yang berasal dari pekerjaan kamu sebelum membekukan kandidat.
2. Tinjau bahwa file yang perlu diajukan sesuai brief dan bukti hanya berisi data yang boleh dibagikan. Jika submission memerlukan paket, periksa aturan format. Paket yang dibuat kemudian oleh Submitter harus diturunkan dari kandidat yang sama.
3. Hitung SHA-256 dari byte final setiap file. Gunakan path relatif terhadap room dengan pemisah `/`, dan jangan masukkan symlink atau entri duplikat.
4. Isi `artifacts` dengan `path` dan `sha256`. Isi `evidence` dengan dua field yang sama dan `kind` sesuai isi. `transcript` dipakai untuk rekaman proses yang asli, `test` untuk bukti cek, dan `other` untuk bukti lainnya.
5. Cocokkan dua manifest dengan direktori aktual. Perubahan sesudah hashing perlu diikuti verifikasi ulang pada file yang terdampak.

## Hasil

Berikan [payload Execution](../../contracts/execution.schema.json) dengan minimal satu artefak, satu manifest per direktori, cek yang relevan, dan ringkasan perubahan. [Manifest contoh](../../../rooms/example-bounty/execution.json) · [Pemeriksaan manifest di engine](../../orchestrator/contracts.py)
