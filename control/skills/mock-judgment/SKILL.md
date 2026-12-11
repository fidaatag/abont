---
name: mock-judgment
description: "Jalankan review independen dengan syarat wajib, enam skor berbobot, dan feedback revisi. Gunakan pada kandidat MakeFun yang sudah punya manifest dan bukti."
---

# Mock judgment dan rencana revisi

Baca research, output Execution, dan [kebijakan kualitas](../../policies/quality.json). Gunakan ID persyaratan dan hash eksekusi yang aktif.

1. **mock-judging.** Validasi semua hard requirement. Bukti transkrip harus berasal dari sesi dan tipe yang diminta. Gunakan [validation](../validation/SKILL.md) untuk menelusuri bukti.
2. **quality-scoring.** Beri score 0–100 untuk requirement compliance, functional quality, creativity and originality, visual and presentation, competitive advantage, dan submission readiness. Orchestrator mengalikan nilai dengan bobot dan membandingkan jumlahnya dengan ambang.
3. Jika kompetitor belum dapat diakses, catat keterbatasan dan basis penilaian yang benar-benar tersedia. Skor adalah estimasi review.
4. **revision-planning.** Jika perlu revisi, isi severity, kategori, masalah dengan lokasi, perubahan yang diharapkan, dan daftar `preserve`. Prioritaskan masalah yang mencegah lolos.
5. Kembalikan [kontrak Review](../../contracts/review.schema.json). `PASS` memerlukan seluruh hard requirement dan skor yang cukup. `REVISE` meminta aksi yang bisa dikerjakan. `BLOCKED` menjelaskan bukti yang belum bisa dinilai.

[Contoh review pertama](../../../rooms/example-bounty/reviews/review-001.json) menunjukkan bagaimana skor 81,5 memicu revisi walaupun dua syarat wajib terpenuhi.
