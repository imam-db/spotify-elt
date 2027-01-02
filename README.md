# spotify-elt

My Spotify listening history, fetched **every hour** by GitHub Actions, stored as NDJSON in this repo, and modelled with **dbt on DuckDB**. No servers to look after and no data warehouse to pay for.

[![My days, pressed into a record: a vinyl record with one ring per day and one dot per song](site/preview.png)](https://listening.vvizh.com)

**Site: [listening.vvizh.com](https://listening.vvizh.com)**. It opens with the last days as a vinyl record: one ring per day, one dot per song. Behind it are the listening sessions on one long cassette tape, rankings by period, weekly charts with movement, a page per artist, a year in review, Indonesian music vs music from abroad, and a page on how the pipeline itself is doing. The site is static and reads JSON exports of the marts. Artist and track names link back to Spotify, as Spotify's design guidelines ask ([ADR 0007](docs/adr/0007-listening-subdomain-and-spotify-attribution.md)).

![Architecture: a Cloudflare cron starts a GitHub Actions job every hour. It fetches Spotify plays, commits monthly NDJSON to this repo, builds staging, dimension, fact and mart models with dbt in DuckDB, and exports JSON for the site](docs/architecture.svg)

Source: [`docs/architecture.excalidraw`](docs/architecture.excalidraw). Open it at excalidraw.com, edit, and export SVG over `docs/architecture.svg`.

| Layer | Tool | Notes |
| --- | --- | --- |
| Extract | Python + `requests` ([pipeline/extract.py](pipeline/extract.py)) | Cursor read from the data itself; no state file |
| Raw storage | Monthly NDJSON in `data/raw/` | Idempotent, de-duplicated, readable diffs |
| Transform | dbt + DuckDB ([dbt_spotify/](dbt_spotify/)) | 32 models: 1 staging, 5 intermediate, 4 dimension, 2 fact and 20 marts; 129 data tests and 4 unit tests |
| Serve | JSON export per page ([pipeline/export_stats.py](pipeline/export_stats.py)) + static site ([site/](site/)) on Cloudflare | Totals, and the single plays of the last 30 days for the record and the tape; refreshed by the hourly job ([ADR 0006](docs/adr/0006-static-dashboard-on-cloudflare.md)) |
| Schedule & CI | GitHub Actions ([.github/workflows/](.github/workflows/)) | `ingest` every hour, started by a Cloudflare cron; `ci` on every PR |

Earlier versions ran on Prefect, then on Cloud Run with BigQuery. Why this one is simpler: [ADR 0004](docs/adr/0004-duckdb-and-github-actions.md).

## Why hourly

The `recently-played` endpoint only keeps the **last 50 plays**. Fetch once a day and every play beyond the 50th is gone for good. Hourly runs are safe for about three hours of non-stop music between runs.

GitHub runs scheduled workflows on a best-effort basis, so a slot can start late or not at all. The site's Worker therefore starts the ingest itself ([ADR 0012](docs/adr/0012-cloudflare-cron-starts-the-hourly-ingest.md)): a cron at :17 every hour calls `workflow_dispatch`, and a backup cron every 10 minutes starts it if nothing ran in the last 70 minutes ([0010](docs/adr/0010-backup-cron-every-ten-minutes.md)). GitHub's own schedule stays every three hours, as the fallback if the Worker's token stops working. The Worker needs one secret, a fine-grained token for this repo with only "Actions: read and write":

```bash
npx wrangler secret put GH_DISPATCH_TOKEN
```

## Models

| Model | Contents |
| --- | --- |
| `stg_spotify__recently_played` | One row per play, de-duplicated, hour and day in local time (`timezone` var, default `Asia/Jakarta`) |
| `dim_tracks`, `dim_artists`, `dim_albums` | Latest attributes per id |
| `dim_dates` | Gap-free calendar from the first to the last day with data |
| `fct_listening_history` | Incremental, one row per play |
| `fct_track_plays` | Play summary per track |
| `listening_patterns` | Plays by day of week × hour |
| `top_artists_daily` | Top 10 artists per day |
| `track_popularity` | Play frequency next to Spotify popularity |
| `int_plays` | One row per play for the stats marts, with the album's release year, the age of the music at the play and a reissue flag |
| `int_session_plays`, `listening_sessions` | Sessionization: plays with less than 30 minutes of silence between them form one session ([spec](docs/specs/listening-sessions.md)) |
| `int_artist_origin` | Each artist as local, abroad or unknown ([Artist origin](#artist-origin)) |
| `top_by_period`, `weekly_charts`, `chart_movement`, `artist_stats`, `year_summary`, … | Rankings and pages of the site ([spec](docs/specs/listening-stats.md)) |
| `origin_by_period`, `origin_monthly`, `top_local_artists` | Share of Indonesian music per period and month |
| `age_by_period`, `decades_by_period`, `age_monthly` | Time machine: median age of the music, new music and reissue shares, oldest track, plays per release decade |

Tests cover unique keys, fact → dimension relationships, hour range, accepted values and source freshness (warns after 6 hours).

## Run it

Needs [uv](https://docs.astral.sh/uv/).

```bash
uv sync

# Transformations only, on sample data (no Spotify account needed)
cd dbt_spotify
uv run dbt deps
SPOTIFY_RAW_GLOB=../tests/fixtures/raw/*.jsonl uv run dbt build --profiles-dir .
```

The result is `spotify.duckdb` with `staging` and `marts` schemas.

### With your own Spotify account

1. Create an app in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and register the redirect URI `http://127.0.0.1:8888/callback`.
2. Copy `.env.example` to `.env` and fill in `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET`.
3. Get a refresh token (opens a browser to log in), then put it in `.env` as `SPOTIFY_REFRESH_TOKEN`:
   ```bash
   uv run python scripts/get_refresh_token.py
   ```
4. Run:
   ```bash
   uv run python -m pipeline.extract
   cd dbt_spotify && uv run dbt build --profiles-dir .
   ```

### Schedule it on GitHub

Store three secrets, then run the `ingest` workflow once by hand:

```bash
gh secret set SPOTIFY_CLIENT_ID
gh secret set SPOTIFY_CLIENT_SECRET
gh secret set SPOTIFY_REFRESH_TOKEN
gh workflow run ingest
```

### Import history from the old GCS pipeline

```bash
gcloud storage cp -r gs://<bucket>/raw/spotify ./legacy_raw
uv run python -m pipeline.import_legacy ./legacy_raw
```

### Import your full history (Extended Streaming History)

Request it on spotify.com: Account, Privacy settings, tick *Extended streaming history*. Spotify emails a link, usually within days. Unzip it **outside** the repo, then:

```bash
uv run python -m pipeline.import_history ~/Downloads/my_spotify_data/Spotify\ Extended\ Streaming\ History
```

Only an allowlist of fields is written to `data/raw/streaming_history/`: no IP address, country, platform or user name. Episodes, audiobooks, local files and incognito streams are dropped ([ADR 0008](docs/adr/0008-extended-streaming-history-backfill.md)). The dbt models do not read these files yet; see the [listening stats spec](docs/specs/listening-stats.md).

## Artist origin

The site splits plays into Indonesian, abroad and not yet known artists ([ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md)). An ISRC prefix names the registrant, not the artist, so origin comes from [dbt_spotify/seeds/artist_origin.csv](dbt_spotify/seeds/artist_origin.csv), kept by hand. To find artists that still need one:

```bash
uv run python -m pipeline.suggest_origins           # most played first, with ISRC prefixes and the default guess
uv run python -m pipeline.suggest_origins --append  # add them to the seed with an empty origin
uv run python -m pipeline.suggest_origins --musicbrainz --append  # also ask Wikidata and MusicBrainz; the country goes into `note`
```

Every Monday the site's Worker starts `.github/workflows/origins.yml`, which does this on its own (GitHub's schedule is only its fallback, three hours later): it runs the last of these commands and opens a pull request when there are new artists, with suggested countries in `note` ([spec](docs/specs/weekly-origin-suggestions.md)). The owner fills `origin` on that branch and merges; it can also be started by hand from the Actions tab. It needs the repo setting "Allow GitHub Actions to create and approve pull requests".

Spotify's API has no country for an artist. With `--musicbrainz` the script first looks for the Spotify artist ID on [Wikidata](https://www.wikidata.org/wiki/Property:P1902) ([pipeline/wikidata.py](pipeline/wikidata.py)) and [MusicBrainz](https://musicbrainz.org/doc/MusicBrainz_API), an open music database: that match is exact. When the two name different countries, it suggests nothing. For the artists neither links, it asks MusicBrainz by ISRC and then by exact name, at one request a second ([pipeline/musicbrainz.py](pipeline/musicbrainz.py)). The answer lands in `note`, never in `origin`; a match by name only is starred in the list and marked "check" in the note, since another artist can share the name. Fill `origin` with a country code (`ID` for Indonesia); an empty cell means not decided yet. dbt warns when unknown artists carry more than 10% of plays.

## Site

`site/` is plain HTML, CSS and JavaScript; there is no build step. Six pages (`index`, `chart`, `artists`, `artist`, `year`, `pipeline`) share `styles.css` and `js/common.js`. The font is in `site/fonts/`, and `tools/link-preview.html` draws the picture shown for shared links. `js/record.js` draws the record on the overview ([visual style](docs/specs/visual-style.md)) and `js/clock.js` draws the listening clock on the year page, and on the overview where the record cannot be drawn. `/pipeline` also reads the last week of ingest runs from GitHub's API in the browser; its slot rules in `js/slots.js`, and when the Worker starts a run, are tested with `node --test tests/site/*.test.cjs tests/site/*.test.mjs`. After `dbt build`, the ingest job runs

```bash
uv run python -m pipeline.export_stats  # spotify.duckdb -> site/data/{overview,recent,index,record}.json, charts/, artists/, years/
                                        # and dbt_spotify/target -> site/data/pipeline.json (models, tests, last results)
```

and commits the files that changed. Cloudflare Workers Builds deploys `site/` ([wrangler.jsonc](wrangler.jsonc)). To look at it locally, with the same clean URLs (`/artist?id=…`) as production:

```bash
npx wrangler dev
```

## Tests

```bash
uv run ruff check . && uv run pytest
node --test tests/site/*.test.cjs tests/site/*.test.mjs
```

## Docs

[Changelog](CHANGELOG.md) · [ADRs](docs/adr/README.md) · Specs: [pipeline](docs/specs/duckdb-pipeline.md), [dashboard](docs/specs/dashboard.md), [listening stats](docs/specs/listening-stats.md), [local, time machine, pipeline](docs/specs/listening-angles.md), [visual style](docs/specs/visual-style.md), [weekly origin suggestions](docs/specs/weekly-origin-suggestions.md) · [Roadmap](docs/roadmap.md)
