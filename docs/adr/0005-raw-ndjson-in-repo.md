# 0005. Raw data as monthly NDJSON in the repo; the cursor comes from the data

- Status: Accepted
- Date: 2026-12-17

## Context

Without GCS ([0004](0004-duckdb-and-github-actions.md)), raw data needs a place that survives between GitHub Actions runs. The earlier versions also kept the cursor in a separate state file, which can drift from the data if one write succeeds and the other fails.

## Decision

- Raw data is committed as `data/raw/recently_played/YYYY-MM.jsonl`, one file per month of `played_at` (UTC), sorted and de-duplicated on `played_at`.
- The incremental cursor is the largest `played_at` in those files. There is no state file.
- Writes are idempotent: the same API response twice leaves the files unchanged.
- The workflow commits data before running dbt, so a failing model never loses data.
- The repo is meant to be public, and the listening history becomes public with it. The owner accepted this on 2026-12-17.

## Options considered

- **Cloudflare R2 / S3:** keeps the history private but adds an account, keys and upload/download code.
- **GitHub Actions cache or artifacts:** they expire (cache after 7 days unused, artifacts after 90 days).
- **Committing the `.duckdb` file:** binary, unreadable diffs, and conflicts if two runs overlap.
- **One file per run (as before):** thousands of small files a year; monthly files stay small with readable diffs.

## Consequences

- Git history doubles as an audit log of the data.
- Anyone can see what was played and when, which hints at daily routines.
- Up to one bot commit an hour. Data commits start with `data:` so they are easy to filter (`git log --invert-grep --grep "^data:"`).
