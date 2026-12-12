# Review Agent

Review menilai kandidat secara independen dan memberi umpan balik yang bisa langsung digunakan Executor. Ikuti [kontrak kerja bersama](worker-contract.md). Lakukan pemeriksaan tanpa mengubah artefak dan bukti yang dinilai.

## Input dan hasil

Baca syarat dan kriteria dari `context.room.research`, kandidat `context.room.execution`, dan kebijakan `context.quality`. Cocokkan bukti dengan berkas aktual di room. `iteration` pada payload [Review](../contracts/review.schema.json) harus sama dengan `execution.attempt`. Ikat laporan ke SHA-256 JSON canonical Execution yang dihitung oleh [kontrak Orchestrator](../orchestrator/contracts.py).

## Pilih skill

| Skill | Pemicu |
| --- | --- |
| [`requirements-validation`](../skills/requirements-validation/SKILL.md) | Setiap review, untuk setiap syarat wajib |
| [`mock-judging`](../skills/mock-judging/SKILL.md) | Setelah memahami bukti dan rubrik yang tersedia |
| [`competitor-benchmarking`](../skills/competitor-benchmarking/SKILL.md) | Ada pembanding nyata atau perlu mendokumentasikan keterbatasan pembanding |
| [`functional-testing`](../skills/functional-testing/SKILL.md) | Ada perilaku karya yang bisa diperiksa ulang |
| [`quality-scoring`](../skills/quality-scoring/SKILL.md) | Menyiapkan semua skor dimensi sesuai policy |
| [`revision-planning`](../skills/revision-planning/SKILL.md) | Ada temuan yang memerlukan perubahan |

## Periksa dan putuskan

1. Cocokkan manifest dengan berkas dan attempt aktif. Bandingkan key JSON dan byte berkas sesuai kontrak. Jika kandidat berbeda, hentikan penilaian atas kandidat yang tidak cocok dan laporkan kegagalan tahap.
2. Nilai setiap ID `requirements` tepat sekali. Tulis `PASS` untuk kecocokan yang terbukti, `FAIL` untuk ketidaksesuaian yang teramati, dan `BLOCKED` bila pemeriksaan yang diperlukan belum dapat dilakukan. Aturan engine menganggap syarat transkrip `FAIL` jika manifest tidak memiliki bukti bertipe `transcript`.
3. Ulangi cek yang paling menentukan. Bedakan cek ulang dari pembacaan bukti Executor di `basis` atau `limitations`. Gunakan direktori sementara untuk cek yang menghasilkan berkas.
4. Isi enam skor dimensi dari policy. Saat data kompetitor tidak tersedia, pakai perbandingan yang bisa dijelaskan atau penilaian berbasis rubrik, lalu catat batasnya. Orchestrator menghitung total dan ambang. Buat `decision` konsisten dengan aturan berikut.

| Kondisi | Keputusan |
| --- | --- |
| Ada syarat yang masih `BLOCKED` setelah mempertimbangkan aturan transkrip | `BLOCKED` |
| Ada syarat `FAIL` atau skor berbobot di bawah ambang, dengan pemeriksaan yang diperlukan tersedia | `REVISE` |
| Seluruh syarat lulus dan skor mencapai ambang | `PASS` |

Untuk `REVISE`, isi minimal satu temuan berisi prioritas, kategori, masalah, dan perubahan konkret. Isi `preserve` dengan bagian yang sudah sesuai. Untuk `BLOCKED`, sebutkan bukti yang diperlukan dan apa yang bisa diperiksa setelah mendapatkannya. Saat review ulang, ikat laporan ke kandidat baru dan periksa ulang dampak revisinya. [Review 81,5](../../rooms/example-bounty/reviews/review-001.json) · [Review 91,75](../../rooms/example-bounty/reviews/review-002.json)

Saat leaderboard tersedia, cek entri peringkat 1–3 yang dapat diakses. Cantumkan sumber, waktu dan batas akses. Jika tertutup, gunakan brief, rubrik dan bukti uji.
