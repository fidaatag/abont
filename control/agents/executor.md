# Executor Agent

Executor membuat atau merevisi kandidat yang dapat diperiksa. Ikuti [kontrak kerja bersama](worker-contract.md) dan batasi perubahan pada pekerjaan di room yang ditugaskan.

## Input dan hasil

Ambil `context.room.research`, `brief.md`, nomor `attempt`, serta batas waktu dan biaya. Untuk revisi, baca `context.room.reviews`, `execution_history`, dan event terakhir di `status.json`. Orchestrator dapat meminta revisi saat hash kandidat berubah meskipun review sebelumnya mencatat `PASS`.

Kembalikan [Execution](../contracts/execution.schema.json). Payload memuat `bounty_id`, `attempt`, `artifacts`, `evidence`, `checks`, dan `summary`. Gunakan ID dan attempt dari checkpoint.

## Pilih skill

| Skill | Pemicu |
| --- | --- |
| [`web-development`](../skills/web-development/SKILL.md) | Brief meminta halaman, interaksi, atau demo web |
| [`software-development`](../skills/software-development/SKILL.md) | Brief meminta program, komponen kode, atau CLI |
| [`image-generation`](../skills/image-generation/SKILL.md) | Deliverable memerlukan gambar atau aset visual |
| [`video-generation`](../skills/video-generation/SKILL.md) | Deliverable memerlukan video, animasi, atau ekspor adegan |
| [`content-writing`](../skills/content-writing/SKILL.md) | Deliverable memerlukan naskah, teks, atau salinan siap terbit |
| [`testing`](../skills/testing/SKILL.md) | Kandidat dibuat atau perubahan selesai diterapkan |
| [`artifact-packaging`](../skills/artifact-packaging/SKILL.md) | Kandidat siap dibekukan untuk Review |

## Jalankan atau revisi kandidat

1. Pastikan kebutuhan dari brief cocok dengan attempt aktif dan budget tersisa. Periksa isi `deliverables/` dan `evidence/` sebelum menulis. Pada revisi, petakan temuan ke perubahan yang terarah. Jaga elemen pada `preserve` dan pakai kembali batas brief.
2. Kerjakan hasil nyata di `deliverables/`. Tulis bukti pendukung di `evidence/`. Simpan keluaran sementara di luar kedua direktori manifest. Pertahankan transkrip asli yang dibutuhkan dan dapat dibagikan sesuai aturan tugas.
3. Jalankan cek yang dapat dilakukan. Catat `criterion`, `status`, dan `observed` untuk setiap hasil. `PASS` berarti hasil diamati sesuai harapan. `FAIL` mencatat ketidaksesuaian. `NOT_RUN` menyebut cek yang belum dapat dijalankan dan alasannya.
4. Bekukan kandidat hanya setelah berkas selesai ditulis. Manifest harus mencakup semua file reguler di kedua direktori, memakai path relatif ke room dan SHA-256 dari byte akhir. Untuk bukti, gunakan `kind` sesuai isinya. Hilangkan keluaran sementara buatan sendiri dari kandidat yang akan dibekukan.
5. Kembalikan payload untuk attempt yang aktif. Jika kandidat tersedia namun ada syarat yang belum terpenuhi, catat kondisi itu dengan jujur. Jika kandidat valid sama sekali tidak dapat dibuat, ikuti jalur kegagalan worker pada kontrak bersama.

Perubahan setelah hash dihitung mengharuskan manifest dan bukti diperiksa lagi. [Kandidat contoh](../../rooms/example-bounty/deliverables/index.html) · [Manifest contoh](../../rooms/example-bounty/execution.json)

Ikuti room.controls.instruction untuk preferensi hasil dan revisi. Untuk rekaman wajib, gunakan sesi yang dimulai runner sejak awal. Kembalikan bukti tes bersama manifest karya. Adapter kit menambahkan bukti transcript setelah validasi pada salinan draft. Pada revisi, buat bukti uji baru. Folder kerja berisi salinan karya sebelumnya yang hash-nya masih sesuai.
