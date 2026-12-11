# Control

`control/` menyimpan aturan, peran, prosedur, dan kode yang berlaku untuk semua bounty. Data kerja sebuah bounty berada di [`rooms/`](../rooms/README.md). Dengan pemisahan ini, perubahan pada panduan agent dapat ditinjau bersama tanpa menyalin isi seluruh room.

## Kontrak interaksi

| Komponen | Tanggung jawab | File terkait |
| --- | --- | --- |
| Worker | Menyelesaikan satu penugasan dengan data room, skill relevan, dan kontrak hasil | [Agent](agents/README.md), [skill](skills/README.md) |
| Orchestrator | Memvalidasi hasil, menghitung skor, membuat intent, merutekan state, dan menjalankan ulang tahap yang aman | [Orchestrator](orchestrator/README.md) |
| State | Menyimpan data checkpoint dan event pada operasi yang sama | [Database](database/README.md) |
| Adapter | Menyambungkan worker lokal atau Hermes, serta mengirim instruksi manusia melalui interface CLI | [Adapter](adapters/README.md) |

Agent mengembalikan envelope `payload` dan `cost_usd`. Orchestrator memvalidasi payload, menyimpan jejak, lalu meneruskan hanya konteks yang ada di checkpoint. Misalnya, `research.json` menghubungkan strategi ke daftar syarat wajib dan metode cek. Reviewer memakai ID persyaratan yang sama, sehingga setiap temuan dapat ditelusuri ke brief.

## Cara operasi

Untuk memilih cara menjalankan stage, persetujuan, dan jadwal, buka [panduan penggunaan](../docs/penggunaan.md).

Jalankan `python -m control.cli --help` dari akar checkout dengan environment Python yang sudah dipasang. Opsi global `--workspace`, `--policies`, dan `--worker` ditulis sebelum subcommand.

| Perintah | Efek |
| --- | --- |
| `discover` | Minta Scout adapter mengambil katalog. Input baru didaftarkan sebagai `DISCOVERED`. Sumber yang sudah punya room dilewati. |
| `add PATH` | Daftarkan satu peluang yang sudah diketahui dari JSON. |
| `tick [BOUNTY_ID]` | Jalankan satu transisi yang siap, dengan paling banyak satu panggilan worker. |
| `run --max-steps 50` | Jalankan transisi berurutan sampai tidak ada yang siap atau batas langkah tercapai. |
| `status [BOUNTY_ID]` | Baca status SQLite, nomor percobaan, biaya tercatat, dan hash eksekusi jika ada. |
| `resume BOUNTY_ID` | Buka checkpoint `BLOCKED` atau `WAITING_HUMAN` yang dapat dipulihkan. Untuk rekonsiliasi, yang dibuka kembali adalah pencarian receipt. |
| `authorize BOUNTY_ID SHA256` | Setujui pengiriman live untuk kandidat tertentu ketika kebijakan membutuhkan persetujuan per room. |
| `repair-files BOUNTY_ID` | Buat ulang proyeksi checkpoint dari SQLite. Artefak pengguna dan bukti asli tetap disimpan di room atau backup. |
| `result BOUNTY_ID OUTCOME --source SOURCE` | Catat hasil akhir setelah receipt. Hasil ini membawa mode room yang sama. |

Untuk operasi berkala, jadwalkan `tick` atau `run` via supervisor sistem sesuai frekuensi yang diinginkan. `run` keluar ketika hanya ada tahap dengan `not_before` di masa depan. Jadwal berikutnya membaca checkpoint yang sama.

## Saat mengubah workflow

Sesuaikan [kontrak](contracts/README.md), [policy](policies/README.md), [definisi agent](agents/README.md), dan [pengujian](tests/README.md) jika sebuah perubahan memengaruhi handoff atau state. Gunakan [contoh room](../rooms/example-bounty/README.md) untuk mengecek bahwa pola baru dapat dijelaskan lewat artefak yang nyata.
