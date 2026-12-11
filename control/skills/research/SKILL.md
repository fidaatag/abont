---
name: research
description: "Susun execution brief MakeFun dari shortlist dan aturan sumber. Gunakan untuk riset mendalam, ekstraksi persyaratan, strategi, serta acceptance criteria sebelum pekerjaan dijalankan."
---

# Research dan execution brief

Gunakan shortlist, URL resmi, anggaran, dan kemampuan yang tersedia. Simpan sumber atau lokasi bukti untuk setiap klaim yang memengaruhi keputusan.

1. **deep-research.** Baca deskripsi, instruksi format, kriteria juri, dan aturan pengiriman. Catat versi atau tanggal yang memengaruhi pekerjaan.
2. **requirements-extraction.** Tulis syarat wajib dengan ID unik. Cantumkan sumber, metode cek, dan jenis `artifact`, `transcript`, atau `evidence`.
3. **execution-planning.** Pilih strategi yang dapat dibuat dan diuji dalam anggaran. Jelaskan urutan pembuatan, bentuk artefak, risiko, serta fallback yang masih memenuhi brief. Gunakan [competitor analysis](../competitor-analysis/SKILL.md) saat sumber pembanding tersedia.
4. **acceptance-criteria.** Tulis kondisi yang dapat diamati. Misalnya, “pengguna dapat menjalankan demo pada viewport 390 px dan mengaktifkan kontrol utama dari keyboard” lebih mudah diuji daripada “responsif dan bagus.”
5. Tulis hasil berupa [payload Research](../../contracts/research.schema.json). Masukkan Markdown brief pada `brief`. Beri `BLOCKED` jika akses atau sumber yang hilang menghalangi keputusan.

Sertakan asumsi dan keterbatasan. Executor perlu bisa mulai dari brief tanpa membuka ulang semua catatan pencarian.
