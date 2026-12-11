---
name: bounty-filtering
description: "Pilih keputusan PROCEED, REJECT, atau BLOCKED untuk satu peluang MakeFun. Gunakan pada akhir Scout run setelah menganalisis format, upaya, biaya, dan hambatan."
---

# Putuskan peluang yang diteruskan

## Masukan

Baca peluang terpilih dari checkpoint, hasil estimasi upaya dan biaya, kemampuan yang tersedia, serta keterbatasan sumber.

## Langkah

1. Cocokkan ID peluang dengan room dan salin `source_url`, `deadline_at`, dan `reward_usd` dari checkpoint. Perubahan sumber yang material dicatat sebagai blocker, dengan alasan yang dapat diperiksa.
2. Periksa hambatan yang telah diketahui. Jika biaya, deadline buffer, akses yang pasti tidak tersedia, atau syarat yang diketahui membuat pekerjaan tidak mungkin, beri `REJECT` dan jelaskan syarat yang tidak terpenuhi.
3. Jika data material belum dapat dikonfirmasi, beri `BLOCKED`. Sebutkan apa yang perlu didapat dan bagaimana informasi itu dapat mengubah keputusan.
4. Beri `PROCEED` bila Research dapat mulai dari sumber yang cukup, estimasi masuk batas, dan belum ada hambatan yang menutup peluang. Bawa catatan yang masih perlu diteliti melalui `reason`.
5. Lengkapi angka estimasi, kemampuan yang diperlukan, dan skor kelayakan. Pertahankan `null` untuk jumlah kompetitor yang belum dapat dibaca.

## Hasil

Kembalikan payload [Scout](../../contracts/scout.schema.json) dengan satu entri untuk bounty aktif. Orchestrator memutuskan routing berikutnya. [Contoh shortlist](../../../rooms/example-bounty/scout.json)
