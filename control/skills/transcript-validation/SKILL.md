---
name: transcript-validation
description: "Validasi rekaman proses wajib MakeFun terhadap sumber, sesi, jenis, cakupan, dan kandidat yang dinilai. Gunakan saat Review atau Submitter memeriksa syarat transcript."
---

# Validasi transkrip proses

## Masukan

Ambil ID syarat dengan `kind: transcript`, aturan rekaman dari sumber, serta entri bertipe `transcript` dalam `execution.evidence`.

## Langkah

1. Catat apa yang diminta sumber. Bedakan rekaman diskusi, sesi produksi, log tool, atau jenis arsip tertentu bila aturan membedakannya.
2. Pastikan entri bukti tersedia, bisa dibuka sesuai format, dan byte-nya cocok dengan manifest. Periksa kecocokan sesi, jenis rekaman, cakupan waktu, dan kandidat berdasarkan rujukan yang dapat dibuktikan.
3. Periksa apakah transkrip yang akan dibagikan memang boleh disertakan. Bila ada data yang tidak dapat dibagikan, catat hambatannya dan minta artefak yang sesuai aturan. Pertahankan keterlacakan bukti yang sebenarnya.
4. Bedakan `FAIL` karena transkrip wajib tidak ada atau bertentangan dengan aturan, dan `BLOCKED` karena asal bukti yang ada belum dapat diverifikasi. Tanpa entri `transcript`, engine memberi `FAIL` pada syarat transkrip.
5. Untuk Review, catat `basis` pada ID yang sama. Untuk Submitter, hentikan preflight jika bukti wajib tidak cocok. Gunakan [evidence-validation](../evidence-validation/SKILL.md) untuk pemeriksaan bukti lain.

## Hasil

Sertakan ID syarat, file, dan dasar verifikasi. Klaim lulus memerlukan bukti tentang jenis dan provenance, lebih dari sekadar nama file yang cocok. [Aturan validasi engine](../../orchestrator/contracts.py)
