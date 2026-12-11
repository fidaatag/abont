# Arsitektur repo dan room

ABONT memisahkan pedoman yang dipakai berulang dari artefak tugas. Satu checkout ABONT dapat mendampingi beberapa room yang masing-masing memiliki brief, proyek, dan riwayat sendiri. Ketika dokumen ABONT berubah, room lama masih bisa dirujuk ke revisi panduan saat tugas dimulai.

## Lokasi dan sumber yang berlaku

| Sumber | Berlaku untuk | Periksa pertama kali ketika |
| --- | --- | --- |
| [`AGENTS.md`](../AGENTS.md) | Instruksi umum untuk penggunaan ABONT | Sesi baru dimulai |
| [`agents/`](../agents/README.md) | Kontrak peran yang reusable | Tugas berpindah peran |
| [`.agents/skills/`](../.agents/skills/README.md) | Prosedur per tahap | Peran memilih metode pengerjaan |
| [`.codex/agents/`](../.codex/agents/README.md) | Pemetaan peran ke profil Codex | Sesi induk akan menggunakan subagent |
| [`templates/room/`](../templates/room/README.md) | Struktur awal tugas | Room baru dibuat |
| `brief.md` dan sumber di room | Persyaratan sebuah tugas | Ada perbedaan tafsir atau kriteria baru |
| `work.md`, `review.md`, dan `delivery.md` di room | Kandidat, keputusan, dan bukti | Melanjutkan pekerjaan atau melakukan audit |

## Cara menempatkan data

- Simpan praktik yang berguna untuk beberapa tugas di repo ABONT, dengan contoh fiktif di [`examples/`](../examples/README.md).
- Simpan kode dan dokumen suatu tugas di `project/` dalam room. File Markdown di akar room menyimpan keputusan dan bukti yang memberi konteks pada artefak.
- Gunakan room terpisah di direktori saudara seperti `../abont-rooms/`. Inisialisasi riwayat Git room secara terpisah. File kecil yang aman untuk dibagikan bisa dilacak bersama artefak.
- Simpan file runtime, kredensial, raw log, dan transkrip privat di lokasi yang aksesnya sesuai. Template memiliki aturan ignore untuk pola umum. Periksa file yang masuk commit sebelum menyertakannya dalam paket atau tautan.
- Jika folder room dipindah, perbarui rujukan checkout ABONT dan sumber bukti absolut yang masih relevan. Pilih tautan relatif untuk file dalam room bila memungkinkan.

## Pin revisi untuk audit

Tulis revisi ABONT dan identitas kandidat sebagai dua nilai berbeda. Revisi panduan menjelaskan proses yang diikuti. Identitas kandidat menjelaskan isi yang diuji dan mungkin diserahkan. Saat melanjutkan room lama dengan panduan yang sudah berubah, catat perubahan proses yang memengaruhi kriteria atau keputusan.
