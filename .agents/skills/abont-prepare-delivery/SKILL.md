---
name: abont-prepare-delivery
description: "Siapkan serah terima kandidat ABONT yang lolos review dan dokumentasikan keputusan pemilik serta bukti penerimaan. Gunakan sebelum menyiapkan pengiriman atau merekonsiliasi pengiriman yang belum terkonfirmasi."
---

# Siapkan serah terima

## Masukan

Gunakan `review.md` dengan keputusan `PASS`, identitas kandidat, kriteria format dari brief, serta tujuan dan keputusan pengiriman dari pemilik bila sudah ada.

## Langkah

1. Cocokkan revisi review dengan isi setiap artefak yang akan diserahkan. Jika artefak berubah, kembalikan kandidat untuk verifikasi dan review.
2. Isi manifest di [`delivery.md`](../../../templates/room/delivery.md) dengan path, format, versi, tujuan, dan batas akses. Periksa bahwa hanya file yang diperlukan masuk paket dan bersihkan referensi atau log sensitif dari berkas yang akan dibagikan.
3. Catat apakah keputusan pemilik menunggu, setuju, atau menahan. Persetujuan berlaku untuk tujuan dan kandidat yang dicatat.
4. Jika pemilik melakukan pengiriman, catat waktu, tujuan, kandidat, dan bukti penerimaan yang bisa dirujuk. Jika belum ada konfirmasi, gunakan `DELIVERY_UNCONFIRMED` dan periksa status kanal pengiriman sebelum mengirim ulang.
5. Setelah bukti penerimaan cocok, catat `DELIVERED`. Sertakan catatan penutupan apabila pekerjaan berakhir di tahap lain.

## Hasil

Simpan paket atau daftar file siap diserahkan, keputusan pemilik, dan bukti penerimaan yang diketahui. [Contoh serah terima lokal](../../../examples/release-notes/delivery.md) menunjukkan status ketika paket hanya disiapkan.
