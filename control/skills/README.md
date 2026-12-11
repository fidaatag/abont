# Skill MakeFun Control

Ada **29 skill** yang mengikuti peta di [README utama](../../README.md#lima-agent-dan-skill-masing-masing). Masing-masing memiliki `SKILL.md` sendiri dengan pemicu, masukan, langkah, dan hasil. Delapan kelompok di halaman ini memudahkan pencarian.

## Pilih berdasarkan penugasan

Mulai dari [definisi agent](../agents/README.md). Baca skill inti untuk action yang sedang diberikan, lalu buka skill kondisional jika jenis deliverable atau syarat bukti memerlukannya. Misalnya, Executor yang mengerjakan landing page membuka `web-development`, `testing`, dan `artifact-packaging`. Skill produksi video dipakai bila brief memang meminta video.

| Kelompok | Skill | Dipakai oleh |
| --- | --- | --- |
| Discovery | [bounty-discovery](bounty-discovery/SKILL.md) · [initial-analysis](initial-analysis/SKILL.md) · [reward-assessment](reward-assessment/SKILL.md) · [feasibility-check](feasibility-check/SKILL.md) · [bounty-filtering](bounty-filtering/SKILL.md) | Scout |
| Research | [deep-research](deep-research/SKILL.md) · [requirements-extraction](requirements-extraction/SKILL.md) · [execution-planning](execution-planning/SKILL.md) · [acceptance-criteria](acceptance-criteria/SKILL.md) | Research |
| Competitor analysis | [competitor-analysis](competitor-analysis/SKILL.md) · [leaderboard-analysis](leaderboard-analysis/SKILL.md) · [competitor-benchmarking](competitor-benchmarking/SKILL.md) | Research dan Review |
| Development | [web-development](web-development/SKILL.md) · [software-development](software-development/SKILL.md) · [artifact-packaging](artifact-packaging/SKILL.md) | Executor |
| Media dan teks | [image-generation](image-generation/SKILL.md) · [video-generation](video-generation/SKILL.md) · [content-writing](content-writing/SKILL.md) | Executor |
| Mock judgment | [mock-judging](mock-judging/SKILL.md) · [quality-scoring](quality-scoring/SKILL.md) · [revision-planning](revision-planning/SKILL.md) | Review |
| Validation | [testing](testing/SKILL.md) · [requirements-validation](requirements-validation/SKILL.md) · [functional-testing](functional-testing/SKILL.md) · [transcript-validation](transcript-validation/SKILL.md) · [evidence-validation](evidence-validation/SKILL.md) | Executor, Review, dan Submitter |
| Submission | [submission-preflight](submission-preflight/SKILL.md) · [makefun-submit](makefun-submit/SKILL.md) · [submission-reconciliation](submission-reconciliation/SKILL.md) | Submitter |

## Pakai ulang pada tahap berbeda

- Research memakai analisis kompetitor untuk memilih pembeda. Review memakai benchmarking untuk mengecek apakah pembeda kandidat dapat ditunjukkan oleh bukti.
- Executor memakai testing untuk mencatat hasil kandidat. Review memakai functional testing untuk mengulang cek fungsi yang menentukan secara independen.
- Review memakai transcript validation untuk menilai syarat wajib. Submitter menggunakannya lagi ketika memilih bukti yang harus ikut pada paket final.

Hasil skill menjadi bagian dari payload peran yang sedang dijalankan. Gunakan [kontrak kerja bersama](../agents/worker-contract.md) untuk memilih field yang tepat dan menentukan mana yang ditulis worker atau Orchestrator.

## Memelihara skill

1. Pakai satu tugas berulang per folder. Samakan nama folder dengan `name`. Tulis `description` yang menyebut tindakan dan pemicunya.
2. Jelaskan masukan minimum, langkah yang bisa dijalankan, keputusan pada kasus tepi, serta bentuk hasil. Tautkan kontrak dan contoh yang masih berlaku.
3. Periksa daftar skill pada definisi agent dan README utama setelah mengubah nama. Cek skenario yang lulus dan yang terhambat. Pastikan instruksi tetap cocok dengan kontrak dan hak tulis peran.

[Spesifikasi Agent Skills](https://agentskills.io/specification)
