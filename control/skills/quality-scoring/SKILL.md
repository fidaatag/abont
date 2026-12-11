---
name: quality-scoring
description: "Beri enam nilai kualitas 0–100 untuk kandidat MakeFun berdasarkan policy dan observasi. Gunakan sebelum Review menentukan apakah skor berbobot mencapai ambang."
---

# Hitung dasar skor kualitas

## Masukan

Ambil `context.quality.weights`, `minimum_quality_score`, brief, hasil uji, dan observasi pembanding jika tersedia.

## Langkah

1. Isi semua key `scores` yang diwajibkan. Tidak ada satu nilai agregat yang dapat menggantikan nilai per dimensi.

| Key | Dasar penilaian |
| --- | --- |
| `requirement_compliance` | Cakupan dan ketepatan terhadap kriteria brief |
| `functional_quality` | Keandalan fungsi yang diamati |
| `creativity_originality` | Kejelasan dan relevansi pendekatan yang khas |
| `visual_presentation` | Keterbacaan, penyajian, dan konsistensi format |
| `competitive_advantage` | Pembeda dibanding bukti yang tersedia |
| `submission_readiness` | Kesiapan paket, format, dan bukti untuk diajukan |

2. Gunakan nilai yang dapat dijelaskan dari bukti. Catat keterbatasan di `limitations` jika dimensi tertentu hanya dapat dinilai dari proxy atau cek terbatas.
3. Kalikan nilai tiap dimensi dengan bobot policy, bagi 100, lalu jumlahkan. Bandingkan dengan ambang sebelum pembulatan tampilan. Orchestrator menghitung ulang total dan menyimpan nilai agregat.
4. Periksa syarat wajib secara terpisah lewat [requirements-validation](../requirements-validation/SKILL.md). Gunakan keduanya untuk menentukan hasil Review.

## Contoh

Bobot 30, 20, 20, 15, 10, dan 5 dengan nilai 100, 85, 65, 70, 60, dan 100 menghasilkan 81,5. Dengan ambang 85 dan semua syarat lulus, hasilnya `REVISE`. [Policy kualitas](../../policies/quality.json) · [Review contoh](../../../rooms/example-bounty/reviews/review-001.json)
