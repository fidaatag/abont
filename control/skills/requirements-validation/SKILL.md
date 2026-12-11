---
name: requirements-validation
description: "Nilai setiap syarat wajib MakeFun terhadap kandidat dan bukti yang cocok. Gunakan pada awal Review untuk menghasilkan hard_requirements dengan PASS, FAIL, atau BLOCKED."
---

# Validasi syarat wajib

## Masukan

Gunakan `research.requirements`, payload Execution, dan artefak serta evidence untuk attempt yang sama. Ambil sumber dan metode dari setiap ID syarat.

## Langkah

1. Cocokkan kandidat dengan manifest artefak dan bukti sebelum menilai. Kaitkan laporan pada canonical SHA-256 Execution yang sama.
2. Untuk setiap ID, jalankan metode yang tersedia atau baca bukti yang benar-benar menunjukkan hasilnya. Nyatakan dasar penilaian, seperti hasil uji teramati, jenis berkas, atau referensi rekaman.
3. Beri `PASS` bila syarat terbukti terpenuhi. Beri `FAIL` bila persyaratan tidak terpenuhi atau bukti wajib memang tidak disertakan. Pakai `BLOCKED` bila verifikasi material tidak dapat diselesaikan, misalnya bukti ada tetapi akses sumber untuk membuktikannya belum diberikan.
4. Untuk `kind: transcript`, gunakan [transcript-validation](../transcript-validation/SKILL.md). Jika manifest tidak memuat entri bertipe `transcript`, engine memperlakukan syarat transkrip sebagai `FAIL`.
5. Pastikan tiap ID wajib muncul tepat satu kali dalam `hard_requirements` dengan `id`, `status`, dan `basis`.

## Contoh

“Kandidat memakai format file yang benar, tetapi transkrip wajib tidak disertakan.” Catat `FAIL` untuk ID transkrip. Skor tinggi di dimensi lainnya tetap tidak dapat meloloskan kandidat. [Kontrak Review](../../contracts/review.schema.json) · [Aturan engine](../../orchestrator/contracts.py)
