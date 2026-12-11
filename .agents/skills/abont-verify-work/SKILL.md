---
name: abont-verify-work
description: "Jalankan cek untuk kandidat ABONT dan tautkan hasil nyata ke kriteria penerimaan. Gunakan setelah implementasi, saat Reviewer harus mengulang cek, atau setelah kandidat direvisi."
---

# Verifikasi kandidat

## Masukan

Gunakan matriks cek di `analysis.md`, identitas kandidat, lokasi artefak, dan instruksi menjalankan pekerjaan. Baca [panduan audit](../../../docs/audit.md) bila revisi atau bukti sebelumnya perlu ditelusuri.

## Langkah

1. Cocokkan commit atau hash sebelum cek. Jika kandidat berbeda, tentukan kandidat yang berlaku dan catat perubahan.
2. Jalankan cek minimum dari rencana. Untuk kode, gunakan entry point yang dilalui pengguna. Untuk dokumen, tinjau secara langsung bagian dan format yang dirujuk kriteria.
3. Catat ID cek dan kriteria, perintah atau metode, direktori kerja, kondisi lingkungan yang memengaruhi hasil, revisi, hasil aktual, dan rujukan bukti.
4. Gunakan `PASS` untuk hasil yang sesuai, `FAIL` untuk hasil yang menyimpang, `NOT_RUN` untuk cek yang belum dijalankan, dan `N/A` jika cek terbukti tidak relevan. Sertakan alasan serta cara lanjut ketika hasilnya belum lengkap.
5. Setelah artefak berubah, ulangi cek yang terdampak. Cek dari kandidat sebelumnya tetap menjadi riwayat. Bila memakai hasil cek lama untuk komponen yang identik, jelaskan bukti identitasnya.

## Hasil

Executor mencatat cek di `work.md`. Reviewer mencatat cek yang ia ulang atau periksa di `review.md`. Tulis hasil konkret seperti “exit 0, tiga tes lulus” disertai perintah dan revisi. [Contoh bukti](../../../examples/release-notes/work.md)
