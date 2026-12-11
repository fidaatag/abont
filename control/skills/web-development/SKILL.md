---
name: web-development
description: "Bangun halaman, aplikasi web, atau demo interaktif untuk bounty MakeFun. Gunakan saat Executor menerima requirement UI, perilaku browser, atau artefak web."
---

# Bangun deliverable web

## Masukan

Baca brief, target pengguna, ID interaksi utama, format hasil, dan persyaratan browser atau deployment. Untuk revisi, mulai dari temuan yang relevan serta bagian yang harus dipertahankan.

## Langkah

1. Tentukan entry point yang akan dibuka pengguna serta jalur interaksi yang paling penting. Pilih pendekatan dan dependensi yang sesuai format penyerahan.
2. Buat fungsi utama sebelum memperluas fitur. Implementasikan keadaan awal, hasil interaksi, dan penanganan input yang relevan. Gunakan struktur yang memudahkan Reviewer mengulang langkah pengguna.
3. Periksa persyaratan visual dan aksesibilitas yang berlaku. Jika brief meminta halaman responsif, buka viewport yang relevan dan cek keterbacaan serta kontrol input.
4. Jalankan browser jika tersedia. Cek console, asset loading, interaksi, dan tampilan sesuai kriteria. Jika baru melakukan inspeksi markup, catat cakupannya dan tandai cek browser yang belum dijalankan.
5. Tulis petunjuk menjalankan bila diperlukan. Serahkan ke [testing](../testing/SKILL.md) dan [artifact-packaging](../artifact-packaging/SKILL.md).

## Hasil

Simpan source atau build yang diminta pada `deliverables/` dan bukti pada `evidence/`. Untuk contoh landing page, `index.html` adalah entry point dan cek markup dicatat terpisah. [Kandidat contoh](../../../rooms/example-bounty/deliverables/index.html) · [Bukti contoh](../../../rooms/example-bounty/evidence/markup.txt)
