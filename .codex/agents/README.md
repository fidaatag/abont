# Profil custom agent Codex

Masing-masing TOML mendefinisikan satu profil. Codex memakai `name` untuk memilih profil, `description` untuk menjelaskan fungsinya, dan `developer_instructions` untuk memuat instruksi peran.

| Nama profil | File | Panduan kerja |
| --- | --- | --- |
| `abont_analyst` | [abont-analyst.toml](abont-analyst.toml) | [Analyst](../../agents/analyst.md) |
| `abont_executor` | [abont-executor.toml](abont-executor.toml) | [Executor](../../agents/executor.md) |
| `abont_reviewer` | [abont-reviewer.toml](abont-reviewer.toml) | [Reviewer](../../agents/reviewer.md) |

Contoh penugasan untuk sesi induk di akar ABONT.

> Delegasikan pengecekan kandidat di room `/path/ke/room` ke `abont_reviewer`. Minta ia memeriksa revisi yang disebut di work.md terhadap brief, lalu laporkan keputusan dan bukti yang dipakai.

Saat mengubah profil, baca TOML dengan parser dan cocokkan nama pada tabel, prompt, serta panduan yang dirujuk. Aturan tahap yang berlaku lintas AI ditulis di panduan peran. Profil tinggal mengikat peran itu ke Codex.
