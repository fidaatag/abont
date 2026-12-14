# Orchestrator

Orchestrator mengambil keputusan berdasarkan state, validitas kontrak, dan kebijakan. `engine.py` menjalankan routing utama. Komponen lain menangani operasi yang dipakai lebih dari satu tahap.

| File | Tanggung jawab |
| --- | --- |
| [`state_machine.py`](state_machine.py) | Mendefinisikan state otomatis dan memeriksa legalitas transisi. |
| [`scheduler.py`](scheduler.py) | Memilih satu room yang siap berdasarkan jadwal, prioritas receipt, tenggat, dan ID. |
| [`dispatcher.py`](dispatcher.py) | Memegang slot worker selama proses berjalan. Kunci kontrol dilepas selama panggilan eksternal. Cek pemilik dan versi saat hasil kembali. |
| [`retry_manager.py`](retry_manager.py) | Menetapkan waktu percobaan berikutnya dengan backoff atau interval rekonsiliasi. |
| [`recovery_manager.py`](recovery_manager.py) | Membuat ulang proyeksi JSON dan log dari checkpoint dan menulisnya secara atomik per file. |
| [`contracts.py`](contracts.py) | Memvalidasi skema, mencocokkan manifest kandidat, dan menghitung quality gate. |

## Finite state machine

| State saat ini | Perubahan normal | Yang harus sudah tersedia |
| --- | --- | --- |
| `DISCOVERED` | `RESEARCHING` | Scout mencatat peluang `PROCEED` dalam shortlist. |
| `RESEARCHING` | `PLANNED` | Strategi, execution brief, kriteria dan metode cek. |
| `PLANNED` | `EXECUTING` | Percobaan pertama dicatat dan timer pengerjaan mulai. |
| `EXECUTING` | `REVIEWING` | Berkas kandidat, bukti, dan hash cocok. |
| `REVIEWING` | `APPROVED`, `REVISION_REQUIRED`, atau `BLOCKED` | Hasil review yang mengacu ke attempt dan hash yang tepat. |
| `REVISION_REQUIRED` | `EXECUTING` | Ada sisa anggaran. Konteks feedback disertakan. |
| `APPROVED` | `SUBMITTING` atau `WAITING_HUMAN` | Kandidat dan kualitas masih cocok, serta persetujuan jika diperlukan. |
| `SUBMITTING` | Checkpoint `RECONCILING` sebelum panggilan kirim | Intent yang sudah tersimpan dan versi yang masih sama. |
| `RECONCILING` | `SUBMITTED`, `WAITING_HUMAN`, atau `FAILED` | Receipt cocok, pencarian telah mencapai batas, atau penolakan definitif. |
| `SUBMITTED` | `AWAITING_RESULT` | Receipt diverifikasi dan disimpan. |
| `AWAITING_RESULT` | `COMPLETED` | Hasil akhir tercatat dengan sumber. |

Sebelum pengiriman, peluang bisa mencapai `REJECTED` jika Scout atau Research menolak, `EXPIRED` ketika deadline buffer habis, atau `FAILED` saat batas revisi, biaya, waktu, atau percobaan terlampaui. Kandidat yang berubah setelah disetujui kembali ke `REVISION_REQUIRED` selama batasnya masih memungkinkan. `BLOCKED` dan `WAITING_HUMAN` menyimpan tahap yang dapat dibuka kembali.

## Intent dan rekonsiliasi

1. Tahap `APPROVED` membandingkan hash kandidat dan review. Orchestrator menyimpan intent di SQLite dan menulis `submission.json`.
2. Saat akan memanggil adapter `send`, Orchestrator menyimpan transisi `RECONCILING` dahulu. Satu kali panggilan send boleh terjadi setelah reservasi itu.
3. Jika proses mati sebelum hasil call diketahui, `tick` berikutnya melihat state `RECONCILING`. Tindakan yang diizinkan hanya lookup dengan intent lama, termasuk bila proses berhenti tepat sebelum panggilan send.
4. Receipt harus mengikat `bounty_id`, `intent_id`, `execution_sha256`, dan `mode` yang sama. Adapter live memverifikasi referensi provider sesuai akun. Saat pencarian habis, operator dapat melanjutkan pencarian receipt tanpa mengulang pengiriman.

## Retry dan repair

Kegagalan tahap lokal yang dapat diulang memakai backoff terbatas dan tetap pada checkpoint sebelumnya. Kesalahan yang sudah mencapai batas menjadi `FAILED`. Jika proses berhenti antara commit SQLite dan penulisan JSON, `repair-files` atau langkah berikutnya memproyeksikan ulang file. Gunakan [panduan database](../database/README.md) jika artefak sebenarnya juga hilang.
