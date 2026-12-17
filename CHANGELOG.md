# Changelog

Semua perubahan penting pada spotify-elt dicatat di sini. Yang terbaru di atas.

| Tanggal | PR / Commit | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-17 | branch `fix/portfolio-ready` | Ganti stack ke DuckDB + GitHub Actions tanpa GCP dan Prefect; ingest tiap jam; model dbt dipindah dan diperbaiki; test dan CI | [Spesifikasi](docs/specs/pipeline-duckdb.md), [ADR 0002](docs/adr/0002-duckdb-dan-github-actions.md), [ADR 0003](docs/adr/0003-data-mentah-ndjson-di-repo.md) |
| 2026-02-10 | `91d42cb` | Data lebih lengkap dari API (semua artis, detail album, audio features), state kursor incremental di GCS, model dimensi dan fakta | [ADR 0001](docs/adr/0001-stack-awal-prefect-gcs-bigquery.md) |
| 2026-02-10 | `0b9e0ae` | Versi pertama: flow Prefect harian Spotify → GCS, model dbt untuk BigQuery | [ADR 0001](docs/adr/0001-stack-awal-prefect-gcs-bigquery.md) |

## 2026-12-17 — DuckDB + GitHub Actions

### Ditambah

- `pipeline/extract.py`: tukar refresh token, ambil `recently-played` setelah kursor (mengikuti `next`), ratakan ke satu baris per putar, gabungkan ke `data/raw/recently_played/YYYY-MM.jsonl` tanpa duplikat. Kursor diambil dari data, tanpa file state.
- `scripts/get_refresh_token.py`: login sekali di laptop untuk mendapatkan refresh token.
- Workflow `ingest` (tiap jam, commit data lalu `dbt build` dan source freshness) dan `ci` (ruff, pytest, `dbt build` terhadap fixture).
- 13 unit test untuk extract; fixture NDJSON untuk dbt.
- Kolom baru: ISRC, semua artis, tipe dan tanggal rilis album, konteks putar (playlist/album/artis).
- Test dbt: relasi fakta → dimensi, rentang jam, nilai yang diizinkan, kombinasi unik di mart, source freshness.
- Dokumentasi: `CHANGELOG.md`, `docs/adr/` (0001–0003), `docs/specs/pipeline-duckdb.md`, `docs/roadmap.md`, `CLAUDE.md`.

### Diubah

- Gudang data dari BigQuery ke DuckDB (`dbt-duckdb`); SQL dipindah ke dialek DuckDB.
- Jadwal dari harian ke tiap jam.
- Jam dan hari dengar dihitung dalam waktu lokal (var `timezone`, bawaan `Asia/Jakarta`), bukan UTC.
- Staging dimaterialisasi sebagai table; schema bernama `staging` dan `marts` (macro `generate_schema_name`).
- `dim_dates` menjadi kalender tanpa celah, termasuk hari tanpa putar.
- `dbt-core` dipin `<1.12` karena dependensi barunya gagal dibangun di jaringan dengan inspeksi TLS.

### Diperbaiki

- Lagu ke-51 dan seterusnya per hari hilang karena jadwal harian.
- Tahap GCS → BigQuery tidak ada di kode; nama dataset sumber (`spotify_data`) tidak cocok dengan yang dibuat script (`spotify_raw`).
- `prefect.yaml` menunjuk fungsi `spotify_etl_flow` yang tidak ada (seharusnya `spotify_elt_flow`).
- `dim_tracks` gagal test `unique` begitu satu lagu diputar dengan popularitas berbeda; dimensi kini mengambil versi terbaru per id.
- Kursor diambil dari item pertama respons dengan anggapan urutan; kini dari nilai terbesar di data.
- Pesan jelas bila Spotify menolak refresh token (`invalid_grant`).

### Dihapus

- Prefect, GCS, BigQuery, dan semua script setup/deploy-nya.
- Endpoint yang tidak dipakai pipeline: audio features (ditutup Spotify untuk app baru sejak November 2024), top tracks/artists, saved tracks, playlist, playback.
- Script runner yang argumennya diabaikan flow, `examples_usage.py`, `test_spotify_auth.py`, `test_gcs_connection.py`.
- Sembilan dokumen tentang stack lama dan `llms-full.txt` (salinan dokumentasi Prefect 4 MB).
