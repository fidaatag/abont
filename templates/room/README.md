# Room {{judul tugas}}

Gunakan halaman ini untuk melanjutkan pekerjaan dari titik terakhir. Ganti setiap placeholder dengan nilai yang berlaku. Untuk field yang belum tersedia, catat “Belum diketahui” beserta alasannya jika berpengaruh.

| Metadata | Nilai |
| --- | --- |
| Slug | `{{slug}}` |
| Pemilik pekerjaan | {{nama atau peran}} |
| Checkout ABONT | {{path absolut}} |
| Revisi panduan ABONT | {{SHA commit}} |
| Status | `DRAFT` |
| Tahap atau tindakan berikutnya | Isi brief dan rujuk sumber. |
| Kandidat aktif | Belum ada. |
| Pembaruan terakhir | {{waktu dengan zona waktu}} |

## Isi folder

| Path | Tujuan dan pemilik catatan |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Instruksi yang berlaku bagi AI yang membuka room. |
| [`brief.md`](brief.md) | Tujuan, sumber, batas, dan kriteria. Diisi pemilik atau Analyst berdasarkan sumber. |
| [`analysis.md`](analysis.md) | Rencana, cek, dan kesiapan. Diisi Analyst. |
| [`project/`](project/README.md) | Artefak tugas, input aman, dan perintah pengujian. Dikerjakan Executor. |
| [`work.md`](work.md) | Identitas kandidat, hasil cek, dan handoff. Diisi Executor. |
| [`review.md`](review.md) | Hasil pemeriksaan dan keputusan. Diisi Reviewer. |
| [`delivery.md`](delivery.md) | Manifest, keputusan pemilik, dan bukti penerimaan. |

Saat terhambat, tulis status `BLOCKED`, tahap asal, lokasi catatan hambatan, dan syarat lanjut. Gunakan riwayat Git room atau bagian berurutan di file tahap untuk menjaga jejak kandidat lama. Periksa path dan revisi sebelum meneruskan.
