---
name: mock-judging
description: "Nilai deliverable MakeFun dari sudut pandang juri berdasarkan brief, rubrik, dan bukti. Gunakan pada Review untuk menggabungkan hasil hard requirements, skor, dan keterbatasan menjadi keputusan."
---

# Lakukan penilaian simulasi

## Masukan

Baca rubrik bounty, brief, manifest kandidat, dan policy kualitas. Ambil hasil dari [requirements-validation](../requirements-validation/SKILL.md) supaya syarat wajib dapat dinilai terpisah dari kualitas.

## Langkah

1. Buka karya sebagaimana juri akan menerimanya. Temukan bagian yang menarik, bagian yang membingungkan, dan hambatan yang terlihat saat membuka hasil atau membaca instruksi.
2. Nilai berdasarkan kriteria bounty. Gunakan [functional-testing](../functional-testing/SKILL.md) untuk bukti fungsi dan [competitor-benchmarking](../competitor-benchmarking/SKILL.md) bila ada karya relevan yang bisa dilihat.
3. Beri skor per dimensi melalui [quality-scoring](../quality-scoring/SKILL.md). Nyatakan asumsi dan bagian yang hanya didukung cek statis atau observasi terbatas.
4. Tentukan keputusan sesuai gate. `BLOCKED` berlaku bila ada syarat yang belum dapat diperiksa setelah aturan transkrip diterapkan. `REVISE` berlaku ketika ada syarat gagal atau skor kurang. `PASS` memerlukan semua syarat lulus dan skor mencapai ambang policy.
5. Saat meminta revisi, gunakan [revision-planning](../revision-planning/SKILL.md) untuk menuliskan masalah dan perubahan yang bisa dilakukan.

## Hasil

Serahkan payload [Review](../../contracts/review.schema.json). Skor adalah hasil simulasi penilaian atas bukti yang tersedia. [Contoh penilaian 81,5](../../../rooms/example-bounty/reviews/review-001.json)

Gunakan tiga peringkat teratas yang terlihat sebagai pembanding. Catat entri yang benar-benar dibuka serta keterbatasannya. Saat leaderboard tertutup, nilai berdasarkan rubrik, brief, dan bukti tes.
