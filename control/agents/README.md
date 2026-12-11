# Lima agent MakeFun Control

Dispatcher memberikan satu peran, satu action, checkpoint, dan path yang harus dibaca. Gunakan [kontrak kerja bersama](worker-contract.md) untuk memahami format respons, kewenangan tulis, dan cara menangani input yang kurang.

| Peran | Action | Masukan paling penting | Skema hasil | File yang diproyeksikan Orchestrator |
| --- | --- | --- | --- | --- |
| [Scout](scout.md) | `discover` | Sumber katalog yang diizinkan | [Catalog](../contracts/catalog.schema.json) | Peluang yang diterima didaftarkan per room |
| [Scout](scout.md) | `run` | Peluang terpilih dan budget | [Scout](../contracts/scout.schema.json) | `scout.json` |
| [Research](research.md) | `run` | Shortlist, aturan bounty, dan kanal submission | [Research](../contracts/research.schema.json) | `research.json` dan `brief.md` |
| [Executor](executor.md) | `run` | Brief, attempt, dan catatan revisi jika ada | [Execution](../contracts/execution.schema.json) | `execution.json` dan snapshot per attempt |
| [Review](reviewer.md) | `run` | Research, Execution, artefak, evidence, dan policy | [Review](../contracts/review.schema.json) | `reviews/review-NNN.json` |
| [Submitter](submitter.md) | `send` / `reconcile` | Intent tersimpan dan transport yang ditugaskan | [Submission](../contracts/submission.schema.json) | `receipt.json` jika terverifikasi |

Pada alur normal, Scout meneruskan peluang ke Research, Research menyerahkan brief ke Executor, dan Review menilai kandidat yang dibuat. Pada alur revisi, Executor menerima temuan serta bagian yang perlu dipertahankan. Pada rekonsiliasi, Submitter menerima intent yang sama untuk operasi pencarian receipt.

## Cara memilih skill

Mulai dari tabel skill di dokumen peran. Buka skill inti untuk action yang diterima. Buka skill kondisional jika format karya, persyaratan transkrip, atau akses data kompetitor membuatnya relevan. Nama tiap skill cocok dengan folder dan frontmatter, sehingga prosedurnya bisa ditemukan tanpa membaca 29 dokumen sekaligus. [Indeks skill](../skills/README.md)

Untuk melihat hubungan antardokumen dari satu pekerjaan, mulai di [room simulasi landing page](../../rooms/example-bounty/README.md). Tinjau kontrak dan kondisi state saat mempertahankan dokumen peran.
