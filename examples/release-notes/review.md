# Review catatan rilis

- Kandidat yang ditinjau adalah [`project/RELEASE-NOTES.md`](project/RELEASE-NOTES.md) dengan SHA-256 `da2e4203d25eae3d5226041bad4fde9580587d4ee5d8a55afdeb757771b9e7fd`.
- Keputusan dalam contoh adalah `PASS`.
- Cara review adalah pemeriksaan mandiri saat menyiapkan contoh. Cek otomatis diulang dan isi artefak dibaca terhadap brief.
- Rujukan yang dipakai adalah [brief](brief.md), [rencana](analysis.md), dan [catatan pengerjaan](work.md).

| Kriteria | Yang diperiksa | Hasil |
| --- | --- | --- |
| `AC-01` | Jalankan `python3 verify.py` dan baca heading aktual. | Judul versi 1.4.0 diikuti Fitur baru, Perbaikan, dan Yang perlu dilakukan. |
| `AC-02` | Baca ketiga kalimat dan cocokkan dengan fakta sumber. | Ketiganya mengacu ke ekspor stok, pencarian SKU berspasi, dan pemuatan ulang saat data lama terlihat. |
| `AC-03` | Ulangi pembacaan UTF-8 melalui checker. | Artefak tersedia pada path yang diminta dan dapat dibaca secara lokal. |

Tidak ada temuan yang menghalangi contoh ini. Kandidat dapat disiapkan untuk serah terima lokal. [Catatan serah terima](delivery.md)
