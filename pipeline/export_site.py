"""Export the dashboard marts to site/data/dashboard.json (ADR 0006).

Reads only the marts built by dbt. The output holds aggregates, never raw rows,
and no wall-clock time, so it only changes when plays change.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, date, datetime
from pathlib import Path

import duckdb

SCHEMA_VERSION = 1
TIMEZONE = "Asia/Jakarta"
DAILY_WINDOW = 90
TOP_N = 10
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DEFAULT_OUT = Path("site/data/dashboard.json")


def empty() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "timezone": TIMEZONE,
        "as_of": None,
        "totals": {
            "plays": 0,
            "minutes": 0.0,
            "artists": 0,
            "tracks": 0,
            "first_day": None,
            "last_day": None,
        },
        "daily": [],
        "hourly": {"days": DAYS, "plays": [[0] * 24 for _ in DAYS]},
        "top_artists": [],
        "top_tracks": [],
    }


def _iso_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _iso_day(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _rows(con: duckdb.DuckDBPyConnection, sql: str) -> list[tuple]:
    return con.execute(sql).fetchall()


def build(con: duckdb.DuckDBPyConnection) -> dict:
    """Build the dashboard payload from an open connection that has the marts."""
    con.execute("set TimeZone = 'UTC'")
    data = empty()

    plays, minutes, first_day, last_day = _rows(
        con,
        """
        select coalesce(sum(play_count), 0), coalesce(sum(total_minutes), 0),
               min(date_day) filter (where play_count > 0),
               max(date_day) filter (where play_count > 0)
        from marts.daily_listening
        """,
    )[0]
    if not plays:
        return data

    (as_of,) = _rows(con, "select max(last_played_at) from marts.artist_totals")[0]
    (artists,) = _rows(con, "select count(*) from marts.artist_totals")[0]
    (tracks,) = _rows(con, "select count(*) from marts.track_popularity")[0]

    data["as_of"] = _iso_utc(as_of)
    data["totals"] = {
        "plays": int(plays),
        "minutes": round(float(minutes), 2),
        "artists": int(artists),
        "tracks": int(tracks),
        "first_day": _iso_day(first_day),
        "last_day": _iso_day(last_day),
    }

    data["daily"] = [
        {"date": _iso_day(day), "plays": int(n), "minutes": round(float(m), 2)}
        for day, n, m in _rows(
            con,
            f"""
            select date_day, play_count, total_minutes
            from marts.daily_listening
            where date_day > (select max(date_day) from marts.daily_listening) - {DAILY_WINDOW}
            order by date_day
            """,
        )
    ]

    grid = [[0] * 24 for _ in DAYS]
    for dow, hour, n in _rows(
        con, "select day_of_week, played_hour, play_count from marts.listening_patterns"
    ):
        grid[int(dow) - 1][int(hour)] = int(n)
    data["hourly"]["plays"] = grid

    data["top_artists"] = [
        {"id": aid, "name": name, "plays": int(n), "minutes": round(float(m), 2), "tracks": int(t)}
        for aid, name, n, m, t in _rows(
            con,
            f"""
            select artist_id, artist_name, play_count, total_minutes, unique_tracks
            from marts.artist_totals
            order by play_count desc, total_minutes desc, artist_name
            limit {TOP_N}
            """,
        )
    ]

    data["top_tracks"] = [
        {
            "id": tid,
            "name": name,
            "artist_id": aid,
            "artist": artist,
            "plays": int(n),
            "days_in_rotation": int(days),
            "last_played_at": _iso_utc(last),
        }
        for tid, name, aid, artist, n, days, last in _rows(
            con,
            f"""
            select track_id, track_name, artist_id, artist_name,
                total_plays, days_in_rotation, last_played_at
            from marts.track_popularity
            order by total_plays desc, last_played_at desc, track_name
            limit {TOP_N}
            """,
        )
    ]
    return data


def write(data: dict, out: Path) -> bool:
    """Write the payload; return True when the file changed."""
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if out.exists() and out.read_text(encoding="utf-8") == text:
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=os.environ.get("DUCKDB_PATH", "spotify.duckdb"))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if Path(args.db).exists():
        with duckdb.connect(args.db, read_only=True) as con:
            data = build(con)
    else:
        data = empty()

    changed = write(data, args.out)
    print(f"{args.out}: {'updated' if changed else 'unchanged'} ({data['totals']['plays']} plays)")


if __name__ == "__main__":
    main()
