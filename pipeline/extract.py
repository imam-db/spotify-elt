"""Fetch recently played tracks from Spotify and merge them into monthly NDJSON files.

The incremental cursor comes from the data already on disk (ADR 0005), so there
is no state file that can drift out of sync with the data.

Run:   uv run python -m pipeline.extract
Needs: SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REFRESH_TOKEN
"""

from __future__ import annotations

import json
import logging
import os
import sys
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

TOKEN_URL = "https://accounts.spotify.com/api/token"
RECENTLY_PLAYED_URL = "https://api.spotify.com/v1/me/player/recently-played"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "recently_played"
MAX_PAGES = 10
TIMEOUT = 30

log = logging.getLogger("extract")

Row = dict[str, Any]


def refresh_access_token(
    client_id: str, client_secret: str, refresh_token: str, post: Callable = requests.post
) -> str:
    """Exchange the refresh token for a new access token."""
    resp = post(
        TOKEN_URL,
        data={"grant_type": "refresh_token", "refresh_token": refresh_token},
        auth=(client_id, client_secret),
        timeout=TIMEOUT,
    )
    if resp.status_code == 400:
        # Usually invalid_grant (token revoked). Spotify's message holds no secrets.
        err = resp.json()
        raise SystemExit(
            "Spotify rejected the refresh token: "
            f"{err.get('error')}: {err.get('error_description')}. "
            "Create a new one with scripts/get_refresh_token.py and update the secret."
        )
    resp.raise_for_status()
    body = resp.json()
    if body.get("refresh_token") and body["refresh_token"] != refresh_token:
        # Spotify sometimes rotates refresh tokens. The old one usually keeps working,
        # but say so, so the secret can be updated.
        log.warning("Spotify returned a new refresh token; update SPOTIFY_REFRESH_TOKEN.")
    return body["access_token"]


def fetch_recently_played(
    access_token: str, after_ms: int | None, get: Callable = requests.get
) -> list[dict]:
    """Fetch recently-played items after `after_ms`, following `next` links."""
    params: dict[str, Any] | None = {"limit": 50}
    if after_ms is not None:
        params["after"] = after_ms
    url: str | None = RECENTLY_PLAYED_URL
    items: list[dict] = []
    for _ in range(MAX_PAGES):
        if not url:
            break
        resp = get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=TIMEOUT,
        )
        if resp.status_code >= 400:
            # Spotify's error body says why (e.g. app not allowed for this user); no secrets.
            raise SystemExit(f"Spotify API {resp.status_code}: {resp.text[:500]}")
        body = resp.json()
        page = body.get("items") or []
        items.extend(page)
        url = body.get("next") if page else None
        params = None  # the `next` URL already carries its parameters
    return items


def to_row(item: dict, ingested_at: str) -> Row | None:
    """Flatten one API item into one row. Local files without a track id are skipped."""
    track = item.get("track") or {}
    if not track.get("id"):
        return None
    artists = track.get("artists") or [{}]
    album = track.get("album") or {}
    context = item.get("context") or {}
    return {
        "played_at": item["played_at"],
        "track_id": track["id"],
        "track_name": track.get("name"),
        "duration_ms": track.get("duration_ms"),
        "popularity": track.get("popularity"),
        "explicit": track.get("explicit"),
        "isrc": (track.get("external_ids") or {}).get("isrc"),
        "artist_id": artists[0].get("id"),
        "artist_name": artists[0].get("name"),
        "artists": [{"id": a.get("id"), "name": a.get("name")} for a in artists if a],
        "album_id": album.get("id"),
        "album_name": album.get("name"),
        "album_type": album.get("album_type"),
        "album_release_date": album.get("release_date"),
        "context_type": context.get("type"),
        "context_uri": context.get("uri"),
        "ingested_at": ingested_at,
    }


def _month_key(played_at: str) -> str:
    return played_at[:7]  # "2026-12-17T..." -> "2026-12"


def _read_jsonl(path: Path) -> list[Row]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def latest_played_at(raw_dir: Path = RAW_DIR) -> str | None:
    """Largest `played_at` across the raw files, or None when there is no data yet."""
    files = sorted(raw_dir.glob("*.jsonl"))
    for path in reversed(files):  # newest month first
        rows = _read_jsonl(path)
        if rows:
            return max(r["played_at"] for r in rows)
    return None


def to_epoch_ms(iso: str) -> int:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return int(dt.timestamp() * 1000)


def merge_rows(rows: Iterable[Row], raw_dir: Path = RAW_DIR) -> int:
    """Merge rows into monthly files, dropping duplicates (key: `played_at`).

    Returns the number of genuinely new rows. Idempotent.
    """
    by_month: dict[str, list[Row]] = {}
    for row in rows:
        by_month.setdefault(_month_key(row["played_at"]), []).append(row)

    added = 0
    raw_dir.mkdir(parents=True, exist_ok=True)
    for month, new_rows in by_month.items():
        path = raw_dir / f"{month}.jsonl"
        existing = {r["played_at"]: r for r in _read_jsonl(path)}
        for row in new_rows:
            if row["played_at"] not in existing:
                existing[row["played_at"]] = row
                added += 1
        ordered = [existing[k] for k in sorted(existing)]
        tmp = path.with_suffix(".jsonl.tmp")
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            for r in ordered:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
        tmp.replace(path)
    return added


def run(
    env: dict[str, str] | None = None,
    raw_dir: Path = RAW_DIR,
    post: Callable = requests.post,
    get: Callable = requests.get,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> int:
    env = env if env is not None else dict(os.environ)
    missing = [
        k
        for k in ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "SPOTIFY_REFRESH_TOKEN")
        if not env.get(k)
    ]
    if missing:
        raise SystemExit(f"Missing env: {', '.join(missing)}")

    token = refresh_access_token(
        env["SPOTIFY_CLIENT_ID"], env["SPOTIFY_CLIENT_SECRET"], env["SPOTIFY_REFRESH_TOKEN"], post
    )
    cursor = latest_played_at(raw_dir)
    after_ms = to_epoch_ms(cursor) if cursor else None
    log.info("Cursor: %s", cursor or "(no data yet, fetching the latest 50)")

    items = fetch_recently_played(token, after_ms, get)
    ingested_at = now().isoformat(timespec="seconds")
    rows = [r for r in (to_row(i, ingested_at) for i in items) if r]
    added = merge_rows(rows, raw_dir)
    log.info("Items from API: %d, new rows: %d", len(items), added)
    return added


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    added = run()
    # Used by the workflow for the commit message.
    if gh_output := os.environ.get("GITHUB_OUTPUT"):
        with open(gh_output, "a", encoding="utf-8") as f:
            f.write(f"added={added}\n")


if __name__ == "__main__":
    sys.exit(main())
