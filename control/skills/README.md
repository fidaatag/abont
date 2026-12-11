# Skill MakeFun Control

Gunakan skill sesuai jenis tugas. Satu folder memuat satu `SKILL.md` yang bisa dibaca wrapper Hermes atau dimuat pada runtime yang mendukung format Agent Skills. Folder di bawah `control/skills/` adalah lokasi standar repo ini. Pilih skill lewat rujukan pada definisi peran atau daftarkan lokasi tersebut pada konfigurasi runtime yang dipakai.

| Skill | Digunakan oleh | Prosedur yang tercakup |
| --- | --- | --- |
| [Discovery](discovery/SKILL.md) | Scout | bounty-discovery, initial-analysis, reward-assessment, feasibility-check, bounty-filtering |
| [Research](research/SKILL.md) | Research | deep-research, requirements-extraction, execution-planning, acceptance-criteria |
| [Competitor analysis](competitor-analysis/SKILL.md) | Research, Review | competitor-analysis, leaderboard-analysis, competitor-benchmarking |
| [Development](development/SKILL.md) | Executor | web-development, software-development, artifact-packaging |
| [Media generation](media-generation/SKILL.md) | Executor | image-generation, video-generation, content-writing |
| [Mock judgment](mock-judgment/SKILL.md) | Review | mock-judging, quality-scoring, revision-planning |
| [Validation](validation/SKILL.md) | Executor, Review, Submitter | testing, requirements-validation, functional-testing, transcript-validation, evidence-validation |
| [Submission](submission/SKILL.md) | Submitter | submission-preflight, makefun-submit, submission-reconciliation |

## Menulis skill baru

Pilih satu kelompok pekerjaan yang memiliki input dan output teramati. Gunakan frontmatter YAML `name` dan `description`. Samakan nama dan folder, sebutkan pemicu pada deskripsi, dan tulis langkah, batas, serta bentuk hasil pada isi. Rujuk skema atau contoh jika diperlukan. Saat memperbarui skill, periksa bahwa contoh normal dan satu kasus terhambat masih menghasilkan handoff yang valid. [Spesifikasi Agent Skills](https://agentskills.io/specification)
