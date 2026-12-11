---
name: abont-execute-work
description: "Kerjakan atau revisi artefak dalam room ABONT dari rencana atau temuan review. Gunakan untuk menghasilkan kandidat yang dapat diidentifikasi dan diteruskan ke verifikasi."
---

# Kerjakan perubahan

## Masukan

Ambil path room, `brief.md`, `analysis.md`, dan temuan konkret jika sedang merevisi. Pastikan rencana yang berlaku telah dinyatakan siap atau temuan yang ditangani menunjuk kriteria dan lokasi.

## Langkah

1. Periksa kondisi awal `project/` dan revisi terkait. Jika ada perubahan lokal yang relevan, pahami dampaknya sebelum mengedit dan pertahankan perubahan milik orang lain.
2. Kerjakan perubahan yang diminta. Gunakan cara menjalankan yang lazim untuk artefak tersebut. Simpan keputusan penting dan penyimpangan dari rencana di `work.md`.
3. Cocokkan hasil dengan ID kriteria atau temuan yang ditangani. Jika harus mengganti kriteria atau ruang lingkup, kembalikan masalah itu ke Analyst atau pemilik.
4. Catat path kandidat dan identitasnya. Gunakan commit yang memuat artefak atau hash dari seluruh file kandidat. Verifikasi isi yang sama dengan [skill verifikasi](../abont-verify-work/SKILL.md) sebelum handoff.
5. Untuk revisi, tandai temuan yang selesai, bukti baru, dan identitas kandidat baru. Pertahankan riwayat sebelumnya sebagai konteks pemeriksaan.

## Hasil

Simpan artefak di `project/` dan isi bagian pengerjaan di [`work.md`](../../../templates/room/work.md). Untuk cek yang belum bisa dijalankan, simpan hambatan dan lanjutkan ke prosedur verifikasi yang sesuai.
