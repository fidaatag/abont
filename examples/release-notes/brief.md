# Brief catatan rilis

Tim Operasi Inventori fiktif perlu satu dokumen Markdown berbahasa Indonesia untuk memberi tahu staf gudang tentang versi 1.4.0. Hasilnya berupa `project/RELEASE-NOTES.md` yang dapat dibaca tanpa akun atau koneksi jaringan.

## Fakta dari brief fiktif

- Versi 1.4.0 menambahkan ekspor stok ke CSV.
- Versi ini memperbaiki pencarian SKU yang memiliki spasi.
- Setelah memperbarui aplikasi, staf yang masih melihat data lama perlu memuat ulang halaman.

Targetnya adalah dokumen lokal. Pemilik menentukan keputusan serah terima jika latihan diteruskan.

## Kriteria penerimaan

| ID | Prioritas | Kondisi yang harus dipenuhi | Sumber |
| --- | --- | --- | --- |
| `AC-01` | Wajib | Judul memuat versi 1.4.0. Heading bagian berurutan Fitur baru, Perbaikan, Yang perlu dilakukan. | Format yang dipilih untuk brief contoh |
| `AC-02` | Wajib | Dokumen menyatakan ketiga fakta sumber dengan isi yang sesuai. | Tiga fakta di atas |
| `AC-03` | Wajib | Artefak tersimpan di path yang disepakati dan dapat dibaca sebagai UTF-8 secara lokal. | Format dan lokasi hasil di tujuan |

Asumsi contoh adalah satu halaman rilis. Informasi tanggal, SLA, dan pengiriman belum diperlukan oleh brief. [Rencana](analysis.md)
