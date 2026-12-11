---
name: evidence-validation
description: "Cocokkan bukti MakeFun dengan manifest, kriteria, dan kandidat aktual. Gunakan pada review atau preflight saat evidence menjadi dasar penerimaan atau klaim pengujian."
---

# Validasi bukti kandidat

## Masukan

Gunakan manifest Execution, isi `evidence/`, artefak kandidat, dan syarat yang dibuktikan. Preflight juga memerlukan intent dan review yang sama.

## Langkah

1. Cocokkan semua path bukti dan artefak dengan manifest. Periksa SHA-256 byte akhir serta pastikan file berada di direktori kandidat yang sah.
2. Periksa makna bukti. Cari kaitan dengan ID kriteria, metode pengujian, hasil aktual, dan kandidat yang benar. Keberadaan file bukti belum membuktikan bahwa klaimnya sesuai.
3. Catat saat bukti menunjukkan kondisi terbatas, misalnya inspeksi markup alih-alih berhasil melakukan uji fungsi di browser. Gunakan [transcript-validation](../transcript-validation/SKILL.md) jika bukti berasal dari rekaman yang diwajibkan.
4. Cek apakah bukti yang akan diserahkan sesuai format, akses, dan kebutuhan penerima. Paketkan hanya materi yang diperlukan serta boleh dibagikan.
5. Jika isi kandidat atau evidence berubah, laporkan ketidaksesuaian. Ulangi pemeriksaan dari revisi yang memang disetujui sebelum meneruskan pengiriman.

## Hasil

Berikan daftar bukti yang mendukung kriteria dan alasan spesifik untuk file yang bermasalah. Temuan dapat dirujuk dalam `basis`, catatan preflight, atau `message` pada payload Submission. [Manifest contoh](../../../rooms/example-bounty/execution.json) · [Pemeriksaan manifest](../../orchestrator/contracts.py)
