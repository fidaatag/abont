# Pemeriksaan ulang pekerjaan

Gunakan panduan ini untuk menilai apakah hasil sebuah room dapat dipahami, dijalankan ulang, dan ditelusuri ke brief. Pemeriksaan dapat dilakukan manusia atau AI yang baru membuka room.

## Urutan baca

1. Buka `README.md` room untuk melihat tujuan, status, dan revisi panduan.
2. Periksa `brief.md` dan sumbernya untuk tahu hasil yang wajib.
3. Bandingkan `analysis.md` dengan brief. Cari kriteria tanpa cek, asumsi yang belum diputuskan, dan tanda perubahan lingkup.
4. Baca `work.md` untuk menemukan kandidat dan hasil cek. Cocokkan commit atau hitung ulang hash berkas yang tercatat.
5. Baca `review.md` dan cocokkan identitas kandidat. Lihat cek mana yang Reviewer jalankan ulang dan apa dasar keputusannya.
6. Baca `delivery.md` untuk melihat paket serta statusnya. Pastikan versi yang disetujui sama dengan versi yang diserahkan jika ada bukti pengiriman.

## Cara membaca bukti

| Yang dicari | Contoh bukti yang cukup spesifik |
| --- | --- |
| Identitas kandidat | SHA commit yang memuat artefak, atau path + SHA-256 tiap berkas dalam kandidat |
| Cek bisa diulang | Perintah lengkap, direktori kerja, versi runtime yang berpengaruh, hasil aktual, dan ID kriteria |
| Review dapat ditindaklanjuti | Lokasi file atau langkah yang gagal, perilaku teramati, dampak, dan kriteria yang belum terpenuhi |
| Bukti serah terima | ID penerimaan, tujuan, kandidat, dan waktu konfirmasi jika tersedia |
| Akses bukti privat | Lokasi rujukan dan pemilik akses tanpa menyalin isi sensitif ke dokumen bersama |

Untuk paket berbasis hash, hitung checksum dengan `shasum -a 256 path/ke/file` atau perintah setara. Untuk kandidat berbasis commit, periksa bahwa file artefak benar-benar ada pada commit. Working tree bisa memuat perubahan tambahan setelah commit.

## Saat menemukan selisih

- Jika status resume bertentangan dengan bukti, catat selisih dan gunakan tahap terakhir yang didukung dokumen serta revisi.
- Jika bukti merujuk kandidat berbeda, minta kandidat yang sama atau ulangi cek terhadap kandidat yang berlaku. Laporkan cek yang tidak dapat dijalankan.
- Jika brief berubah tanpa cek baru, tandai kriteria terdampak dan kembalikan ke tahap perencanaan atau pengerjaan.
- Jika status pengiriman belum jelas, cocokkan identitas paket di kanal pengiriman. Simpan hasil yang ditemukan sebelum mempertimbangkan langkah berikutnya.

[Cek contoh catatan rilis](../examples/release-notes/README.md) untuk latihan menelusuri kriteria ke bukti.
