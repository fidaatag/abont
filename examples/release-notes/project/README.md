# Proyek catatan rilis

Folder ini berisi [dokumen rilis](RELEASE-NOTES.md) sebagai artefak kandidat dan [checker lokal](verify.py) yang bisa dijalankan dengan Python 3 tanpa dependensi tambahan.

Jalankan dari akar repo ABONT.

```sh
cd examples/release-notes/project
python3 verify.py
shasum -a 256 RELEASE-NOTES.md
```

Checker membaca dokumen sebagai UTF-8 serta memeriksa judul, urutan bagian, dan frasa yang diharapkan di setiap bagian. Ketika seluruh cek lulus, proses keluar dengan kode 0. Jika file tidak dapat dibaca atau kriteria gagal, proses keluar dengan kode 1. Pembacaan manual tetap dipakai untuk memeriksa makna kalimat terhadap brief.

Cocokkan hash dengan [catatan pengerjaan](../work.md) dan [review](../review.md). Untuk latihan dengan versi yang sengaja rusak, buat salinan folder ini dan hilangkan satu heading. Jalankan kembali checker dari salinan dan periksa baris yang menunjukkan kegagalan.
