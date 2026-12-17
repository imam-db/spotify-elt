"""Import raw files written by the old GCS pipelines into data/raw.

Both earlier versions wrote flat JSONL rows (one per play) to GCS:
  Feb 2026: gs://<bucket>/raw/spotify/YYYY/MM/DD/*.jsonl
  Oct 2026: gs://<bucket>/raw/spotify/recently_played/dt=YYYY-MM-DD/*.jsonl

Download them first, then point this script at the folder:

    gcloud storage cp -r gs://<bucket>/raw/spotify ./legacy_raw
    uv run python -m pipeline.import_legacy ./legacy_raw

Merging is idempotent, so running it twice, or over files the hourly
job already has, adds nothing.
"""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from pipeline.extract import RAW_DIR, Row, merge_rows

log = logging.getLogger("import_legacy")


def _utc_iso(value: str | None) -> str | None:
    """Old `ingestion_timestamp` values have no offset but were UTC."""
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.isoformat()


def legacy_to_row(old: dict) -> Row | None:
    """Map one legacy row to the current schema. Rows without a track id are skipped."""
    if not old.get("played_at") or not old.get("track_id"):
        return None
    artists = old.get("all_artists") or [
        {"id": old.get("artist_id"), "name": old.get("artist_name")}
    ]
    return {
        "played_at": old["played_at"],
        "track_id": old["track_id"],
        "track_name": old.get("track_name"),
        "duration_ms": old.get("duration_ms"),
        "popularity": old.get("popularity"),
        "explicit": old.get("explicit"),
        "isrc": old.get("isrc"),
        "artist_id": old.get("artist_id"),
        "artist_name": old.get("artist_name"),
        "artists": [{"id": a.get("id"), "name": a.get("name")} for a in artists],
        "album_id": old.get("album_id"),
        "album_name": old.get("album_name"),
        "album_type": old.get("album_type"),
        "album_release_date": old.get("album_release_date"),
        "context_type": None,  # the old pipelines did not keep the play context
        "context_uri": None,
        "ingested_at": old.get("_loaded_at") or _utc_iso(old.get("ingestion_timestamp")),
    }


def read_legacy(folder: Path) -> Iterator[dict]:
    for path in sorted(folder.rglob("*.jsonl")):
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def import_folder(folder: Path, raw_dir: Path = RAW_DIR) -> tuple[int, int]:
    """Return (rows read, rows added)."""
    old_rows = list(read_legacy(folder))
    rows = [r for r in (legacy_to_row(o) for o in old_rows) if r]
    return len(old_rows), merge_rows(rows, raw_dir)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m pipeline.import_legacy <folder>")
    read, added = import_folder(Path(sys.argv[1]))
    log.info("Rows read: %d, new rows: %d", read, added)


if __name__ == "__main__":
    main()
