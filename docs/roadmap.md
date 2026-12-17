# Roadmap

| Feature | Status | Docs |
| --- | --- | --- |
| DuckDB + GitHub Actions pipeline, no GCP | In progress | [Spec](specs/duckdb-pipeline.md) |
| Import history from the old GCS buckets | Ready to run | [Spec](specs/duckdb-pipeline.md#legacy-import-pipelineimport_legacypy) |
| Backfill from Spotify's *Extended Streaming History* export | Planned | — |
| Dashboard at spotify.vvizh.com from a JSON export of the marts | In progress: live at spotify.vvizh.com (empty state, deployed by hand); waits for the first plays and for Workers Builds to be connected to the repo | [Spec](specs/dashboard.md), [ADR 0006](adr/0006-static-dashboard-on-cloudflare.md) |
| Write-up of findings (listening hours, top artists, heavy rotation) | Planned | — |
