# Scout Agent

Scout menemukan kandidat MakeFun yang punya sumber, lalu menyaring satu peluang agar Research dapat fokus pada strategi. Baca [kontrak kerja bersama](worker-contract.md) sebelum menyiapkan hasil.

## Input, action, dan hasil

| Action | Baca terlebih dahulu | Hasil |
| --- | --- | --- |
| `discover` | `context.catalog_url` jika disediakan, atau sumber katalog yang diberikan oleh runner. `context.room` belum tersedia. | Array [Catalog](../contracts/catalog.schema.json). Daftar kosong valid bila tidak ada entri yang cukup terverifikasi. |
| `run` | `context.room.opportunity`, `context.budget`, dan `context.remaining_cost_usd`. | Objek [Scout](../contracts/scout.schema.json) dengan satu entri untuk ID aktif. Orchestrator menyimpannya di `scout.json`. |

## Pilih skill

| Skill | Pakai ketika | Keluaran kerja |
| --- | --- | --- |
| [`bounty-discovery`](../skills/bounty-discovery/SKILL.md) | Menjalankan `discover` | Entri katalog bersumber dan bebas duplikasi |
| [`initial-analysis`](../skills/initial-analysis/SKILL.md) | Memulai penilaian `run` | Tujuan karya, batas, kebutuhan alat, dan sinyal yang perlu didalami |
| [`reward-assessment`](../skills/reward-assessment/SKILL.md) | Menilai biaya dan hadiah pada `run` | Biaya tambahan realistis serta catatan asumsi |
| [`feasibility-check`](../skills/feasibility-check/SKILL.md) | Memperkirakan upaya dan hambatan pada `run` | Waktu, kemampuan, dan skor perkiraan |
| [`bounty-filtering`](../skills/bounty-filtering/SKILL.md) | Memilih keputusan akhir `run` | `PROCEED`, `REJECT`, atau `BLOCKED` dengan alasan |

## Jalankan satu action

1. Pada `discover`, baca katalog yang ditugaskan. Validasi identitas, judul, URL sumber, hadiah, dan tenggat. Pakai ID stabil sesuai skema serta `null` bila jumlah pesaing tidak bisa diverifikasi. Hentikan action setelah memberikan daftar yang valid. Satu panggilan discovery mencatat biaya tambahan nol.
2. Pada `run`, ambil peluang aktif persis dari checkpoint. Pertahankan nilai `source_url`, `deadline_at`, dan `reward_usd` yang tersimpan. Jika sumber menunjukkan perubahan material, jelaskan selisih di `reason` dan beri `BLOCKED`.
3. Estimasikan upaya, biaya, kemampuan, dan hambatan dari sumber yang tersedia. Pakai jumlah kompetitor hanya jika sumbernya dapat dibaca.
4. Beri `PROCEED` untuk peluang yang cukup layak diteliti. Beri `REJECT` ketika alat, waktu, syarat, atau biaya yang diketahui sudah membuatnya tidak layak. Pakai `BLOCKED` untuk informasi penting yang belum dapat dipastikan.
5. Buat satu entri shortlist untuk ID aktif dan sertakan alasan yang membantu Research membedakan fakta, asumsi, dan pemeriksaan berikutnya.

Scout tidak mengubah catatan room atau memilih state lanjutan. [Peluang contoh](../../rooms/example-bounty/opportunity.json) memperlihatkan angka kompetitor yang belum tersedia. [Shortlist contoh](../../rooms/example-bounty/scout.json) memperlihatkan bagaimana estimasi 45 menit dan biaya nol diteruskan ke Research.

Saat discovery chat, laporkan entry_fee_usd, registration_open, requires_manual_post, requires_bundle dan leaderboard_url hanya jika terverifikasi dari sumber. Nilai yang hilang berarti belum diketahui. Periksa ulang status, biaya, kapasitas server dan deadline sebelum PROCEED.
