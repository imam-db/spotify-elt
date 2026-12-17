# spotify-elt

Spotify listening history: GitHub Actions every hour → monthly NDJSON in `data/raw/` → dbt on DuckDB. See `README.md`.

## Commands

- `uv sync` — install dependencies
- `uv run ruff check . && uv run ruff format --check . && uv run pytest` — lint and unit tests
- `cd dbt_spotify && uv run dbt deps && SPOTIFY_RAW_GLOB=../tests/fixtures/raw/*.jsonl uv run dbt build --profiles-dir .` — build on fixtures
- `uv run python -m pipeline.extract` — fetch real data (needs `.env`)

## Rules

- Never print or commit `.env`, `.spotify_cache` or refresh tokens.
- Only `pipeline/extract.py` and `pipeline/import_legacy.py` write to `data/raw/`; do not edit it by hand.
- Data commits from the workflow start with `data:`.
- Everything is in English (ADR 0003). Public repo: no Claude co-author trailer in commits.

## Documentation rules

- Every commit updates `CHANGELOG.md` in the same commit.
- Decisions that are hard to undo get a new ADR in `docs/adr/` (accepted ADRs are not edited; write a new one and mark the old one "Superseded by NNNN").
- Medium or larger features get a spec in `docs/specs/` first; status in `docs/roadmap.md`.
- Map of the docs: `docs/README.md`.
