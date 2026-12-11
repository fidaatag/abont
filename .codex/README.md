# Integrasi Codex

Folder ini menyimpan [profil custom agent](agents/README.md) untuk sesi Codex yang dibuka dari checkout ABONT. Setiap profil menunjuk pada panduan peran sehingga spesifikasi kerja dapat dibaca manusia dan AI lain dari sumber yang sama.

Mulai sesi dari akar repo. Untuk menjalankan profil, sebutkan nama peran dan berikan path room. Model, akses, dan izin mengikuti sesi induk. Untuk AI lain atau sesi tanpa fitur subagent, buka file di [`agents/`](../agents/README.md) secara langsung.

Jika suatu profil tidak tersedia, periksa lokasi TOML, nama profil, serta dukungan custom agent pada versi Codex yang dipakai. Format dan lokasi konfigurasi dijelaskan dalam [dokumentasi subagent Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents).
