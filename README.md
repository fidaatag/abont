# ABONT

ABONT adalah repo panduan kerja untuk mengerjakan tugas proyek bersama AI. Ubah brief menjadi kriteria yang bisa diuji, kerjakan hasilnya di ruang kerja khusus, lalu minta Reviewer memeriksa revisi yang akan kamu serahkan. Catatan tiap tahap membantu orang atau agent lain melanjutkan pekerjaan tanpa harus membaca ulang seluruh chat.

Versi awal menyediakan dokumentasi, tiga profil agent, enam skill, template room, dan satu contoh lokal yang bisa dijalankan. Kamu bisa menjalankan alurnya sendiri atau meminta Codex membantu satu tahap. Keputusan pengiriman ada pada pemilik pekerjaan.

## Mulai dari sini

| Tujuanmu | Buka |
| --- | --- |
| Mau mencoba alur kerja tanpa memakai brief sungguhan | [Contoh catatan rilis](examples/release-notes/README.md) |
| Sudah punya tugas yang ingin dikerjakan | [Buat room pertama](#buat-room-pertama) |
| Baru masuk sebagai AI atau mengambil alih pekerjaan | [Instruksi repo](AGENTS.md), lalu `README.md` dan `AGENTS.md` di room yang dipilih |
| Mau memahami alur, status, dan handoff | [Siklus kerja](docs/lifecycle.md) dan [pemeriksaan ulang](docs/audit.md) |
| Mau menulis skill atau agent baru | [Panduan penulisan](docs/authoring.md) |

## Cara kerjanya

```mermaid
flowchart TD
    A["Brief dan sumber"] --> B["Analyst menulis kriteria dan rencana"]
    B --> C["Executor membuat artefak dan menjalankan cek"]
    C --> D{"Keputusan Reviewer"}
    D -->|REVISE| C
    D -->|BLOCKED| E["Catat hambatan dan syarat lanjut"]
    D -->|PASS| F["Pemilik memutuskan pengiriman"]
    F -->|Dikirim| G["Simpan bukti penerimaan"]
```

| Peran | Pekerjaan | Hasil yang diserahkan |
| --- | --- | --- |
| [Analyst](agents/analyst.md) | Membaca sumber, merumuskan kriteria penerimaan, dan merancang cara mengeceknya | Brief yang bisa ditelusuri dan rencana siap dikerjakan |
| [Executor](agents/executor.md) | Mengerjakan rencana, menjalankan cek, dan mencatat revisi yang diuji | Artefak, identitas revisi, dan bukti |
| [Reviewer](agents/reviewer.md) | Memeriksa hasil terhadap brief, termasuk cek yang masih belum dijalankan | Keputusan `PASS`, `REVISE`, atau `BLOCKED` |
| Pemilik pekerjaan | Menentukan prioritas, menjawab hambatan yang mengubah lingkup, dan memutuskan pengiriman | Keputusan dan bukti penerimaan bila ada |

**Agent** memegang tanggung jawab satu tahap. **Skill** berisi prosedur yang bisa dipakai oleh beberapa peran. **Room** menyimpan brief, artefak, bukti, dan keputusan untuk satu tugas. Contoh sederhananya, Executor dan Reviewer sama-sama memakai skill verifikasi. Masing-masing mencatat cek yang benar-benar ia jalankan.

## Peta repo

| Folder | Isi dan kapan diperiksa |
| --- | --- |
| [`agents/`](agents/README.md) | Panduan Analyst, Executor, dan Reviewer. Baca untuk menjalankan peran secara manual atau meninjau kontraknya. |
| [`.agents/`](.agents/README.md) | Lokasi sumber skill tingkat repo. Indeks di [`.agents/skills/`](.agents/skills/README.md) membantu memilih skill berdasarkan tugas. |
| [`.codex/`](.codex/README.md) | Integrasi opsional untuk Codex. [`.codex/agents/`](.codex/agents/README.md) menyimpan profil yang merujuk ke panduan di `agents/`. |
| [`docs/`](docs/README.md) | Arsitektur, transisi status, prinsip pemeriksaan, dan pedoman pemeliharaan dokumentasi. |
| [`templates/`](templates/README.md) | [Template room](templates/room/README.md) beserta petunjuk, file tahap, dan direktori artefak. Salin untuk setiap tugas baru. |
| [`examples/`](examples/README.md) | Contoh fiktif lengkap dengan input, artefak yang bisa dijalankan, bukti cek, dan contoh keputusan. |

Repo melacak panduan dan contoh. Secara default, room kerja dibuat sebagai direktori lokal di luar checkout agar setiap tugas dapat memiliki riwayat Git sendiri. [Panduan arsitektur](docs/architecture.md) menjelaskan batas antara keduanya.

## Buat room pertama

Butuh akses baca repo, Git, dan editor teks. Jika kamu baru pertama kali membuka ABONT, ambil checkout dengan akun GitHub yang punya akses.

```sh
git clone https://github.com/fidaatag/abont.git
cd abont
```

Jalankan perintah berikut dari akar checkout pada shell macOS atau Linux.

```sh
room=../abont-rooms/catatan-rilis
mkdir -p ../abont-rooms
mkdir "$room" && cp -R templates/room/. "$room/" && git -C "$room" init
```

Pilih slug yang menggambarkan tugas. `mkdir "$room"` akan berhenti jika room itu sudah ada. Buka room yang sudah ada untuk melanjutkan pekerjaan, atau pilih nama lain untuk tugas baru.

1. Buka `README.md` di room. Isi nama tugas, lokasi checkout ABONT, dan status awal `DRAFT`.
2. Isi `brief.md` dengan kebutuhan, sumber, output, dan batas. Gunakan ID seperti `AC-01` agar ceknya mudah dirujuk.
3. Jalankan peran Analyst untuk mengisi `analysis.md`. Pindah ke pengerjaan ketika rencana mencakup kriteria wajib dan hambatan penting sudah jelas.
4. Jalankan peran Executor untuk membuat artefak di `project/` serta mencatat revisi dan hasil cek di `work.md`.
5. Minta Reviewer membaca brief dan memeriksa revisi yang sama. Catat hasilnya di `review.md`. Perbarui `delivery.md` ketika menyiapkan serah terima.

### Pakai bersama Codex

Buka Codex dari akar ABONT agar skill dan profil repo dapat ditemukan. Beri path absolut room serta tahap yang diinginkan. Gunakan path yang berada dalam akses workspace sesi itu.

> Buka room `/path/ke/abont-rooms/catatan-rilis`. Baca README dan AGENTS di room, lalu gunakan peran Analyst untuk mengubah brief menjadi rencana. Tautkan setiap kriteria wajib ke satu cara pengecekan. Simpan hasil di analysis.md.

Jika kamu ingin delegasi, minta Codex memanggil `abont_analyst`, `abont_executor`, atau `abont_reviewer` secara eksplisit. Kamu juga bisa meminta skill secara langsung, misalnya `$abont-verify-work` di Codex CLI. Dengan AI lain, berikan tautan atau isi file `AGENTS.md`, panduan peran, dan skill yang diperlukan. Lihat [pemetaan profil](.codex/agents/README.md) dan [indeks skill](.agents/skills/README.md).

## Kapan pekerjaan siap diserahkan

- Semua kriteria wajib memiliki hasil cek yang bisa ditelusuri.
- Bukti dan keputusan Reviewer menunjuk revisi artefak yang sama.
- `delivery.md` memuat tujuan, daftar berkas, dan keputusan pemilik.
- Jika pengiriman sudah terjadi, bukti penerimaan atau status konfirmasinya tercatat.

Untuk revisi setelah review, jalankan kembali cek yang terdampak dan minta Reviewer menilai revisi baru. Untuk hasil pengiriman yang belum jelas, periksa bukti penerimaan sebelum mempertimbangkan pengiriman ulang. [Panduan pemeriksaan ulang](docs/audit.md) memuat langkahnya.
