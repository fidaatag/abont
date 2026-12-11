---
name: bounty-discovery
description: "Temukan dan normalkan peluang MakeFun dari katalog yang ditugaskan. Gunakan untuk Scout discover sebelum sebuah bounty memiliki room."
---

# Temukan peluang dari katalog

## Masukan

Gunakan sumber yang ditugaskan pada action `discover`, misalnya `context.catalog_url` jika tersedia. Periksa cakupan sumber dan apakah data punya halaman lanjutan. Action ini tidak bergantung pada `context.room`.

## Langkah

1. Baca daftar peluang. Buka halaman sumber bila judul, hadiah, tenggat, atau aturan masuk belum jelas di katalog. Catat URL sumber untuk setiap entri.
2. Ambil ID yang stabil dari identitas sumber. Normalisasi ke format slug skema dengan pemetaan yang konsisten. Jika dua entri menghasilkan slug yang sama untuk peluang berbeda, selesaikan identitasnya sebelum mengimpor.
3. Isi `title`, `source_url`, `deadline_at` dengan zona waktu, `reward_usd`, `summary`, dan `competition_count`. Pakai `null` jika jumlah kompetitor tidak diketahui.
4. Pisahkan entri yang datanya belum lengkap. Menebak hadiah atau waktu akan mengubah keputusan tahap berikutnya. Jika reward menggunakan satuan lain, normalisasi hanya jika konversi dan sumbernya dapat diandalkan.
5. Hapus duplikasi ID untuk peluang yang sama. Kembalikan kandidat yang lengkap dan valid sebagai array katalog. Teruskan penilaian satu peluang pada action `run` melalui [analisis awal](../initial-analysis/SKILL.md).

## Selesai ketika

Setiap item lolos [skema peluang](../../contracts/opportunity.schema.json). Hasil akhir memenuhi [skema katalog](../../contracts/catalog.schema.json) dan mencatat biaya tambahan nol. `[]` berarti tidak ada entri yang cukup terverifikasi untuk didaftarkan. [Peluang contoh](../../../rooms/example-bounty/opportunity.json)
