# spotify-elt

Riwayat dengar Spotify saya, diambil **tiap jam** oleh GitHub Actions, disimpan sebagai NDJSON di repo ini, lalu dimodelkan dengan **dbt di DuckDB**. Tanpa server, tanpa akun cloud, tanpa biaya.

```
Spotify Web API ──(GitHub Actions, tiap jam)──▶ data/raw/recently_played/YYYY-MM.jsonl ──▶ dbt-duckdb ──▶ spotify.duckdb
                                                  di-commit ke repo                       staging → dim/fct → mart
```

| Lapisan | Alat | Catatan |
| --- | --- | --- |
| Extract | Python + `requests` ([pipeline/extract.py](pipeline/extract.py)) | Kursor diambil dari data yang sudah ada, tanpa file state |
| Penyimpanan mentah | NDJSON bulanan di `data/raw/` | Idempoten, tanpa duplikat, diff terbaca |
| Transformasi | dbt + DuckDB ([dbt_spotify/](dbt_spotify/)) | 1 staging, 4 dimensi, 2 fakta, 3 mart, 36 test |
| Jadwal & CI | GitHub Actions ([.github/workflows/](.github/workflows/)) | `ingest` tiap jam, `ci` di setiap push/PR |

Kenapa bukan BigQuery + Prefect seperti versi pertama? Lihat [ADR 0002](docs/adr/0002-duckdb-dan-github-actions.md).

## Kenapa tiap jam

Endpoint `recently-played` hanya menyimpan **50 lagu terakhir**. Kalau diambil sekali sehari, lagu ke-51 dan seterusnya hilang selamanya. Tiap jam aman sampai sekitar 3 jam musik nonstop di antara dua jalan.

## Model

| Model | Isi |
| --- | --- |
| `stg_spotify__recently_played` | Satu baris per putar, duplikat dibuang, jam/hari dalam waktu lokal (var `timezone`, bawaan `Asia/Jakarta`) |
| `dim_tracks`, `dim_artists`, `dim_albums` | Atribut terbaru per id |
| `dim_dates` | Kalender tanpa celah dari hari pertama sampai terakhir ada data |
| `fct_listening_history` | Incremental, satu baris per putar |
| `fct_track_plays` | Ringkasan putar per lagu |
| `listening_patterns` | Putar per hari-dalam-minggu × jam |
| `top_artists_daily` | 10 artis teratas per hari |
| `track_popularity` | Frekuensi putar vs popularitas di Spotify |

Test mencakup kunci unik, relasi fakta → dimensi, rentang jam, nilai yang diizinkan, dan freshness sumber (peringatan setelah 6 jam).

## Menjalankan

Butuh [uv](https://docs.astral.sh/uv/).

```bash
uv sync

# Transformasi saja, dengan data contoh (tanpa akun Spotify)
cd dbt_spotify
uv run dbt deps
SPOTIFY_RAW_GLOB=../tests/fixtures/raw/*.jsonl uv run dbt build --profiles-dir .
```

Hasilnya ada di `spotify.duckdb` (schema `staging` dan `marts`).

### Dengan akun Spotify sendiri

1. Buat app di [Spotify Developer Dashboard](https://developer.spotify.com/dashboard), daftarkan redirect URI `http://127.0.0.1:8888/callback`.
2. Salin `.env.example` ke `.env`, isi `SPOTIFY_CLIENT_ID` dan `SPOTIFY_CLIENT_SECRET`.
3. Ambil refresh token (membuka browser untuk login):
   ```bash
   uv run python scripts/get_refresh_token.py
   ```
   Isi `SPOTIFY_REFRESH_TOKEN` di `.env`.
4. Jalankan:
   ```bash
   uv run python -m pipeline.extract
   cd dbt_spotify && uv run dbt build --profiles-dir .
   ```

### Menjadwalkan di GitHub

Simpan tiga secret di repo, lalu jalankan workflow `ingest` sekali secara manual:

```bash
gh secret set SPOTIFY_CLIENT_ID
gh secret set SPOTIFY_CLIENT_SECRET
gh secret set SPOTIFY_REFRESH_TOKEN
gh workflow run ingest
```

## Test

```bash
uv run ruff check . && uv run pytest
```

## Dokumentasi

[CHANGELOG](CHANGELOG.md) · [ADR](docs/adr/README.md) · [Spesifikasi](docs/specs/pipeline-duckdb.md) · [Roadmap](docs/roadmap.md)
