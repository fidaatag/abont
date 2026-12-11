---
name: feasibility-check
description: "Perkirakan upaya, alat, akses, dan hambatan untuk peluang MakeFun sebelum Research. Gunakan ketika Scout perlu mengisi estimated_effort_minutes, required_capabilities, dan feasibility_score."
---

# Periksa kelayakan awal

## Masukan

Ambil deskripsi bounty, rangkuman [analisis awal](../initial-analysis/SKILL.md), estimasi biaya, waktu sekarang, tenggat, dan policy budget.

## Langkah

1. Hitung waktu sebelum tenggat setelah memperhitungkan deadline buffer. Alokasikan waktu untuk pembuatan, verifikasi, dan penanganan submission.
2. Pecah pekerjaan minimum menjadi langkah yang dapat diperkirakan. Jumlahkan upaya ke `estimated_effort_minutes`. Sebutkan asumsi yang mendorong estimasi, terutama jika hasil bergantung pada alat atau aset yang belum tersedia.
3. Catat kemampuan yang dibutuhkan di `required_capabilities` dengan nama yang bisa dipahami Research, seperti `web-development`, `testing`, atau `video-generation`.
4. Bedakan hambatan yang telah dikonfirmasi dan keraguan. Contoh hambatan yang pasti adalah format ekspor wajib yang tidak bisa dihasilkan. Contoh keraguan adalah akses demo eksternal yang belum bisa dicek.
5. Pakai skor 0–100 sebagai perkiraan yang bisa dijelaskan. Gunakan skor tinggi bila jalur produksi dan validasi jelas serta waktu longgar, skor tengah bila ada pekerjaan nyata yang masih perlu dikonfirmasi, dan skor rendah bila ada hambatan besar.

## Hasil

Sampaikan angka, kemampuan, dan alasan ke [bounty-filtering](../bounty-filtering/SKILL.md). Skor membantu membandingkan kelayakan dan tidak mengubah batas policy. [Skema shortlist](../../contracts/scout.schema.json)
