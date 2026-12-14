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

## Checkpoint tambahan fase 2

| State | Langkah internal per tick |
| --- | --- |
| PLANNED atau REVISION_REQUIRED | [Runtime](runtime.py) memeriksa executable. Kit memeriksa akses dan aturan untuk rekaman atau live. Probe memeriksa kemampuan profil. Setiap panggilan mempunyai checkpoint terpisah. |
| EXECUTING | Simpan sesi jika wajib, kerjakan di folder sementara, lalu simpan draft bila kit diperlukan. Pengemasan membaca salinan draft sehingga retry tidak mengulang build. |
| REVIEWING dan APPROVED | [Artifacts](artifacts.py) memeriksa salinan preview dan versi beku. Perubahan byte memicu revisi dengan batas semula. |
| SUBMITTING | Verifikasi ulang intent dan paket. Preflight live berlaku kurang dari 60 detik. Reservasi RECONCILING harus tersimpan sebelum satu send. |
| RECONCILING | [Evidence](evidence.py) menetapkan identitas yang harus cocok. Recovery memakai lookup dan menahan hasil ambigu. |

Satu tick tetap menjalankan maksimal satu panggilan worker. State yang sama dapat muncul beberapa kali. Periksa event dan versi checkpoint untuk membedakan kemajuan dengan retry.

### Audit izin dan kuota

Transisi SUBMITTING → APPROVED mengembalikan kandidat ke preview jika izin dari instruksi lama tidak sah dan belum ada reservasi. Simpan intent sebelumnya sebagai prior_intent. Sesudah reservasi, tetap gunakan RECONCILING. Waktu send_reserved_at menentukan hari pemakaian WIB. Pekerjaan tanpa hasil pasti menahan satu slot, termasuk saat WAITING_HUMAN mengarah ke RECONCILING. Untuk checkpoint lama, gunakan event RECONCILING pertama.

## Profil per peran

[Runtime](runtime.py) menyelesaikan pemetaan statis sebelum mengambil slot. [Dispatcher](dispatcher.py) mencatat pilihan saat claim dan menyimpan laporan pada assignment. [Engine](engine.py) menahan hasil bila identitas berbeda atau tidak valid. Biaya terlapor tetap masuk checkpoint. Sesi rekaman memakai profil Executor sampai revisi selesai. [Kontrak dan pemulihan](../adapters/README.md#model-per-peran).

## Interaksi jarak jauh

CLI dan Telegram memakai Core serta checkpoint yang sama. Persetujuan Telegram per room untuk live mengikat hash eksekusi dan ID approval tahap authorize. [Notifikasi](../adapters/notifications.py) dikirim di luar transaksi. Kegagalan balasan tidak mengubah status pekerjaan atau intent. [Pemulihan](../adapters/README.md#keputusan-dan-notifikasi).

## Siklus fase 5

[Operasi](operations.py) mengikat ID jadwal, awal, akhir dan konfigurasi ke keputusan. Periksa mandat sebelum dispatch dan ulangi batas kirim sebelum reservasi RECONCILING. Satu waktu reservasi per room menjadi sumber hitungan. Siklus latar mencatat kendala validasi sebagai `deferred` bila checkpoint belum berubah dan dapat memilih room lain. Panggilan langsung tetap melaporkan kesalahan.

[Pemantauan](outcomes.py) menyimpan waktu periksa berikut sebelum memulai lookup. Hasil belum pasti tetap AWAITING_RESULT. Kesalahan dibatasi secara terpisah dari retry build dan rekonsiliasi upload. Hasil final bersumber menutup kompetisi ke COMPLETED. Klaim dan pembayaran masing-masing menambah bukti tanpa memindahkan state. [Alur operator](../README.md#operasi-berkala).

## Batas waktu dan pemulihan setelah audit

Hitung usia preflight sejak awal pemeriksaan. Durasi 60 detik atau lebih tidak mengizinkan send. Bila worker terlambat dan checkpoint masih sama, biaya valid tetap dicatat dan kegagalan mengikuti kebijakan tahap. Bila checkpoint sudah berubah, jangan terapkan hasil lama. Reservasi lookup yang telah tersimpan tetap dihitung setelah restart. Jika batasnya habis, tunggu keputusan operator sebelum lookup lanjutan. [Bukti audit](../changes/2026-12-14-audit-0-5.md).
