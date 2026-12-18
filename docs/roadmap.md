# Roadmap

| Feature | Status | Docs |
| --- | --- | --- |
| DuckDB + GitHub Actions pipeline, no GCP | In progress | [Spec](specs/duckdb-pipeline.md) |
| Import history from the old GCS buckets | Ready to run | [Spec](specs/duckdb-pipeline.md#legacy-import-pipelineimport_legacypy) |
| Backfill from Spotify's *Extended Streaming History* export | In progress: importer ready; waits for the export from Spotify, then catalog enrichment and `int_plays` | [Spec](specs/listening-stats.md), [ADR 0008](adr/0008-extended-streaming-history-backfill.md) |
| Last.fm-style listening stats: periods, weekly charts, artist and year pages, new design | In progress: marts and export (#18), mock-ups agreed, site rebuilt (#19); waits for the full history and album art (phase 1) | [Spec](specs/listening-stats.md) |
| Dashboard at listening.vvizh.com from a JSON export of the marts | Done: real data since 2026-12-17, deployed by Workers Builds on changes to `site/`; moved from spotify.vvizh.com for Spotify's guidelines (ADR 0007) | [Spec](specs/dashboard.md), [ADR 0006](adr/0006-static-dashboard-on-cloudflare.md) |
| Local vs abroad, time machine and data kitchen (`/pipeline`) | Phase 1 (origin, #25) and phase 2 (time machine, #26) and phase 3 (pipeline facts, #27) built; phases 4–5 (design, site) planned | [Spec](specs/listening-angles.md), [ADR 0011](adr/0011-artist-origin-from-a-seed.md) |
| Write-up of findings (listening hours, top artists, heavy rotation) | Planned | — |
