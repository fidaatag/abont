---
name: submission-preflight
description: "Cek intent, review, manifest, tujuan, batas waktu, dan bukti sebelum mengirim kandidat MakeFun. Gunakan pada awal Submitter send untuk mencegah pengiriman versi yang salah."
---

# Periksa kandidat sebelum submission

## Masukan

Gunakan intent persisten, review `PASS`, Execution, mode, policy persetujuan, akun tujuan, transport yang ditugaskan, dan aturan bounty terbaru.

## Langkah

1. Pastikan action `send`, bounty, mode, kanal, dan intent cocok. Periksa bahwa hash Execution dan hash review sesuai intent dari checkpoint. Untuk live per room, pastikan persetujuan mengacu pada kandidat itu.
2. Pastikan tenggat dan syarat pengiriman masih berlaku. Periksa aturan format, ukuran, jenis akun, artefak wajib, dan kebutuhan paket.
3. Cocokkan file aktual melalui [evidence-validation](../evidence-validation/SKILL.md). Bila transkrip diwajibkan, jalankan [transcript-validation](../transcript-validation/SKILL.md).
4. Jika provider memerlukan paket, kemas salinan kandidat di luar direktori manifest dan pastikan isi yang dipilih sesuai aturan. Perubahan isi kandidat memerlukan pengerjaan dan review baru.
5. Saat preflight gagal, berhenti sebelum transport menulis. Kembalikan `PENDING` dengan alasan yang menyebut bahwa pengiriman belum dilakukan. Jika preflight selesai, jalankan [makefun-submit](../makefun-submit/SKILL.md) dalam action yang sama.

## Hasil

Pemeriksaan siap kirim untuk intent yang sama atau blocker yang menyebut file, aturan, dan tindakan yang diperlukan. [Kontrak Intent](../../contracts/intent.schema.json)
