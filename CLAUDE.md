# spotify-elt

Riwayat dengar Spotify: GitHub Actions tiap jam → NDJSON bulanan di `data/raw/` → dbt di DuckDB. Lihat `README.md`.

## Perintah

- `uv sync` — pasang dependensi
- `uv run ruff check . && uv run ruff format --check . && uv run pytest` — lint dan unit test
- `cd dbt_spotify && uv run dbt deps && SPOTIFY_RAW_GLOB=../tests/fixtures/raw/*.jsonl uv run dbt build --profiles-dir .` — transformasi dengan fixture
- `uv run python -m pipeline.extract` — ambil data sungguhan (butuh `.env`)

## Aturan

- Jangan tampilkan atau commit isi `.env`, `.spotify_cache`, atau refresh token.
- `data/raw/` hanya ditulis oleh `pipeline/extract.py`; jangan diedit tangan.
- Commit data dari workflow memakai awalan `data:`.

## Aturan dokumentasi

- Setiap perubahan yang di-commit memperbarui `CHANGELOG.md` di commit yang sama.
- Keputusan yang sulit diubah dicatat sebagai ADR baru di `docs/adr/` (ADR yang diterima tidak diubah; buat yang baru dan tandai yang lama "Digantikan oleh NNNN").
- Fitur menengah ke atas punya spesifikasi di `docs/specs/` sebelum dikerjakan; status di `docs/roadmap.md`.
- Bahasa dokumen: Indonesia. Peta dokumen: `docs/README.md`.
