# 0003. Data mentah disimpan sebagai NDJSON bulanan di repo, kursor diambil dari data

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

Tanpa GCS ([0002](0002-duckdb-dan-github-actions.md)), data mentah butuh tempat yang bertahan di antara jalannya GitHub Actions. Versi lama juga menyimpan kursor di file state terpisah, yang bisa tidak sinkron dengan data (misalnya upload berhasil tapi state gagal disimpan, atau sebaliknya).

## Keputusan

- Data mentah di-commit ke repo sebagai `data/raw/recently_played/YYYY-MM.jsonl`, satu file per bulan menurut `played_at` (UTC), diurutkan dan tanpa duplikat (kunci `played_at`).
- Kursor incremental = `played_at` terbesar di file-file itu. Tidak ada file state.
- Penulisan idempoten: menjalankan extract dua kali dengan respons yang sama tidak mengubah file.
- Workflow meng-commit data sebelum menjalankan dbt, supaya kegagalan transformasi tidak menghilangkan data.

## Pilihan lain yang ditimbang

- **Cloudflare R2 / S3** — data tidak terlihat publik, tapi menambah akun, key, dan kode upload/download. Bisa dipakai nanti bila repo dipublikasikan dan riwayat dengar ingin dirahasiakan.
- **GitHub Actions cache/artifact** — kedaluwarsa (artifact 90 hari, cache 7 hari tanpa akses); tidak cocok sebagai penyimpanan permanen.
- **Commit file `.duckdb`** — biner, diff tidak terbaca, dan konflik bila dua jalan bertabrakan.
- **File per jalan (seperti versi lama)** — ribuan file kecil per tahun; file bulanan cukup kecil dan diff-nya terbaca.

## Akibat

- Riwayat git menjadi log audit data.
- **Bila repo dipublikasikan, riwayat dengar ikut terbuka.** Putuskan ini sebelum mengubah repo menjadi publik.
- Setiap jam ada paling banyak satu commit bot. Riwayat commit jadi ramai; commit data diberi awalan `data:` supaya mudah disaring (`git log --invert-grep --grep "^data:"`).
