"""Export the stats marts as one JSON file per page (spec listening-stats, phase 2).

Writes under site/data/:

- overview.json: totals, streaks, period rankings with sparklines, the latest
  weekly chart and the last plays;
- recent.json: the last 100 plays;
- record.json: every play of the last 30 days, for the record on the home page;
- sessions.json: the listening sessions of the last 30 days with their plays;
- charts/YYYY-Www.json: one weekly chart per file, the 52 latest weeks;
- artists/<artist_id>.json: one per artist with at least 5 plays;
- years/YYYY.json: one per local calendar year;
- index.json: the weeks, artists and years that have a file;
- pipeline.json: dbt models, tests and their last results (pipeline_facts.py).

The output has no wall-clock time and a file is rewritten only
when its content changes. Files in charts/, artists/ and years/ that the marts no
longer produce are deleted, so the folder always matches the marts.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import duckdb

from pipeline import pipeline_facts

SCHEMA_VERSION = 2
TIMEZONE = "Asia/Jakarta"
DEFAULT_OUT_DIR = Path("site/data")
PERIODS = ["7d", "30d", "90d", "365d", "all"]
KINDS = {"artist": "artists", "album": "albums", "track": "tracks"}
OVERVIEW_TOP = 10
OVERVIEW_RECENT = 10
RECENT = 100
RECORD_DAYS = 30
SESSION_DAYS = 30
SPARK_WEEKS = 12
CHART_WEEKS = 52
ARTIST_MIN_PLAYS = 5
ARTIST_TOP = 10
PAGE_DIRS = ("charts", "artists", "years")
# Spotify IDs are base62; anything else never becomes a file name.
SAFE_ID = re.compile(r"^[0-9A-Za-z]{1,64}$")


def _iso_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _iso_day(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _rows(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> list[dict]:
    cur = con.execute(sql, params or [])
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]


def _num(value: float | None) -> float:
    return round(float(value or 0), 2)


def _item(row: dict, kind: str) -> dict:
    """The fields every ranking row shares; artists carry no artist line."""
    out = {"id": row["item_id"], "name": row["item_name"], "plays": int(row["plays"])}
    if kind != "artist":
        out["artist_id"] = row["artist_id"]
        out["artist"] = row["artist_name"]
    return out


def _sparklines(con, weeks: list[date]) -> dict[tuple[str, str], list[int]]:
    """Plays per item for each of `weeks`, oldest first, zero-filled."""
    position = {week: i for i, week in enumerate(weeks)}
    lines: dict[tuple[str, str], list[int]] = {}
    for row in _rows(
        con,
        """
        select week_start, kind, item_id, plays
        from intermediate.int_weekly_item_plays
        where week_start >= ?
        """,
        [weeks[0]],
    ):
        line = lines.setdefault((row["kind"], row["item_id"]), [0] * len(weeks))
        line[position[row["week_start"]]] = int(row["plays"])
    return lines


def _months(first: date, last: date) -> list[date]:
    months, current = [], first.replace(day=1)
    while current <= last:
        months.append(current)
        current = (current + timedelta(days=32)).replace(day=1)
    return months


def _iso_week(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def _play(row: dict) -> dict:
    return {
        "played_at": _iso_utc(row["played_at"]),
        "track_id": row["track_id"],
        "track": row["track_name"],
        "artist_id": row["artist_id"],
        "artist": row["artist_name"],
        "album_id": row["album_id"],
        "album": row["album_name"],
    }


def _track(row: dict, tracks: list[dict], position: dict) -> int:
    """Position of the played track in tracks, added there the first time."""
    key = row["track_id"] or (row["track_name"], row["artist_name"])
    if key not in position:
        position[key] = len(tracks)
        tracks.append(
            {
                "id": row["track_id"],
                "name": row["track_name"],
                "artist_id": row["artist_id"],
                "artist": row["artist_name"],
                "origin": row["origin"],
            }
        )
    return position[key]


def _record(con: duckdb.DuckDBPyConnection, last_day: date) -> dict:
    """Single plays for the record (spec visual-style), oldest first.

    A play is "day minute track": days since first_day, minutes since local midnight, and
    the position in tracks. One short string per play keeps the file small and its diffs
    to a line per play.
    """
    rows = _rows(
        con,
        """
        select p.played_date, p.played_hour * 60 + minute(p.played_at_local) as minute,
            p.track_id, p.track_name, p.artist_id, p.artist_name,
            coalesce(o.origin_group, 'unknown') as origin
        from intermediate.int_plays as p
        left join intermediate.int_artist_origin as o using (artist_id)
        where p.played_date > ?
        order by p.played_at, p.track_id
        """,
        [last_day - timedelta(days=RECORD_DAYS)],
    )
    first_day = rows[0]["played_date"]
    tracks, position, plays = [], {}, []
    for r in rows:
        track = _track(r, tracks, position)
        plays.append(f"{(r['played_date'] - first_day).days} {int(r['minute'])} {track}")
    return {
        "first_day": _iso_day(first_day),
        "last_day": _iso_day(last_day),
        "tracks": tracks,
        "plays": plays,
    }


def _sessions(con: duckdb.DuckDBPyConnection, last_day: date) -> dict:
    """Listening sessions with their plays (spec listening-sessions), oldest first.

    A play is "start length track": minutes since the session began, minutes listened, and
    the position in tracks.
    """
    rows = _rows(
        con,
        """
        select s.session_number, s.started_at_local, s.session_date, s.minutes,
            date_diff('millisecond', s.started_at, sp.started_at) / 60000.0 as start,
            sp.minutes as listened, p.track_id, p.track_name, p.artist_id, p.artist_name,
            coalesce(o.origin_group, 'unknown') as origin
        from marts.listening_sessions as s
        join intermediate.int_session_plays as sp using (session_number)
        join intermediate.int_plays as p on p.played_at = sp.ended_at
        left join intermediate.int_artist_origin as o on o.artist_id = p.artist_id
        where s.session_date > ?
        order by sp.ended_at
        """,
        [last_day - timedelta(days=SESSION_DAYS)],
    )
    tracks, position, sessions = [], {}, {}
    for r in rows:
        session = sessions.setdefault(
            r["session_number"],
            {
                "start": r["started_at_local"].strftime("%Y-%m-%dT%H:%M"),
                "minutes": _num(r["minutes"]),
                "plays": [],
            },
        )
        track = _track(r, tracks, position)
        session["plays"].append(f"{r['start']:.1f} {r['listened']:.1f} {track}")
    return {
        "first_day": _iso_day(rows[0]["session_date"]) if rows else None,
        "last_day": _iso_day(last_day),
        "tracks": tracks,
        "sessions": list(sessions.values()),
    }


def _streak(row: dict | None) -> dict | None:
    if row is None:
        return None
    return {
        "start": _iso_day(row["streak_start"]),
        "end": _iso_day(row["streak_end"]),
        "days": int(row["days"]),
        "plays": int(row["plays"]),
    }


def _charts(con) -> list[dict]:
    """The latest CHART_WEEKS weekly charts, newest first."""
    weeks = [
        r["week_start"]
        for r in _rows(
            con,
            f"""
            select distinct week_start from marts.chart_movement
            order by week_start desc limit {CHART_WEEKS}
            """,
        )
    ]
    if not weeks:
        return []
    entries = _rows(
        con,
        """
        select * from marts.chart_movement
        where week_start >= ?
        order by week_start, kind, rank
        """,
        [weeks[-1]],
    )
    charts = []
    for i, week in enumerate(weeks):
        chart = {
            "week": _iso_week(week),
            "week_start": _iso_day(week),
            "week_end": _iso_day(week + timedelta(days=6)),
            "newer_week": _iso_week(weeks[i - 1]) if i > 0 else None,
            "older_week": _iso_week(weeks[i + 1]) if i + 1 < len(weeks) else None,
        }
        for kind, key in KINDS.items():
            chart[key] = [
                {
                    **_item(e, kind),
                    "rank": int(e["rank"]),
                    "previous_rank": e["previous_rank"],
                    "movement": e["movement"],
                    "weeks_on_chart": int(e["weeks_on_chart"]),
                    "peak_rank": int(e["peak_rank"]),
                }
                for e in entries
                if e["week_start"] == week and e["kind"] == kind
            ]
        charts.append(chart)
    return charts


def _artist_page(con, stats: dict, months: list[date]) -> dict:
    artist_id = stats["artist_id"]
    monthly = {
        r["month_start"]: r
        for r in _rows(con, "select * from marts.artist_monthly where artist_id = ?", [artist_id])
    }
    first = stats["first_played_at"]
    first_month = min(m for m in monthly) if monthly else months[0]
    tops = {}
    for kind, id_col, name_col in (
        ("track", "track_id", "track_name"),
        ("album", "album_id", "album_name"),
    ):
        tops[f"top_{KINDS[kind]}"] = [
            {"id": r["id"], "name": r["name"], "plays": int(r["plays"])}
            for r in _rows(
                con,
                f"""
                select {id_col} as id, arg_max({name_col}, played_at) as name,
                    count(*) as plays, max(played_at) as last_played_at
                from intermediate.int_plays
                where artist_id = ?
                group by {id_col}
                order by plays desc, last_played_at desc, id
                limit {ARTIST_TOP}
                """,
                [artist_id],
            )
        ]
    return {
        "schema_version": SCHEMA_VERSION,
        "id": artist_id,
        "name": stats["artist_name"],
        "rank": int(stats["all_time_rank"]),
        "plays": int(stats["plays"]),
        "minutes": _num(stats["minutes"]),
        "tracks": int(stats["tracks"]),
        "albums": int(stats["albums"]),
        "days_played": int(stats["days_played"]),
        "first_played_at": _iso_utc(first),
        "last_played_at": _iso_utc(stats["last_played_at"]),
        "peak_week": {
            "week": _iso_week(stats["peak_week_start"]),
            "plays": int(stats["peak_week_plays"]),
        },
        "best_chart_rank": stats["best_chart_rank"],
        "weeks_on_chart": int(stats["weeks_on_chart"]),
        "monthly": [
            {
                "month": m.strftime("%Y-%m"),
                "plays": int(monthly[m]["plays"]) if m in monthly else 0,
            }
            for m in months
            if m >= first_month
        ],
        **tops,
    }


ORIGIN_GROUPS = ("local", "abroad", "unknown")


def _origins(con) -> dict[str, dict]:
    """Per period: plays and share of plays for local, abroad and unknown artists."""
    out: dict[str, dict] = {}
    for r in _rows(con, "select * from marts.origin_by_period"):
        out.setdefault(r["period"], {})[r["origin_group"]] = {
            "plays": int(r["plays"]),
            "share": _num(r["share"]),
        }
    return out


def _top_local(con, period: str) -> list[dict]:
    return [
        {
            "rank": int(r["rank"]),
            "id": r["artist_id"],
            "name": r["artist_name"],
            "plays": int(r["plays"]),
        }
        for r in _rows(
            con,
            "select * from marts.top_local_artists where period = ? order by rank",
            [period],
        )
    ]


def _ages(con) -> dict[str, dict]:
    """Per period: the age of the music played and the oldest track."""
    return {
        r["period"]: {
            "dated_plays": int(r["dated_plays"]),
            "median_age_years": _num(r["median_age_years"]),
            "mean_age_years": _num(r["mean_age_years"]),
            "new_music_share": _num(r["new_music_share"]),
            "reissue_share": _num(r["reissue_share"]),
            "oldest_track": {
                "id": r["oldest_track_id"],
                "name": r["oldest_track_name"],
                "artist_id": r["oldest_artist_id"],
                "artist": r["oldest_artist_name"],
                "release_year": int(r["oldest_release_year"]),
                "is_reissue": bool(r["oldest_is_reissue"]),
                "plays": int(r["oldest_plays"]),
            },
        }
        for r in _rows(con, "select * from marts.age_by_period")
    }


def _time_machine(con, year: int, ages: dict[str, dict]) -> dict | None:
    age = ages.get(str(year))
    if age is None:
        return None
    months = {
        r["month_start"].month: r
        for r in _rows(con, "select * from marts.age_monthly where year(month_start) = ?", [year])
    }
    return {
        **age,
        "decades": [
            {
                "decade": int(r["release_decade"]),
                "plays": int(r["plays"]),
                "share": _num(r["share"]),
            }
            for r in _rows(
                con,
                "select * from marts.decades_by_period where period = ? order by release_decade",
                [str(year)],
            )
        ],
        "monthly": [
            {
                "month": f"{year}-{m:02d}",
                "dated_plays": int(months[m]["dated_plays"]) if m in months else 0,
                "median_age_years": (
                    _num(months[m]["median_age_years"])
                    if m in months and months[m]["median_age_years"] is not None
                    else None
                ),
                "low_sample": bool(months[m]["low_sample"]) if m in months else True,
            }
            for m in range(1, 13)
        ],
    }


def _year_page(con, row: dict, origins: dict[str, dict], ages: dict[str, dict]) -> dict:
    year = int(row["year"])
    tops = _rows(
        con,
        f"""
        select * from marts.top_by_period
        where period = ? and rank <= {OVERVIEW_TOP}
        order by kind, rank
        """,
        [str(year)],
    )
    months = {
        r["month_start"].month: r
        for r in _rows(
            con,
            "select * from marts.discoveries_monthly where year(month_start) = ?",
            [year],
        )
    }
    no_plays = {"plays": 0, "new_artists": 0}
    origin_months = {
        r["month_start"].month: r
        for r in _rows(
            con, "select * from marts.origin_monthly where year(month_start) = ?", [year]
        )
    }
    origin = {
        "groups": origins.get(str(year), {}),
        "monthly": [
            {
                "month": f"{year}-{m:02d}",
                **{
                    g: int(origin_months[m][f"{g}_plays"]) if m in origin_months else 0
                    for g in ORIGIN_GROUPS
                },
            }
            for m in range(1, 13)
        ],
        "top_local_artists": _top_local(con, str(year)),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "year": year,
        "plays": int(row["plays"]),
        "minutes": _num(row["minutes"]),
        "artists": int(row["artists"]),
        "albums": int(row["albums"]),
        "tracks": int(row["tracks"]),
        "days_played": int(row["days_played"]),
        "first_played_at": _iso_utc(row["first_played_at"]),
        "last_played_at": _iso_utc(row["last_played_at"]),
        "busiest_day": {
            "date": _iso_day(row["busiest_day"]),
            "plays": int(row["busiest_day_plays"]),
        },
        "hourly_plays": [int(n) for n in row["hourly_plays"]],
        "origin": origin,
        "time_machine": _time_machine(con, year, ages),
        "monthly": [
            {
                "month": f"{year}-{m:02d}",
                "plays": int(months.get(m, no_plays)["plays"]),
                "new_artists": int(months.get(m, no_plays)["new_artists"]),
            }
            for m in range(1, 13)
        ],
        **{
            f"top_{key}": [
                {**_item(t, kind), "rank": int(t["rank"])} for t in tops if t["kind"] == kind
            ]
            for kind, key in KINDS.items()
        },
    }


def empty() -> dict[str, dict]:
    return {
        "overview.json": {
            "schema_version": SCHEMA_VERSION,
            "timezone": TIMEZONE,
            "as_of": None,
            "totals": {
                "plays": 0,
                "minutes": 0.0,
                "artists": 0,
                "albums": 0,
                "tracks": 0,
                "days_played": 0,
                "first_day": None,
                "last_day": None,
            },
            "hourly_plays": [],
            "streaks": {"current": None, "longest": None},
            "sparkline_weeks": [],
            "periods": {p: {key: [] for key in KINDS.values()} for p in PERIODS},
            "origin": {},
            "age": {},
            "chart": None,
            "recent": [],
        },
        "recent.json": {"schema_version": SCHEMA_VERSION, "plays": []},
        "record.json": {
            "schema_version": SCHEMA_VERSION,
            "timezone": TIMEZONE,
            "first_day": None,
            "last_day": None,
            "tracks": [],
            "plays": [],
        },
        "sessions.json": {
            "schema_version": SCHEMA_VERSION,
            "timezone": TIMEZONE,
            "first_day": None,
            "last_day": None,
            "tracks": [],
            "sessions": [],
        },
        "index.json": {
            "schema_version": SCHEMA_VERSION,
            "periods": PERIODS,
            "weeks": [],
            "artists": [],
            "years": [],
        },
    }


def build(con: duckdb.DuckDBPyConnection) -> dict[str, dict]:
    """Return every page file as {relative path: payload}."""
    con.execute("set TimeZone = 'UTC'")
    files = empty()
    totals = _rows(
        con,
        """
        select count(*) as plays, sum(minutes) as minutes,
            count(distinct artist_id) as artists, count(distinct album_id) as albums,
            count(distinct track_id) as tracks, count(distinct played_date) as days_played,
            min(played_date) as first_day, max(played_date) as last_day,
            max(played_at) as as_of, max(week_start) as last_week
        from intermediate.int_plays
        """,
    )[0]
    if not totals["plays"]:
        return files

    overview = files["overview.json"]
    overview["as_of"] = _iso_utc(totals["as_of"])
    by_hour = {
        int(r["played_hour"]): int(r["plays"])
        for r in _rows(
            con,
            "select played_hour, count(*) as plays from intermediate.int_plays group by 1",
        )
    }
    overview["hourly_plays"] = [by_hour.get(h, 0) for h in range(24)]
    overview["totals"] = {
        "plays": int(totals["plays"]),
        "minutes": _num(totals["minutes"]),
        "artists": int(totals["artists"]),
        "albums": int(totals["albums"]),
        "tracks": int(totals["tracks"]),
        "days_played": int(totals["days_played"]),
        "first_day": _iso_day(totals["first_day"]),
        "last_day": _iso_day(totals["last_day"]),
    }

    streaks = _rows(con, "select * from marts.listening_streaks order by length_rank")
    overview["streaks"] = {
        "current": _streak(next((s for s in streaks if s["is_current"]), None)),
        "longest": _streak(streaks[0] if streaks else None),
    }

    weeks = [totals["last_week"] - timedelta(weeks=n) for n in range(SPARK_WEEKS - 1, -1, -1)]
    sparks = _sparklines(con, weeks)
    overview["sparkline_weeks"] = [_iso_week(w) for w in weeks]
    tops = _rows(
        con,
        f"""
        select * from marts.top_by_period
        where period_type = 'rolling' and rank <= {OVERVIEW_TOP}
        order by period, kind, rank
        """,
    )
    for row in tops:
        kind = row["kind"]
        overview["periods"][row["period"]][KINDS[kind]].append(
            {
                **_item(row, kind),
                "rank": int(row["rank"]),
                "minutes": _num(row["minutes"]),
                "spark": sparks.get((kind, row["item_id"]), [0] * SPARK_WEEKS),
            }
        )

    origins = _origins(con)
    overview["origin"] = {p: origins[p] for p in PERIODS if p in origins}
    ages = _ages(con)
    overview["age"] = {
        p: {k: ages[p][k] for k in ("dated_plays", "median_age_years", "new_music_share")}
        for p in PERIODS
        if p in ages
    }

    plays = [
        _play(r)
        for r in _rows(
            con, f"select * from intermediate.int_plays order by played_at desc limit {RECENT}"
        )
    ]
    files["recent.json"]["plays"] = plays
    overview["recent"] = plays[:OVERVIEW_RECENT]
    files["record.json"].update(_record(con, totals["last_day"]))
    files["sessions.json"].update(_sessions(con, totals["last_day"]))

    charts = _charts(con)
    if charts:
        latest = charts[0]
        overview["chart"] = {
            **{k: latest[k] for k in ("week", "week_start", "week_end")},
            **{key: latest[key][:OVERVIEW_TOP] for key in KINDS.values()},
        }
    for chart in charts:
        files[f"charts/{chart['week']}.json"] = {"schema_version": SCHEMA_VERSION, **chart}

    months = _months(totals["first_day"], totals["last_day"])
    artists = _rows(
        con,
        "select * from marts.artist_stats where plays >= ? order by all_time_rank",
        [ARTIST_MIN_PLAYS],
    )
    artist_index = []
    for stats in artists:
        if not SAFE_ID.match(stats["artist_id"] or ""):
            continue
        files[f"artists/{stats['artist_id']}.json"] = _artist_page(con, stats, months)
        artist_index.append(
            {"id": stats["artist_id"], "name": stats["artist_name"], "plays": int(stats["plays"])}
        )

    years = _rows(con, "select * from marts.year_summary order by year desc")
    for row in years:
        files[f"years/{int(row['year'])}.json"] = _year_page(con, row, origins, ages)

    files["index.json"].update(
        {
            "weeks": [c["week"] for c in charts],
            "artists": artist_index,
            "years": [int(r["year"]) for r in years],
        }
    )
    return files


def _text(payload: dict) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_all(files: dict[str, dict], out_dir: Path) -> tuple[list[str], list[str]]:
    """Write changed files and delete stale page files; return (written, removed)."""
    written, removed = [], []
    for rel, payload in sorted(files.items()):
        path = out_dir / rel
        text = _text(payload)
        if path.exists() and path.read_text(encoding="utf-8") == text:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(rel)
    for folder in PAGE_DIRS:
        for path in sorted((out_dir / folder).glob("*.json")):
            rel = f"{folder}/{path.name}"
            if rel not in files:
                path.unlink()
                removed.append(rel)
    return written, removed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=os.environ.get("DUCKDB_PATH", "spotify.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--dbt-target", type=Path, default=pipeline_facts.DEFAULT_TARGET)
    args = parser.parse_args()

    if not Path(args.db).exists():
        # Without the marts there is nothing to compare against: leave files alone.
        raise SystemExit(f"{args.db} not found; run dbt build first")

    with duckdb.connect(args.db, read_only=True) as con:
        files = build(con)
    # Without dbt's target/ (a fresh checkout), pipeline.json is left as it is.
    facts = pipeline_facts.load(args.dbt_target)
    if facts is not None:
        files["pipeline.json"] = facts
    written, removed = write_all(files, args.out_dir)
    print(
        f"{args.out_dir}: {len(files)} files, {len(written)} written, {len(removed)} removed "
        f"({files['overview.json']['totals']['plays']} plays)"
    )


if __name__ == "__main__":
    main()
