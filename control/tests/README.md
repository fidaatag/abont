# Pengujian workflow

Jalankan suite dari akar checkout setelah memasang `requirements.txt`.

```sh
python -m unittest discover -s control/tests -v
```

Tes membuat SQLite dan room di direktori sementara. Runner fixture memakai data sintetis. Tambahkan pemeriksaan ketika mengubah kontrak atau kondisi transisi.

| Skenario | Invarian yang diperiksa |
| --- | --- |
| Loop eksekusi dan review | Skor pertama memicu revisi dan kandidat berikutnya dapat lolos. |
| Deadline, biaya, dan batas revisi | Tahap berhenti sebelum send saat anggaran habis. |
| Syarat wajib | Skor 100 tidak meloloskan transkrip wajib yang hilang. |
| Isi kandidat berubah | Hash yang berbeda kembali ke Executor sebelum send. |
| Restart dan receipt tertunda | Intent persisten dan proses berikutnya menjalankan lookup. |
| Proses mati pada reservasi send | Orchestrator memulai rekonsiliasi tanpa mengulang send. |
| Receipt salah dan approval live | Receipt hanya disimpan bila binding cocok, dan persetujuan menempel pada kandidat. |
| Perbaikan proyeksi dan state ilegal | Checkpoint membuat ulang JSON dan FSM menolak lompatan yang tidak diizinkan. |

Pemeriksaan ini menguji engine dengan fixture. Saat memasang runner atau provider yang sungguhan, lakukan uji integrasi pada akun dan workspace yang sesuai.

[Regresi Core](test_core.py) menjalankan CLI pada workspace sementara dengan worker lambat, proses gagal, dua bounty, revisi, migrasi dan permintaan berulang. [Tes workflow](test_workflow.py) memakai waktu sintetis untuk memeriksa tengah malam WIB serta tiga review gagal berturut-turut. Lihat [riwayat](../changes/README.md) untuk acuan dan batas pengujian.
