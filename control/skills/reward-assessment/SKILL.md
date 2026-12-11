---
name: reward-assessment
description: "Nilai hadiah yang bersumber dan estimasi biaya tambahan untuk peluang MakeFun. Gunakan saat Scout perlu mengetahui apakah entry, aset, layanan, atau pengiriman berada dalam budget."
---

# Nilai hadiah dan biaya

## Masukan

Gunakan angka `reward_usd` yang tersimpan, syarat entry dan submission, policy biaya, serta perkiraan kebutuhan tools dan aset.

## Langkah

1. Pertahankan `reward_usd` dari peluang terpilih. Periksa apakah angka sumber merujuk satu hadiah, total pool, atau kategori pemenang. Catat interpretasi yang diketahui tanpa mengubah angka checkpoint.
2. Hitung biaya tambahan yang diperlukan. Cakup entry fee, biaya layanan, aset, publikasi, dan pengiriman bila relevan. Gunakan tarif yang berlaku untuk jalur yang benar-benar dipilih.
3. Pisahkan angka yang terverifikasi, perkiraan, dan biaya wajib yang belum dapat ditentukan. Bandingkan total estimasi dengan `max_cost_usd` dan batas biaya tersisa.
4. Jika biaya yang sudah pasti melampaui batas, kirim alasan itu ke [bounty-filtering](../bounty-filtering/SKILL.md). Jika biaya wajib belum dapat dipastikan, jelaskan apa yang masih perlu dicek dan gunakan jalur blocker jika informasi tersebut menentukan kelayakan.
5. Pakai `estimated_cost_usd` untuk total yang dapat diperkirakan. Pada keputusan `BLOCKED` dengan biaya wajib belum diketahui, catat subtotal yang sudah diketahui dan sebutkan di `reason` bahwa angka itu hanya batas bawah. Biaya tambahan aktual pada respons worker adalah field envelope `cost_usd`.

## Contoh hasil

Peluang berhadiah US$10 dengan HTML lokal dan tanpa fee memiliki estimasi biaya US$0 bila sumber mendukungnya. Hadiah bersih US$10 hanya berlaku jika menang. [Policy biaya](../../policies/budget.json) · [Shortlist contoh](../../../rooms/example-bounty/scout.json)
