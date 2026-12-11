---
name: validation
description: "Uji artefak, cocokkan syarat wajib, dan validasi bukti atau transkrip dari revisi MakeFun yang sama. Gunakan pada eksekusi, review, dan preflight."
---

# Validasi kandidat dan bukti

Pakai brief, manifest Execution, daftar syarat, dan instruksi dari sumber. Pastikan file berada dalam room dan kandidat yang diteruskan sama dengan yang diuji.

1. **testing.** Jalankan cek rencana dan catat perintah atau langkah manual, hasilnya, dan kriteria yang didukung.
2. **requirements-validation.** Hubungkan setiap syarat wajib ke bukti konkret. Tentukan kondisi lolos atau alasan saat belum bisa dinilai.
3. **functional-testing.** Jalankan jalur penggunaan normal serta kasus tepi yang penting bagi brief. Catat kondisi lingkungan dan keterbatasan, seperti cek statis tanpa browser.
4. **transcript-validation.** Jika diwajibkan, cocokkan sesi, revisi, jenis evidence, cakupan, dan format dengan aturan bounty. Gunakan bukti asli yang diizinkan. Bila syarat asal transkrip tidak bisa dibuktikan, laporkan hasilnya.
5. **evidence-validation.** Cocokkan path dan hash. Periksa bahwa bukti memang menunjukkan hasil yang diklaim dan hubungan ke ID syarat jelas.

Executor menulis hasil aktual dalam `execution.json` melalui output worker. Reviewer menulis dasar keputusan ke review. Submitter mengulang bagian preflight yang memengaruhi pengiriman. [Kontrak Execution](../../contracts/execution.schema.json) · [Kontrak Review](../../contracts/review.schema.json)
