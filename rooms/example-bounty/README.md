# Contoh bounty · Interactive Landing Page

Satu peluang fiktif berhadiah US$10 meminta landing page interaktif dengan layout mobile dan bukti cek. Scout menilai peluang cukup feasible tanpa biaya tambahan. Research memilih tema observatorium dan mendefinisikan dua syarat wajib.

## Baca per tahap

| Tahap | File dan hal yang bisa diperiksa |
| --- | --- |
| Penemuan | [Peluang](opportunity.json) dan [shortlist](scout.json) menunjukkan ID, perkiraan waktu, hadiah, serta sumber sintetis. |
| Riset | [Research](research.json) dan [execution brief](brief.md) memuat syarat `AC-01` dan `AC-02`. |
| Eksekusi | [Kandidat aktif](deliverables/index.html) adalah HTML hasil revisi. [Bukti](evidence/markup.txt) adalah cek markup statis. [Execution](execution.json) mencatat hash keduanya. |
| Penilaian pertama | [Review pertama](reviews/review-001.json) menghasilkan 81,5 dan meminta interaksi lebih spesifik. |
| Penilaian kedua | [Review kedua](reviews/review-002.json) menghasilkan 91,75 dan `PASS`. Kandidat mempertahankan viewport serta kontrol native. |
| Pengiriman | [Intent](submission.json) dan [receipt](receipt.json) terikat ke hash eksekusi yang sama pada mode simulasi. |
| Hasil | [Status](status.json), [log](logs/events.jsonl), dan [hasil fiktif](result.json) memperlihatkan tahap akhir `COMPLETED`. |

## Isi setiap folder

- `deliverables/` memuat satu HTML mandiri. Buka di browser untuk melihat interaksi final. `evidence/` menyimpan hasil cek markup yang disebut dalam execution.
- `executions/` memuat snapshot [attempt pertama](executions/execution-001.json) dan [attempt kedua](executions/execution-002.json). File aktif cocok dengan attempt kedua. Artefak pertama dapat dibuat ulang dengan berhenti setelah attempt pertama pada workspace baru.
- `reviews/` menyimpan skor, hasil syarat wajib, dan kaitan hash dari setiap attempt. `logs/` menyimpan urutan event checkpoint sampai hasil akhir.

Angka review adalah nilai simulator. Bukti yang disimpan hanya mendukung cek markup statis. Hasil dan receipt fiktif ini digunakan agar alur dapat diperiksa tanpa akun atau koneksi MakeFun.

## Ulangi secara lokal

Ikuti [simulasi README utama](../../README.md#coba-simulasi-lokal) untuk membuat salinan baru pada workspace lokal. Gunakan `tick` beberapa kali untuk membuka tiap state, atau `run` untuk memproses seluruh antrean yang siap.
