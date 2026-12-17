# Spesifikasi: pipeline DuckDB + GitHub Actions

- Status: Dikerjakan
- Tanggal: 2026-12-17
- Keputusan terkait: [ADR 0002](../adr/0002-duckdb-dan-github-actions.md), [ADR 0003](../adr/0003-data-mentah-ndjson-di-repo.md)

## Tujuan

Pipeline riwayat dengar Spotify yang **benar-benar jalan tanpa server**, bisa di-clone dan dijalankan siapa pun dengan satu perintah, dan tidak kehilangan lagu.

Masalah versi lama (Prefect + GCS + BigQuery) yang diselesaikan:

1. Jadwal harian, padahal endpoint `recently-played` hanya menyimpan 50 lagu terakhir: lagu ke-51 dan seterusnya dalam sehari hilang.
2. Tahap GCS → BigQuery tidak ada di kode; dbt membaca dataset `spotify_data`, script membuat `spotify_raw`.
3. `prefect.yaml` menunjuk `spotify_etl_flow`, fungsi sebenarnya `spotify_elt_flow`, jadi deployment gagal.
4. Kode masih memakai endpoint `audio-features` yang sudah ditutup Spotify untuk aplikasi baru (November 2024).
5. `dim_tracks` memakai `select distinct` dengan kolom `popularity` yang berubah dari waktu ke waktu, sehingga test `unique` pada `track_id` gagal begitu satu lagu diputar dua kali dengan popularitas berbeda.
6. Biaya operasional (worker yang harus menyala, service account key) jauh di atas ukuran datanya.

## Desain

```
Spotify Web API ──(GitHub Actions, tiap jam)──▶ data/raw/recently_played/YYYY-MM.jsonl ──▶ dbt-duckdb ──▶ spotify.duckdb
   refresh token di GitHub Secrets                 di-commit ke repo                       staging → dim/fct → mart
```

### Extract (`pipeline/extract.py`)

- Tukar `SPOTIFY_REFRESH_TOKEN` dengan access token lewat `POST https://accounts.spotify.com/api/token`.
- Kursor = `played_at` terbaru di file mentah yang sudah ada. **Tidak ada file state terpisah**: data adalah state-nya, jadi tidak mungkin keduanya tidak sinkron.
- Panggil `GET /v1/me/player/recently-played?limit=50&after=<kursor ms>`, ikuti `next` bila ada (maksimal 10 halaman sebagai pengaman).
- Ratakan tiap item menjadi satu baris: `played_at`, lagu, artis utama, semua artis, album, durasi, popularitas, explicit, konteks (playlist/album/artis), `ingested_at`.
- Gabungkan ke file bulanan menurut bulan `played_at` (UTC), buang duplikat berdasarkan `played_at`, urutkan. Menulis ulang file yang sama menghasilkan isi yang sama (idempoten).
- Kode keluar 0 bila tidak ada lagu baru.

### Transform (`dbt_spotify/`, adapter `dbt-duckdb`)

- Source `spotify_raw.recently_played` membaca file mentah lewat `read_json` dengan kolom bertipe eksplisit. Lokasi file diatur `SPOTIFY_RAW_GLOB` (bawaan `../data/raw/recently_played/*.jsonl`), CI memakai fixture.
- `stg_spotify__recently_played`: buang duplikat (`qualify row_number()`), waktu lokal memakai var `timezone` (bawaan `Asia/Jakarta`).
- Dimensi `dim_tracks`, `dim_artists`, `dim_albums` mengambil versi terbaru per id; `dim_dates` dari tanggal lokal.
- Fakta `fct_listening_history` (incremental, satu baris per putar) dan `fct_track_plays`.
- Mart `listening_patterns`, `top_artists_daily`, `track_popularity`.
- Test: `unique`/`not_null` pada kunci, `relationships` fakta → dimensi, `accepted_values` kategori, `accepted_range` jam 0–23, source freshness (peringatan setelah 6 jam).

### Orkestrasi (`.github/workflows/`)

- `ingest.yml`: cron tiap jam (menit 17) dan manual. Extract → commit `data/` bila ada perubahan → `dbt build` sebagai gerbang kualitas. Data mentah di-commit **sebelum** dbt, jadi kegagalan model tidak menghilangkan data.
- `ci.yml`: setiap push dan PR. `ruff`, `pytest`, `dbt build` terhadap fixture.

### Yang dihapus

Prefect (`flows/`, `prefect.yaml`), GCS dan BigQuery (`utils/`, `setup_*.sh`, `deploy.sh`, profil BigQuery), endpoint yang tidak dipakai lagi (audio features, top tracks, playlist, playback), script runner yang argumennya diabaikan, dokumentasi yang membahas stack lama, dan `llms-full.txt` (salinan dokumentasi Prefect 4 MB).

## Tes

- `pytest`: perataan item (termasuk konteks kosong dan lagu lokal tanpa id), kursor dari file kosong dan berisi, penggabungan dengan duplikat dan lintas bulan, idempotensi, penukaran token, paginasi `next`, perintah utama dengan HTTP palsu.
- `dbt build` terhadap fixture: semua model dan test lulus.

## Kriteria selesai

- [x] Tidak ada lagi dependensi Prefect, GCS, atau BigQuery.
- [ ] `uv run pytest` dan `dbt build` (fixture) lulus di laptop (sudah) dan di CI (belum di-push).
- [ ] Workflow ingest berjalan tiap jam dan meng-commit data baru (butuh tiga secret di GitHub, lihat README).
- [ ] README menjelaskan cara menjalankan dari nol.

## Di luar cakupan (lihat roadmap)

- Mengisi riwayat lama dari *Extended Streaming History*.
- Dashboard dan tulisan temuan di vvizh.com.
