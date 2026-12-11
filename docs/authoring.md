# Penulisan dan pemeliharaan panduan

Tulis instruksi supaya pembaca bisa memilih file yang tepat, mengerjakan langkah berikutnya, dan memeriksa hasilnya. Gunakan bahasa Indonesia untuk penjelasan. Pertahankan nama file, ID, dan status sesuai kontrak repo.

## README folder

Jelaskan fungsi folder di paragraf pertama. Daftarkan isi, siapa yang perlu membaca, kapan dipakai, dan file yang menjadi kelanjutan. Untuk folder kerja, jelaskan file yang boleh masuk atau perlu disimpan privat. Khusus folder skill, `SKILL.md` menjadi pintu masuknya.

## Skill

1. Tentukan satu tugas yang berulang dan hasil yang bisa diverifikasi. Gunakan nama huruf kecil dengan tanda hubung, sesuai nama folder, maksimal 64 karakter.
2. Tambahkan frontmatter YAML dengan `name` dan `description`. Sebutkan tindakan, hasil, serta pemicu yang membedakan skill dari prosedur tahap lain.
3. Tulis isi selangkah demi selangkah. Jelaskan masukan, kapan harus berhenti atau meminta data, dan dokumen yang perlu ditulis.
4. Tautkan contoh dan referensi dari `SKILL.md`. Simpan rincian yang hanya relevan pada kasus tertentu di referensi supaya prosedur utama cepat dipindai.
5. Coba pada brief yang ideal dan brief yang masih memiliki satu hambatan penting. Periksa bahwa skill menghasilkan dokumen dan status yang dapat digunakan tahap berikutnya.

[Spesifikasi Agent Skills](https://agentskills.io/specification) · [Panduan Skill Codex](https://learn.chatgpt.com/docs/build-skills)

## Agent dan profil

1. Simpan panduan peran di [`agents/`](../agents/README.md). Definisikan tanggung jawab, masukan, file yang boleh ditulis, kondisi selesai, dan bentuk handoff.
2. Jaga agar perannya bisa dipakai lintas AI. Tautkan prosedur yang sudah ada di skill dan gunakan status yang didefinisikan dalam [siklus kerja](lifecycle.md).
3. Bila mendukung Codex, buat atau sesuaikan TOML di [`.codex/agents/`](../.codex/agents/README.md). Isi `name`, `description`, serta `developer_instructions` yang merujuk ke panduan peran. Tambahkan pengaturan model hanya ketika peran memerlukannya.
4. Gunakan `AGENTS.md` untuk instruksi yang berlaku sepanjang sesi. Tulis arahan yang dapat ditindaklanjuti dan urutkan berdasarkan kapan dibutuhkan.

[Panduan AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Panduan Subagent Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents)

## Cek sebelum menggabungkan perubahan

- Pastikan tautan relatif menuju file atau heading yang benar.
- Cocokkan README folder dengan daftar file dan penjelasan cakupannya. Pastikan folder skill memiliki `SKILL.md`.
- Baca frontmatter YAML dan profil TOML dengan parser. Cocokkan nama, field wajib, dan rujukan peran. Pengerjaan di runtime Codex bisa diuji dari checkout oleh sesi yang berwenang.
- Perbarui template serta contoh jika format handoff atau status berubah. Jalankan ulang contoh bila artefaknya diubah.
- Simpan diagram alur dengan sintaks Mermaid sederhana. Letakkan informasi operasional juga di tabel atau teks agar terbaca ketika diagram belum dirender. [Panduan diagram GitHub](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams)
