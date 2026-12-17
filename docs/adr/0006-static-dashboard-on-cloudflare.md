# 0006. Static dashboard at spotify.vvizh.com, fed by a JSON export committed by the ingest job

- Status: Accepted; host name superseded by 0007 (`listening.vvizh.com`)
- Date: 2026-12-17

## Context

The marts only live in `spotify.duckdb`, a file built on the runner and thrown away. Nobody can see the output of the pipeline without cloning the repo. The portfolio (vvizh.com) links to this repo, and its other works each live on a `*.vvizh.com` subdomain served by Cloudflare Workers static assets.

The dashboard has to keep the properties of [ADR 0004](0004-duckdb-and-github-actions.md): no server, no database to host, no cloud account beyond what is already used, and nothing that breaks when the laptop is off.

## Decision

- **Export, not query.** After `dbt build`, the ingest job runs `pipeline/export_site.py`, which reads only the marts and writes one small JSON file, `site/data/dashboard.json`. The file holds aggregates (daily plays, the hour-by-weekday grid, top artists and tracks), never raw rows.
- **Deterministic file.** The JSON contains no wall-clock time: its "as of" stamp is the newest play in the data. The job commits it only when it changed, in its own commit (`site: refresh dashboard data`), after the raw-data commit of [ADR 0005](0005-raw-ndjson-in-repo.md).
- **Build-free site.** `site/` is plain HTML, CSS and JavaScript that draws SVG charts from the JSON. No framework, no npm, no build step.
- **Hosting.** Cloudflare Workers static assets (`wrangler.jsonc`, `assets.directory: ./site`), deployed by Workers Builds from the GitHub repo, with the custom domain `spotify.vvizh.com`. A build watch path of `site/*` keeps raw-data commits from triggering deploys.
- **Honest empty state.** Until the first plays are ingested, the committed JSON has zero plays and the page says so instead of showing sample data.

## Options considered

- **DuckDB-WASM in the browser reading Parquet:** a nice demo, but it ships several MB of WebAssembly to draw four charts, and the page would need the raw rows public in a second format.
- **Evidence.dev or Observable Framework:** good BI-as-code tools, but they add a Node toolchain and a build step to a Python repo for a single page.
- **Streamlit or a small API:** needs a running server, which is what ADR 0004 removed.
- **Deploy from GitHub Actions with `wrangler deploy`:** works, but needs a Cloudflare API token stored as a GitHub secret. Workers Builds pulls from the repo instead, the same way vvizh.com is deployed.
- **Keep the JSON out of git and build it on Cloudflare:** the Workers Builds image would have to install uv, dbt and DuckDB and rebuild every model on each deploy.

## Consequences

- The dashboard is at most one ingest run behind the data, about an hour.
- Derived data is committed. It is small (kilobytes) and only changes when plays arrive.
- Each changed JSON triggers one Cloudflare build: at most one per hour, well inside the free build quota.
- Connecting the repo in the Cloudflare dashboard and adding the custom domain is a manual, one-time step by the owner.
- When a mart column the export reads changes, `pipeline/export_site.py` and its tests change with it.
