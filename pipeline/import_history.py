"""Import Spotify's Extended Streaming History export into data/raw (ADR 0008).

Request the export on spotify.com (Account > Privacy settings > Extended
streaming history), unzip it outside the repo, then run:

    uv run python -m pipeline.import_history <folder>

Only an allowlist of fields is written: IP address, country, platform and the
other account and device fields in the export never reach the repo. Episodes,
audiobooks, local files and incognito streams are dropped. Merging is
idempotent on (played_at, track_id), so running it twice adds nothing.
"""

from __future__ import annotations

import json
import logging
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger("import_history")

HISTORY_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "streaming_history"
FILE_GLOB = "Streaming_History_Audio_*.json"
TRACK_PREFIX = "spotify:track:"

# The only keys written to the repo. Anything else in the export is dropped.
KEPT_KEYS = (
    "played_at",
    "track_id",
    "ms_played",
    "track_name",
    "artist_name",
    "album_name",
    "reason_start",
    "reason_end",
    "shuffle",
    "skipped",
)

Row = dict[str, Any]


def _utc_iso(ts: str) -> str:
    """'2019-03-04T12:34:56Z' (or with an offset) -> '2019-03-04T12:34:56Z'."""
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_row(item: dict) -> tuple[Row | None, str | None]:
    """Map one export row; return (row, None) or (None, reason it was dropped)."""
    uri = item.get("spotify_track_uri") or ""
    if not uri.startswith(TRACK_PREFIX):
        return None, "not a track (episode, audiobook or local file)"
    if item.get("incognito_mode"):
        return None, "incognito"
    if not item.get("ts"):
        return None, "no timestamp"
    row = {
        "played_at": _utc_iso(item["ts"]),
        "track_id": uri[len(TRACK_PREFIX) :],
        "ms_played": int(item.get("ms_played") or 0),
        "track_name": item.get("master_metadata_track_name"),
        "artist_name": item.get("master_metadata_album_artist_name"),
        "album_name": item.get("master_metadata_album_album_name"),
        "reason_start": item.get("reason_start"),
        "reason_end": item.get("reason_end"),
        "shuffle": item.get("shuffle"),
        "skipped": item.get("skipped"),
    }
    assert tuple(row) == KEPT_KEYS
    return row, None


def read_export(folder: Path) -> Iterator[dict]:
    files = sorted(folder.rglob(FILE_GLOB))
    if not files:
        raise SystemExit(f"No {FILE_GLOB} files under {folder}")
    for path in files:
        with path.open(encoding="utf-8") as f:
            yield from json.load(f)


def _key(row: Row) -> tuple[str, str]:
    return row["played_at"], row["track_id"]


def _read_jsonl(path: Path) -> list[Row]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def merge(rows: Iterable[Row], out_dir: Path = HISTORY_DIR) -> int:
    """Merge rows into monthly files; return the number of new rows. Idempotent."""
    by_month: dict[str, list[Row]] = {}
    for row in rows:
        by_month.setdefault(row["played_at"][:7], []).append(row)

    added = 0
    out_dir.mkdir(parents=True, exist_ok=True)
    for month, new_rows in sorted(by_month.items()):
        path = out_dir / f"{month}.jsonl"
        existing = {_key(r): r for r in _read_jsonl(path)}
        for row in new_rows:
            if _key(row) not in existing:
                existing[_key(row)] = row
                added += 1
        tmp = path.with_suffix(".jsonl.tmp")
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            for k in sorted(existing):
                f.write(json.dumps(existing[k], ensure_ascii=False, sort_keys=True) + "\n")
        tmp.replace(path)
    return added


def import_folder(folder: Path, out_dir: Path = HISTORY_DIR) -> dict:
    """Import every export file under folder; return counts for the log."""
    dropped: Counter[str] = Counter()
    kept: list[Row] = []
    read = 0
    for item in read_export(folder):
        read += 1
        row, reason = to_row(item)
        if row is None:
            dropped[reason] += 1
        else:
            kept.append(row)
    added = merge(kept, out_dir)
    return {"read": read, "kept": len(kept), "dropped": dict(dropped), "added": added}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m pipeline.import_history <folder>")
    counts = import_folder(Path(sys.argv[1]))
    log.info("Rows read: %d, kept: %d, new: %d", counts["read"], counts["kept"], counts["added"])
    for reason, n in sorted(counts["dropped"].items()):
        log.info("Dropped (%s): %d", reason, n)


if __name__ == "__main__":
    main()
