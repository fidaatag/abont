# Siklus kerja dan status room

Status room menggambarkan tahap terakhir yang sudah dicatat. Gunakan `README.md` room sebagai indeks status dan pakai file tahap sebagai bukti keputusan. Jika keduanya berbeda, periksa file tahap dan kandidat terakhir sebelum memperbarui status.

## Transisi yang digunakan

| Dari | Ke | Kondisi dan catatan |
| --- | --- | --- |
| Room baru | `DRAFT` | Template disalin dan pemilik tugas dicatat. |
| `DRAFT` | `READY` | Analyst menyiapkan brief dan rencana dengan cek untuk semua kriteria wajib. |
| `READY` | `IN_PROGRESS` | Executor menerima rencana dan mulai bekerja di room yang dipilih. |
| `IN_PROGRESS` | `IN_REVIEW` | Kandidat dapat ditemukan, identitasnya jelas, dan bukti lokal tersedia. |
| `IN_REVIEW` | `IN_PROGRESS` | Reviewer memberi `REVISE` untuk perubahan artefak. |
| `IN_REVIEW` | `DRAFT` | Temuan review mengubah kebutuhan sehingga Analyst harus memperbarui brief atau rencana. |
| `IN_REVIEW` | `APPROVED` | Reviewer memberi `PASS` untuk kandidat yang tercantum. |
| `APPROVED` | `IN_PROGRESS` | Artefak berubah. Verifikasi dan review diulang untuk kandidat baru. |
| `APPROVED` | `DELIVERED` | Pemilik memutuskan pengiriman dan bukti penerimaan cocok dengan paket. |
| `APPROVED` | `DELIVERY_UNCONFIRMED` | Pengiriman terjadi, tetapi penerimaan belum dapat dibuktikan. |
| `DELIVERY_UNCONFIRMED` | `DELIVERED` | Status kanal atau bukti penerimaan berhasil dicocokkan. |
| Tahap aktif | `BLOCKED` | Ada kendala yang menghentikan tahap. Tulis tahap asal, alasan, dan syarat lanjut. |
| `BLOCKED` | Tahap yang perlu dilanjutkan | Hambatan selesai. Cocokkan ulang sumber, revisi, dan cek sebelum meneruskan. |

Keputusan review disimpan sebagai `PASS`, `REVISE`, atau `BLOCKED` di `review.md`. Status cek individual memakai `PASS`, `FAIL`, `NOT_RUN`, atau `N/A`. Satu cek lulus dapat mendukung keputusan review, dan kriteria wajib lain tetap perlu diperiksa.

## Serah terima antarperan

Beri path room, status, kandidat atau revisi dasar, serta file yang menjelaskan tahap terakhir. Gunakan ID kriteria sebagai penghubung. Contohnya, `AC-02` di brief diperiksa oleh `CHK-02`, lalu Reviewer menuliskan hasil dan lokasi buktinya di laporan review.

## Revisi, hambatan, dan pengulangan

- Untuk perbaikan di tahap yang sama, pertahankan ID kriteria dan temuan. Catat revisi baru bersama hasil cek baru.
- Untuk brief yang berubah, tandai sumber baru dan kriteria terdampak. Buka perencanaan lagi jika makna hasil ikut berubah.
- Untuk hambatan yang bisa dipulihkan, tulis aksi yang sudah dilakukan, apa yang harus tersedia, dan siapa yang dapat menyediakannya.
- Untuk pengiriman yang belum pasti, cari bukti penerimaan lewat kanal pengiriman dan identitas kandidat. Catat keputusan pemilik jika pengiriman perlu diulang.

## Contoh keputusan

| Yang ditemukan | Keputusan dan langkah lanjut |
| --- | --- |
| Input fixture wajib belum diberikan oleh pemilik. | `BLOCKED`. Catat fixture yang diperlukan dan buka kembali tahap asal setelah tersedia. |
| Checker berjalan dan menemukan satu heading yang hilang. | `REVISE`. Executor memperbaiki heading, mencatat kandidat baru, dan mengulang cek terkait. |
| Reviewer menyetujui dokumen yang sudah sesuai brief. Pemilik masih menimbang pengiriman. | `APPROVED`. Siapkan manifest dan catat keputusan pengiriman masih menunggu. |
| Kanal pengiriman menerima permintaan, tetapi ID penerimaan belum tersedia. | `DELIVERY_UNCONFIRMED`. Cocokkan status kanal dengan kandidat sebelum mengulang pengiriman. |
