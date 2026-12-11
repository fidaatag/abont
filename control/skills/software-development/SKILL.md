---
name: software-development
description: "Buat program, CLI, atau komponen kode sesuai execution brief MakeFun. Gunakan saat Executor perlu menghasilkan perubahan yang bisa dijalankan dan diperiksa dengan input serta output yang jelas."
---

# Bangun deliverable perangkat lunak

## Masukan

Gunakan brief, entry point yang disyaratkan, data masukan, format output, serta runtime dan dependensi yang dibolehkan.

## Langkah

1. Jalankan entry point atau inspeksi artefak awal jika sudah tersedia. Catat baseline dan perilaku yang dibutuhkan agar perubahan dapat dinilai.
2. Kerjakan fungsi minimum yang memenuhi kriteria. Tangani jalur normal dan kasus tepi yang memengaruhi hasil, seperti input kosong, format salah, atau file wajib yang belum tersedia.
3. Tambahkan petunjuk singkat untuk menyiapkan dependensi, menjalankan program, dan menemukan hasil. Jika ada biaya atau akses eksternal untuk dependensi wajib, cocokkan dengan brief dan anggaran sebelum menggunakannya.
4. Jalankan dari entry point yang akan dipakai Reviewer. Catat perintah, versi runtime, input, output, dan exit status. Ulangi cek yang terdampak setelah revisi.
5. Serahkan source dan build sesuai format brief. Gunakan [testing](../testing/SKILL.md) untuk hasil cek dan [artifact-packaging](../artifact-packaging/SKILL.md) untuk membekukan kandidat.

## Hasil

Sediakan program yang dapat ditemukan di `deliverables/`, dan kaitkan cek ke ID kriteria pada payload Execution. Bila dependensi wajib belum tersedia, jelaskan cek yang tidak dapat dilakukan dan dampaknya. [Skema Execution](../../contracts/execution.schema.json)
