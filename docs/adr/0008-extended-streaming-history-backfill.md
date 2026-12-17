# 0008. Backfill from Spotify's Extended Streaming History, stripped and enriched

- Status: Accepted
- Date: 2026-12-17

## Context

The Web API only returns the last 50 plays, so the pipeline's history starts on the day it first ran (15 December 2026). A Last.fm-style page (periods, weekly charts, artist history, a year in review) needs years of plays.

Spotify's privacy page lets an account holder request their **Extended Streaming History**: JSON files with every stream since the account was created. Each row has these fields:

- the stream itself: `ts` (UTC, when the stream ended) and `ms_played`;
- the item: `spotify_track_uri`, track, artist and album *names*, plus episode and audiobook fields;
- playback details: `reason_start`, `reason_end`, `shuffle`, `skipped`;
- account and device data: `ip_addr`, `conn_country`, `platform`, `offline`, `offline_timestamp` and `incognito_mode`.

It has no artist or album IDs, no artwork and no track duration. This repo is public and commits its raw data (ADR 0005).

## Decision

- **Importer.** `pipeline/import_history.py` reads the export's `Streaming_History_Audio_*.json` files from a local folder and writes `data/raw/streaming_history/YYYY-MM.jsonl`. It keeps the same idempotent monthly-file merge as the hourly job, keyed on `(played_at, track_id)`. The export itself is never committed.
- **What is kept.** Only these fields are written:
  - `played_at` (from `ts`), `ms_played`, `track_id` (from the URI);
  - track, artist and album names;
  - `reason_start`, `reason_end`, `shuffle`, `skipped`.

  Dropped columns: `ip_addr`, `conn_country`, `platform`, `offline`, `offline_timestamp`, `incognito_mode`, and any user name field. Dropped rows: episodes, audiobooks, rows without a track URI, and incognito streams. The importer works from an allowlist, so a new field in a future export is dropped by default.
- **What counts as a play.** A stream of 30 seconds or more, which is the threshold Spotify uses for its own stream counts. Shorter streams are kept in the raw files (for skip statistics) but staging marks them `is_play = false`.
- **Overlap with the API data.** Staging takes history rows only before the first play the API job collected. From that instant the hourly API data is the source. The cut-off is computed from the data, so it needs no config and gives the same result on every run.
- **Enrichment.** A catalog file, `data/raw/catalog/tracks.jsonl`, keeps one row per track. It holds the artist IDs and names, the album ID, name, type and release date, the duration, and a 300 px album image URL.
  - It is filled once per unknown track from the Web API's get-track endpoint, one track per call and slowly. Development-mode apps may not have the batch endpoints, and one call per track stays within rate limits.
  - It is extended by the hourly job from the responses it already gets, so it never needs a second pass.
  - Tracks Spotify no longer serves keep their names from the export and have no IDs or art.

## Options considered

- **Commit the export as is.** Simplest, but it publishes IP addresses, countries and devices.
- **Keep the history out of git and load it from a private store.** Avoids publishing years of listening times, but the repo then cannot rebuild its own marts, which ADR 0005 chose to keep.
- **Match history to the API data by track and a time window.** More precise for plays the two sources both hold, but fuzzy matching can drop or double plays. The cut-off is simple and loses nothing, because the history ends where the API data begins.
- **Use names instead of IDs.** No enrichment needed, but artists with the same name merge, and links back to Spotify (ADR 0007) need IDs.

## Consequences

- The public repo will hold years of play times and track names. That was the choice already made for the hourly data (ADR 0005); this makes it much longer. Only the account holder can request the export, and only they should run the importer.
- The first enrichment run takes a while: a few thousand unique tracks at a slow, polite rate. It can stop and resume, because the catalog is written as it goes.
- Plays from the export and plays from the API differ slightly. API plays have popularity and context; export plays have `ms_played`, skip flags and the reasons a stream started and ended. Marts use only what both sources have, unless a mart says otherwise.
- Requesting the export is a manual step on spotify.com and can take up to 30 days. The importer is built and tested on a fixture before the real file arrives.
