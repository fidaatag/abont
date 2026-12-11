---
name: requirements-extraction
description: "Ubah aturan MakeFun yang terverifikasi menjadi syarat wajib dengan ID, sumber, jenis bukti, dan metode cek. Gunakan saat Research membentuk requirements untuk Executor dan Review."
---

# Ekstrak syarat wajib

## Masukan

Baca fakta dari [deep-research](../deep-research/SKILL.md), rubrik yang tersedia, dan batas brief. Pertahankan nama dan bagian sumber ketika bisa dirujuk.

## Langkah

1. Pisahkan syarat wajib dari preferensi kreatif dan dimensi penilaian. Masukkan hanya syarat yang wajib diverifikasi ke `requirements`. Catat preferensi terpisah di brief.
2. Ubah tiap syarat menjadi pernyataan tunggal yang dapat diperiksa. Beri ID unik dan stabil, misalnya `AC-01`. Jika syarat berbeda memerlukan bukti yang berbeda, pecah menjadi beberapa ID.
3. Isi `description` dengan kondisi yang dituntut. Isi `source` dengan rujukan yang dapat dibaca. Isi `method` dengan cara memeriksa dan hasil yang diharapkan.
4. Pilih `kind: artifact` untuk kondisi artefak, `kind: transcript` untuk rekaman proses yang diwajibkan, atau `kind: evidence` untuk bukti lainnya. Pastikan pembedaan ini sesuai cara Reviewer memeriksa syarat.
5. Jika sumber tidak cukup untuk menentukan syarat material, catat masalah itu di Research. Hindari membuat status lulus dari asumsi.

## Contoh hasil

Syarat `AC-01` dapat berbunyi “halaman memiliki kontrol disclosure yang dapat dioperasikan” dan diverifikasi lewat uji interaksi. Syarat `AC-02` dapat mewajibkan laporan cek terhadap kandidat. [Syarat contoh](../../../rooms/example-bounty/research.json) · [Kontrak Research](../../contracts/research.schema.json)
