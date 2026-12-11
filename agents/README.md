# Panduan peran agent

Folder ini menyimpan kontrak peran yang bisa dibaca manusia, Codex, atau AI lain. Gunakan satu file per tahap. Profil yang dimuat Codex tersedia di [`.codex/agents/`](../.codex/agents/README.md) dan menunjuk panduan di sini.

| Peran | Baca ketika | Dokumen utama yang ditulis |
| --- | --- | --- |
| [Analyst](analyst.md) | Brief baru, persyaratan berubah, atau hambatan perlu dianalisis | `analysis.md`. Perbarui `brief.md` jika ada klarifikasi dari sumber. |
| [Executor](executor.md) | Rencana siap atau Reviewer meminta perbaikan pada artefak | `project/` dan `work.md` |
| [Reviewer](reviewer.md) | Revisi sudah dikunci dan bukti siap diperiksa | `review.md` |

## Menyerahkan tugas ke agent

Sertakan path ABONT, path room, peran, tahap, revisi jika sudah ada, serta hasil yang diharapkan. Untuk review yang independen, gunakan sesi terpisah jika tersedia. Berikan sumber brief, kandidat, dan bukti. Bila satu orang atau sesi merangkap Executor dan Reviewer, catat siapa yang menjalankan cek dan bagaimana review dilakukan.

Saat hasil kembali, cocokkan file yang ditulis dengan kewenangan peran. Cek bersama [siklus kerja](../docs/lifecycle.md) sebelum mengubah status room.

## Memelihara folder ini

Pakai [panduan penulisan](../docs/authoring.md) saat menambah peran. Letakkan prosedur yang dibutuhkan beberapa peran di skill yang relevan. Perbarui pemetaan profil Codex jika nama, masukan, atau tugas sebuah peran berubah.
