# Rooms

Setiap bounty mendapat satu direktori di bawah `WORKSPACE/rooms/`. Orchestrator membuat struktur dan proyeksi status. Worker mengambil file yang relevan berdasarkan tahap.

| Path | Isi dan pemilik |
| --- | --- |
| `opportunity.json` | Sumber awal dan tenggat yang dicatat ketika room didaftarkan. |
| `status.json` | Status, percobaan, biaya tercatat, tahap yang bisa dibuka kembali, dan event terakhir dari SQLite. |
| `scout.json` | Shortlist yang dihasilkan Scout. |
| `research.json` dan `brief.md` | Strategi, syarat, dan execution brief dari Research. |
| `deliverables/` | Hasil aktif yang dibuat Executor. Seluruh file masuk manifest kandidat. |
| `evidence/` | Bukti uji atau transkrip yang diwajibkan. Isi folder masuk manifest. |
| `execution.json` dan `executions/` | Kontrak eksekusi aktif dan snapshot JSON per attempt. Snapshot menyimpan metadata dan hash, sedangkan artefak aktif berada di folder hasil. |
| `reviews/` | Laporan mock judging bernomor dengan score, hard requirement, dan tindakan revisi. |
| `submission.json` dan `receipt.json` | Intent dan receipt terverifikasi ketika tersedia. |
| `logs/` dan `result.json` | Event terurut dan catatan hasil akhir. |

## Memeriksa room dari awal

Baca sumber dan brief, lalu cocokkan ID persyaratan pada eksekusi serta review. Bandingkan hash manifest dengan file kandidat yang ada. Lihat `submission.json` dan `receipt.json` untuk fase pengiriman. Cocokkan `mode` sebelum menafsirkan receipt sebagai bukti sungguhan.

Room aktual, bukti mentah, dan data sensitif disimpan lokal. [Contoh yang dilacak Git](example-bounty/README.md) memakai data fiktif. Untuk memulihkan file checkpoint, ikuti [panduan SQLite](../control/database/README.md).
