# Bukti pengerjaan catatan rilis

Kandidat adalah [`project/RELEASE-NOTES.md`](project/RELEASE-NOTES.md) dengan SHA-256 `da2e4203d25eae3d5226041bad4fde9580587d4ee5d8a55afdeb757771b9e7fd`. Revisi dasar untuk latihan ini adalah room tanpa dokumen rilis.

Dokumen memuat versi dan tiga bagian yang diminta. `project/verify.py` dan README proyek mendukung pemeriksaan lokal. Keduanya tidak masuk manifest catatan rilis.

## Hasil cek

`python3 verify.py` dijalankan di folder `examples/release-notes/project` dengan Python 3.12.16. Proses keluar dengan kode 0. Referensi kriteria ada di [rencana](analysis.md).

| Cek | Kriteria | Hasil aktual | Status |
| --- | --- | --- | --- |
| `CHK-01` | `AC-01` | Judul dan urutan tiga bagian sesuai. | `PASS` |
| `CHK-02` | `AC-02` | Frasa ekspor CSV, SKU dengan spasi, dan muat ulang halaman ditemukan di bagian yang benar. | `PASS` |
| `CHK-03` | `AC-03` | `RELEASE-NOTES.md` berhasil dibaca sebagai UTF-8. | `PASS` |

Kandidat siap ditinjau. Reviewer perlu mencocokkan hash dan membaca makna ketiga kalimat terhadap brief. [Review](review.md)
