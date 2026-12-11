# Lima agent MakeFun Control

Kelima role ini adalah spesialisasi logis. Dispatcher memberi satu role, satu tindakan, data checkpoint, dan path room pada setiap panggilan. Satu runtime Hermes dapat memainkan role berbeda pada giliran berikutnya dengan konteks dari file. Konteks dibentuk ulang dari checkpoint dan dokumen, sehingga Reviewer dapat memeriksa artefak tanpa bergantung pada chat Executor.

| Nama role | Kapan dijalankan | Kontrak hasil |
| --- | --- | --- |
| [Scout](scout.md) | Saat impor katalog atau peluang baru | [Katalog](../contracts/catalog.schema.json) untuk `discover`, [shortlist](../contracts/scout.schema.json) untuk `run` |
| [Research](research.md) | Setelah Scout memberi `PROCEED` | [Research dan brief](../contracts/research.schema.json) |
| [Executor](executor.md) | Setelah brief siap atau ada revisi yang masih dalam anggaran | [Eksekusi](../contracts/execution.schema.json) |
| [Review](reviewer.md) | Ketika artefak dan bukti kandidat tersedia | [Review](../contracts/review.schema.json) |
| [Submitter](submitter.md) | Ketika intent tersimpan dan kandidat lolos, atau perlu rekonsiliasi | [Hasil pengiriman](../contracts/submission.schema.json) dan [receipt](../contracts/receipt.schema.json) |

## Pemeliharaan

Dokumen peran memuat batas kewenangan, kondisi berhenti, dan bentuk hasil. Prosedur yang dapat dipakai beberapa peran berada di [skill](../skills/README.md). Saat menambah tugas peran, cek ukuran konteks dan pastikan tindakan tetap dapat selesai pada satu panggilan atau menyatakan blocker. Ubah routing di [Orchestrator](../orchestrator/README.md) hanya jika perubahan memang memerlukan transisi baru.
