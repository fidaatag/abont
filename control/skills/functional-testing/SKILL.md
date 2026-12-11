---
name: functional-testing
description: "Ulangi cek fungsi yang menentukan pada kandidat MakeFun dari perspektif Reviewer. Gunakan untuk mengonfirmasi alur pengguna, hasil program, atau langkah penting pada bukti Executor."
---

# Uji fungsi secara independen

## Masukan

Baca kriteria, langkah menjalankan dari brief atau bukti Execution, path kandidat, dan perilaku yang diduga gagal atau perlu dikonfirmasi.

## Langkah

1. Pilih cek yang memengaruhi syarat wajib atau skor fungsi. Mulai dari entry point yang akan digunakan juri atau penerima.
2. Jalankan alur utama dan satu kasus tepi yang relevan jika alat tersedia. Gunakan kandidat yang sama. Jalankan operasi yang dapat menulis berkas dari salinan di ruang sementara agar manifest tetap utuh.
3. Catat langkah yang benar-benar dijalankan, kondisi, dan hasilnya. Bandingkan dengan catatan Executor. Jika hasil berbeda, sertakan cara reproduksi dan perbedaan environment yang teramati.
4. Bila hanya bisa membaca bukti Executor, bedakan bukti itu dari pemeriksaan sendiri. Jika unjuk fungsi penting belum dapat diperiksa, jelaskan batasnya pada `basis` atau `limitations`.
5. Sampaikan dampaknya ke [requirements-validation](../requirements-validation/SKILL.md), [quality-scoring](../quality-scoring/SKILL.md), atau [revision-planning](../revision-planning/SKILL.md).

## Contoh

Cek markup dapat membuktikan elemen disclosure ada. Cek browser dan keyboard diperlukan untuk mengklaim bahwa kontrol bereaksi pada interaksi yang diperiksa. [Bukti cek markup contoh](../../../rooms/example-bounty/evidence/markup.txt)
