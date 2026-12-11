# Indeks skill ABONT

Setiap subfolder menyimpan satu `SKILL.md`. Gunakan skill sesuai pekerjaan dan tahap yang aktif. Skill bisa dijalankan dengan membaca file langsung atau memanggilnya lewat AI yang mendukung Agent Skills.

| Skill | Gunakan untuk | Hasil |
| --- | --- | --- |
| [`abont-assess-brief`](abont-assess-brief/SKILL.md) | Membaca brief awal atau memeriksa persyaratan yang berubah | Kriteria, sumber, batas, dan pertanyaan yang tersisa |
| [`abont-plan-work`](abont-plan-work/SKILL.md) | Menyusun urutan pengerjaan dan cek dari brief yang cukup jelas | Rencana yang dapat dijalankan Executor |
| [`abont-execute-work`](abont-execute-work/SKILL.md) | Membuat artefak atau menerapkan temuan review | Kandidat yang dapat diidentifikasi dan catatan pengerjaan |
| [`abont-verify-work`](abont-verify-work/SKILL.md) | Menjalankan cek dan menautkan hasil ke kriteria | Bukti cek yang bisa diulang |
| [`abont-review-work`](abont-review-work/SKILL.md) | Menilai kelayakan kandidat berdasarkan brief dan bukti | Keputusan review dengan temuan |
| [`abont-prepare-delivery`](abont-prepare-delivery/SKILL.md) | Menyiapkan serah terima kandidat yang lolos | Daftar berkas, tujuan, keputusan pengiriman, dan status konfirmasi |

Contoh pemakaian dari Codex CLI adalah `$abont-verify-work` dengan path room dan kandidat. Jika sebuah pekerjaan lintas tahap, gunakan satu skill pada satu waktu dan simpan hasilnya sebelum lanjut.

Saat menambah skill, pilih nama yang menggambarkan tugas, letakkan pemicu di `description`, dan tautkan referensi dari `SKILL.md`. Ikuti [panduan penulisan](../../docs/authoring.md) dan perbarui tabel ini jika skill berubah.
