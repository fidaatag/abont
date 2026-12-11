---
name: video-generation
description: "Susun, produksi, dan periksa video atau animasi untuk bounty MakeFun. Gunakan saat Executor perlu membuat hasil dengan durasi, aspek gambar, audio, atau format ekspor tertentu."
---

# Buat deliverable video

## Masukan

Catat durasi, orientasi, resolusi, format, batas ukuran, bahasa, kebutuhan audio, dan materi yang disediakan oleh brief.

## Langkah

1. Buat urutan adegan yang menyampaikan cerita atau demonstrasi sesuai tujuan. Petakan adegan yang akan membuktikan fitur atau pesan wajib.
2. Pilih alat, aset, dan jalur ekspor yang tersedia dalam budget. Lacak aset serta izin penggunaan sesuai kebutuhan submission.
3. Hasilkan video, render dari awal sampai akhir, lalu inspeksi durasi, frame awal dan akhir, pemotongan, sinkronisasi audio, keterbacaan, dan status file final.
4. Verifikasi metadata file aktual dengan alat yang tersedia. Jika brief meminta batas ukuran, cek ukuran hasil akhir. Jika audio tidak dapat diputar di environment worker, catat batas cek tersebut.
5. Salin ekspor yang disetujui ke `deliverables/` dan taruh catatan verifikasi di `evidence/`. Pakai [artifact-packaging](../artifact-packaging/SKILL.md) setelah render selesai.

## Hasil

Berikan video final dan hanya file yang diminta. Kaitkan durasi, format, dan cek playback ke syarat yang relevan. [Skema Execution](../../contracts/execution.schema.json)
