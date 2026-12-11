---
name: testing
description: "Jalankan cek kandidat MakeFun dan dokumentasikan perintah, lingkungan, output, serta hasil yang bisa ditelusuri. Gunakan setelah Executor membuat atau merevisi deliverable."
---

# Jalankan tes dan catat hasil aktual

## Masukan

Ambil artefak yang akan dinilai, `requirements`, kriteria penerimaan, dan temuan revisi yang relevan. Gunakan entry point yang sama dengan brief bila memungkinkan.

## Langkah

1. Tentukan cek untuk setiap hasil yang perlu dibuktikan. Pilih input, lingkungan, dan kondisi lulus dari rencana sebelum menjalankan cek.
2. Jalankan jalur normal dan kasus tepi yang menentukan kualitas. Jika cek otomatis tidak tersedia, gunakan langkah manual yang dapat diulang dan jelaskan apa yang diperiksa.
3. Simpan perintah atau langkah, runtime jika berpengaruh, dan output aktual. Catat kegagalan yang terlihat, exit status, atau keterbatasan akses dan alat.
4. Gunakan `PASS` jika hasil sesuai dari cek yang dijalankan, `FAIL` jika hasil menyimpang, dan `NOT_RUN` bila cek belum dijalankan. `observed` menyebut hasil atau alasan, serta path bukti bila diperlukan.
5. Ulangi cek yang terdampak setelah perubahan. Pastikan hasil yang dilaporkan merujuk pada artefak yang akan dibekukan lewat [artifact-packaging](../artifact-packaging/SKILL.md).

## Contoh cek

`criterion: AC-01`, `status: PASS`, dan `observed: Tag viewport dan details ditemukan lewat inspeksi markup. Lihat evidence/markup.txt.` Uji klik atau keyboard dicatat terpisah jika belum dijalankan. [Eksekusi contoh](../../../rooms/example-bounty/execution.json)
