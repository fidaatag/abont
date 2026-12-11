---
name: discovery
description: "Temukan dan saring peluang MakeFun dari katalog yang diizinkan. Gunakan saat mengimpor daftar kandidat atau menilai kelayakan awal satu peluang sebelum Research."
---

# Discovery peluang

Masukan adalah URL katalog yang disetujui untuk `discover`, atau peluang tersimpan dan batas biaya untuk `run`.

1. **bounty-discovery.** Temukan halaman peluang dengan ID stabil. Catat URL, judul, syarat masuk, deadline UTC atau offset sumber, nilai hadiah, dan ringkasan. Untuk discovery, kembalikan [katalog JSON](../../contracts/catalog.schema.json).
2. **initial-analysis.** Ringkas format karya dan pekerjaan inti. Catat hambatan yang sudah terlihat dari deskripsi.
3. **reward-assessment.** Pisahkan nilai hadiah dari biaya dan upaya. Bila ada beberapa pemenang, gunakan nilai yang sesuai sumber dan jelaskan asumsi di alasan shortlist.
4. **feasibility-check.** Perkirakan waktu, kebutuhan alat, kemampuan, dan biaya tambahan. Gunakan skor kelayakan 0–100 dan sertakan alasan yang bisa dikaji Research.
5. **bounty-filtering.** Beri `PROCEED`, `REJECT`, atau `BLOCKED` berdasarkan hasil cek. Jika hitungan kompetitor tidak tersedia, catat `null`. Untuk `run`, hasilkan [shortlist](../../contracts/scout.schema.json) dengan satu entri yang cocok dengan ID room.

Contoh peluang berhadiah US$10 dengan perkiraan biaya US$0 dapat masuk Research jika format, tenggat, dan alat memungkinkan. Reward adalah nilai jika menang.
