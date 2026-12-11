---
name: abont-plan-work
description: "Susun urutan implementasi, file yang terdampak, dan cek penerimaan dari brief ABONT. Gunakan setelah kriteria jelas atau saat revisi memerlukan perubahan pendekatan."
---

# Susun rencana kerja

## Masukan

Gunakan `brief.md` yang berlaku, status room, dan isi awal `project/` jika tersedia. Sertakan temuan Reviewer jika rencana sedang direvisi.

## Langkah

1. Catat revisi dasar atau kondisi awal. Jelaskan apa yang akan dibangun dan bagian mana yang perlu dipertahankan.
2. Pilih pendekatan yang langsung memenuhi kriteria. Buat daftar langkah dalam urutan dependensi dan sebutkan path yang akan disentuh.
3. Untuk tiap kriteria wajib, tentukan satu atau lebih cek dengan input, hasil yang diharapkan, dan lokasi bukti. Pakai cek manual yang jelas langkahnya bila hasilnya visual atau editorial.
4. Tulis hambatan yang sudah diketahui. Pisahkan keputusan yang masih bisa diubah dari informasi yang harus didapat sebelum pengerjaan.
5. Isi [template rencana](../../../templates/room/analysis.md). Beri rekomendasi `READY` ketika Executor memiliki langkah dan cek yang cukup. Jika kriteria wajib belum bisa direncanakan, jelaskan syarat lanjut.

## Hasil

`analysis.md` memuat tujuan, revisi dasar, urutan pengerjaan, matriks cek, dan status kesiapan. Misalnya, untuk cek format catatan rilis, cantumkan perintah, contoh input, dan heading yang harus muncul. Lihat [contoh rencana](../../../examples/release-notes/analysis.md).
