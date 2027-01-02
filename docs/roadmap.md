# Roadmap

| Feature | Status | Docs |
| --- | --- | --- |
| DuckDB + GitHub Actions pipeline, no GCP | In progress | [Spec](specs/duckdb-pipeline.md) |
| Import history from the old GCS buckets | Ready to run | [Spec](specs/duckdb-pipeline.md#legacy-import-pipelineimport_legacypy) |
| Backfill from Spotify's *Extended Streaming History* export | In progress: importer ready; waits for the export from Spotify, then catalog enrichment and `int_plays` | [Spec](specs/listening-stats.md), [ADR 0008](adr/0008-extended-streaming-history-backfill.md) |
| Last.fm-style listening stats: periods, weekly charts, artist and year pages, new design | In progress: marts and export (#18), mock-ups agreed, site rebuilt (#19); waits for the full history and album art (phase 1) | [Spec](specs/listening-stats.md) |
| Dashboard at listening.vvizh.com from a JSON export of the marts | Done: real data since 2026-12-17, deployed by Workers Builds on changes to `site/`; moved from spotify.vvizh.com for Spotify's guidelines (ADR 0007) | [Spec](specs/dashboard.md), [ADR 0006](adr/0006-static-dashboard-on-cloudflare.md) |
| Local vs abroad, time machine and data kitchen (`/pipeline`) | Built: origin (#25), time machine (#26), pipeline facts (#27), site pages (#29) | [Spec](specs/listening-angles.md), [ADR 0011](adr/0011-artist-origin-from-a-seed.md) |
| Weekly pull request with origin suggestions for new artists | Done: built (#39), started from Cloudflare (#40), first pull request opened 2026-12-22 (#41) | [Spec](specs/weekly-origin-suggestions.md), [ADR 0011](adr/0011-artist-origin-from-a-seed.md) |
| New look: the listening history as a lit vinyl record | Done 2027-01-02, smooth on the owner's phone | [Spec](specs/visual-style.md), [ADR 0014](adr/0014-a-lit-record-as-the-site-look.md) |
| Listening sessions: songs played in a row as one strip of cassette tape | Version A built from dbt model to page (`/sessions`); waits for the release | [Spec](specs/listening-sessions.md) |
| Write-up of findings (listening hours, top artists, heavy rotation) | Planned | — |
