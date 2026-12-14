# Kebijakan otomatisasi

Kebijakan berupa JSON yang dibaca pada awal proses CLI. Gunakan `--policies PATH` untuk memuat satu direktori lain berisi ketiga file wajib dan, bila diperlukan, `runtime.json` untuk [pemilihan model](../adapters/README.md#model-per-peran). Pakai direktori yang sama pada setiap pemanggilan CLI dan proses Telegram. Simpan salinan konfigurasi yang dipakai dalam backup operasional atau catatan deployment.

| File | Batas dan efek |
| --- | --- |
| [`budget.json`](budget.json) | Maksimal revisi, batas waktu dan biaya, deadline buffer, timeout worker, backoff, serta berapa kali receipt perlu dicari. |
| [`quality.json`](quality.json) | Ambang 85 dan enam bobot total 100%. Syarat wajib diperiksa bersama skor. |
| [`submission.json`](submission.json) | `simulation` atau `live`. Live dapat meminta persetujuan `per-room` atau berjalan di bawah persetujuan kebijakan workspace. |

## Contoh perhitungan

Pengerjaan 30 menit dan tiga revisi masing-masing 15 menit memberi estimasi 75 menit. Empat review terjadi jika setiap percobaan diperiksa. Dengan reward US$10 dan biaya US$0, estimasi reward per jam jika menang adalah US$8 untuk waktu pengerjaan tersebut. Waktu Scout, Research, Review, dan Submitter dapat menambah durasi nyata.

Batas mesin `max_execution_time_minutes` berjalan sejak masuk `EXECUTING` dan mencakup waktu yang lewat selama review, revisi, dan menunggu sebelum send. `max_cost_usd` mengatur biaya tambahan yang dilaporkan worker. Adapter menerima anggaran tersisa dan bertanggung jawab menghentikan operasi berbayar di luar batas. Waktu dan biaya yang provider gunakan sendiri perlu dipantau lewat mekanisme kuota provider.

## Mode dan persetujuan

Mode awal `simulation` memakai bukti sintetis. Mode disimpan saat room didaftarkan. Gunakan workspace lain untuk berpindah dari simulasi ke live. Mode `live` memerlukan runner dan transport yang dikonfigurasi. `live_approval: per-room` mengikat persetujuan operator ke hash eksekusi. Mode kebijakan `policy` cocok untuk workspace yang kriterianya sudah disetujui pemilik. Batas waktu, kecocokan manifest, dan review tetap berlaku. [Panduan pemasangan](../adapters/README.md)

Mode manual, semi-auto dan auto mengatur kapan pekerjaan maju. “Garap A” berhenti di preview di ketiganya. “Garap A sampai submit” memberi izin eksplisit. Jika sudah melihat preview, gunakan /submit dengan versi yang tepat. Setiap keputusan live melalui chat memerlukan ID approval. Impor live lewat add atau discover berhenti di preview.

Tetapkan `account_id` di submission.json untuk workspace live sebelum membuat mandat. Gunakan identitas akun tujuan tanpa kredensial. ID ini ikut dalam hash kebijakan. Adapter tetap bertanggung jawab memverifikasi akun yang benar-benar aktif. Perubahan kebijakan dapat menahan mandat lama.
