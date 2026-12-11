# Rencana catatan rilis

Status rencana adalah `READY`. Sumbernya [brief fiktif](brief.md). Kondisi awal adalah folder proyek baru tanpa dokumen rilis. Python 3 digunakan untuk pemeriksaan lokal.

## Urutan pengerjaan

1. Tulis `project/RELEASE-NOTES.md` dengan judul versi 1.4.0 dan tiga heading sesuai brief.
2. Isi satu poin faktual di setiap bagian. Periksa kalimat terhadap sumber.
3. Tambahkan cara membaca dan mengecek hasil di README proyek. Jalankan cek dari folder proyek, lalu ambil SHA-256 dokumen rilis.
4. Berikan dokumen, hash, dan hasil cek ke Reviewer.

## Cek penerimaan

Jalankan `python3 verify.py` dari [folder proyek](project/README.md). Gunakan pembacaan manual untuk menilai bahwa kalimat dan konteks konsisten dengan brief.

| ID | Kriteria | Metode | Hasil yang diharapkan |
| --- | --- | --- | --- |
| `CHK-01` | `AC-01` | Periksa judul dan urutan heading. | Judul versi 1.4.0 dan tepat tiga heading sesuai urutan. |
| `CHK-02` | `AC-02` | Cek frasa kunci di tiap bagian dan baca ketiga kalimat. | Setiap bagian menjelaskan fakta yang berasal dari brief. |
| `CHK-03` | `AC-03` | Baca path tetap dengan enkode UTF-8. | Dokumen dapat dibaca tanpa dependensi jaringan. |

Catat hasil dan hash di [catatan pengerjaan](work.md). Kirim hanya dokumen rilis jika nanti disetujui. Checker adalah alat bantu pemeriksaan.
