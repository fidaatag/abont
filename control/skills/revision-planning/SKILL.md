---
name: revision-planning
description: "Ubah temuan Review MakeFun menjadi perubahan yang dapat dikerjakan Executor. Gunakan saat keputusan REVISE atau ada informasi yang perlu dipertahankan pada percobaan berikutnya."
---

# Tulis umpan balik revisi

## Masukan

Gunakan kandidat dan attempt yang dinilai, kriteria yang terdampak, hasil cek, serta budget tahap yang tersedia.

## Langkah

1. Prioritaskan syarat yang gagal, lalu masalah yang paling berpengaruh pada skor. Gunakan `HIGH`, `MEDIUM`, atau `LOW` sesuai dampak terhadap hasil, bukan selera tanpa dasar.
2. Isi `category` dengan bidang masalah. Di `problem`, tulis lokasi, ID syarat bila ada, kondisi teramati, dan dampaknya.
3. Isi `required_change` dengan target yang bisa diverifikasi. Beri cara mengecek hasil perbaikan bila diperlukan. Susun perubahan agar dapat ditangani dalam attempt berikutnya.
4. Isi `preserve` dengan elemen yang sudah lolos, misalnya alur pengguna yang berfungsi atau elemen format yang diperlukan. Jika perbaikan memerlukan scope atau alat yang belum tersedia, jelaskan batas itu.
5. Untuk `REVISE`, kembalikan minimal satu `issues` yang konkret. Orchestrator memutus apakah revisi berikutnya masih dalam batas.

## Contoh

`problem` menyebut isi disclosure masih generik. `required_change` meminta satu observasi spesifik yang muncul saat disclosure dibuka. `preserve` memuat kontrol disclosure dan deklarasi viewport. [Review contoh](../../../rooms/example-bounty/reviews/review-001.json)
