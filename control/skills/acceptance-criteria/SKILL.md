---
name: acceptance-criteria
description: "Tulis kondisi lulus yang dapat dibuktikan untuk deliverable MakeFun. Gunakan ketika Research menghubungkan syarat wajib dengan metode uji dan bukti yang akan dibaca Reviewer."
---

# Tulis kriteria penerimaan

## Masukan

Ambil daftar `requirements`, rencana pembuatan, dan lingkungan yang realistis untuk pengujian.

## Langkah

1. Untuk setiap syarat, tentukan keadaan awal, tindakan inspeksi atau uji, dan hasil teramati yang diharapkan. Hubungkan kriteria ke ID yang sudah dibuat.
2. Nyatakan cara memeriksa output. Pilih inspeksi file untuk format, uji fungsi untuk interaksi, dan pengecekan provenance untuk bukti proses jika diwajibkan.
3. Gunakan ukuran atau batas yang ada di sumber. Jika ukuran ditetapkan sebagai metode uji internal, tandai sebagai cara menguji dan jelaskan hubungannya dengan syarat.
4. Tentukan bukti minimum yang dapat dirujuk Executor, misalnya path laporan, ringkasan output, dan langkah reproduksi. Jelaskan jika ada kondisi yang hanya dapat diuji pada environment tertentu.
5. Isi `acceptance_criteria` sebagai array kalimat jelas. Rinci pasangan ID dan uji di `brief`. Gunakan `BLOCKED` pada hasil Research jika syarat material tidak dapat diuji karena konteks resmi belum jelas.

## Contoh

“`AC-01` · Saat halaman dimuat pada viewport yang disepakati, pengguna dapat membuka catatan observasi dari kontrol disclosure. Catat metode uji dan hasil aktual.” [Data dan brief contoh](../../../rooms/example-bounty/research.json)
