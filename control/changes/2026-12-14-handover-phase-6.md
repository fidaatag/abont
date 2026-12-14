# Handover Phase 6 · Codex PC

14 Desember 2026, 18.28–18.31 WIB · Acuan [ebeae42](https://github.com/fidaatag/abont/commit/ebeae42359c3d14ed6700caaa0906deced2f5c9b)

## Tujuan dan perubahan

Pemilik akan memindahkan integrasi ke MacBook Air M1 8 GB. Sebelumnya, keputusan tentang peran Codex, urutan uji OpenCode, pengalaman MK1 dan MK2, serta batas izin tersebar di beberapa dokumen dan percakapan. [Handover](../../docs/phase-6-handover.md) menyatukan prompt awal, pemeriksaan host, baseline sintetis dan prosedur pemulihan untuk sesi baru.

- [README](../../README.md) dan [AGENTS.md](../../AGENTS.md) mengarahkan pemilik dan Codex ke titik mulai yang sama.
- [Blueprint](../../docs/blueprint.md#matriks) dan [rencana uji](../tests/README.md#integrasi) menghubungkan urutan operasional 6A–6H dengan enam skenario penerimaan yang sudah ada. Nomor INT dan definisi lulus tetap sama.
- Mulai dari inventaris Mac dan uji lokal. Periksa runtime dan sesi sebelum memilih pilot. Jalankan pengujian kanal, pemulihan dan periode 24 jam sesuai kesiapan host dan mandat. Simpan posisi terakhir agar sesi berikutnya tidak mengulangi pengiriman.
- Codex berperan sebagai engineer. OpenCode menjadi kandidat runtime pertama. Identitas model, bridge recorder, kit native dan akses provider tetap harus dibuktikan pada proses sebenarnya. Tidak ada perubahan kode, policy, jadwal atau izin.

## Pemeriksaan dan batas

Kedua blok shell diperiksa sintaksnya. Blok baseline dijalankan di lingkungan pengembangan terpisah untuk memeriksa contoh. Sebanyak 108 dari 108 tes lulus. CLI dan chat mencapai AWAITING_RESULT dengan hash paket yang cocok dengan receipt simulasi masing-masing. Tautan lokal dan pemeriksaan whitespace Git lulus. Pemeriksaan host khusus macOS, layanan eksternal dan pilot aktual belum dijalankan. Handover tidak mengaktifkan bot atau memberi mandat live.

Bila prosedur perlu direvisi, perbarui dokumen dan tautan terkait. Tidak ada migrasi atau rollback database. Pertahankan riwayat bukti yang dibuat selama integrasi.
