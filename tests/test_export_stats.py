"""Stats export, checked end to end: dbt builds the real models on synthetic plays."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pytest

from pipeline import export_stats

DBT_DIR = Path(__file__).resolve().parent.parent / "dbt_spotify"

# (ISO-week Monday, artist id, track id, plays). Times are 05:00 UTC, midday in
# Jakarta, so each play stays on the same local day.
PLAN = [
    ("2026-11-02", "artA", "tA1", 2),  # W45: artA 3, artB 1
    ("2026-11-02", "artA", "tA2", 1),
    ("2026-11-03", "artB", "tB1", 1),
    ("2026-11-09", "artB", "tB1", 3),  # W46: artB up to 1, artA down to 2
    ("2026-11-10", "artA", "tA1", 1),
    ("2026-11-23", "artA", "tA1", 2),  # W48 after an empty week: artA re-enters
    ("2026-11-24", "bad-id!", "tX1", 5),  # 5 plays but an unsafe id: no page
]


# Album release dates: an old remaster, a recent album, one with a day, one unknown.
RELEASES = {"tA1": "2020-05-01", "tA2": "2026-10-15", "tB1": "1991", "tX1": "0000"}


def _raw_rows():
    rows, seen = [], {}
    for day, artist, track, n in PLAN:
        start = datetime.fromisoformat(f"{day}T05:00:00+00:00")
        for _ in range(n):
            seen[day] = seen.get(day, 0) + 1
            played = start + timedelta(minutes=5 * seen[day])
            rows.append(
                {
                    "played_at": played.isoformat().replace("+00:00", "Z"),
                    "track_id": track,
                    "track_name": f"Song {track}",
                    "duration_ms": 180000,
                    "popularity": 10,
                    "explicit": False,
                    "isrc": "IDA012600001" if artist == "artA" else None,
                    "artist_id": artist,
                    "artist_name": f"Artist {artist}",
                    "artists": [{"id": artist, "name": f"Artist {artist}"}],
                    "album_id": f"al{track}",
                    "album_name": f"Album {track}"
                    + (" (Remastered 2021)" if track == "tB1" else ""),
                    "album_type": "album",
                    "album_release_date": RELEASES[track],
                    "context_type": None,
                    "context_uri": None,
                    "ingested_at": (played + timedelta(hours=1)).isoformat(),
                }
            )
    return rows


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    dbt = pytest.importorskip("dbt.cli.main")
    if not (DBT_DIR / "dbt_packages").exists():
        pytest.skip("run `dbt deps` in dbt_spotify first")
    tmp = tmp_path_factory.mktemp("stats")
    raw = tmp / "2026-11.jsonl"
    raw.write_text("".join(json.dumps(r) + "\n" for r in _raw_rows()), encoding="utf-8")
    path = tmp / "stats.duckdb"
    mp = pytest.MonkeyPatch()
    mp.setenv("SPOTIFY_RAW_GLOB", raw.as_posix())
    mp.setenv("DUCKDB_PATH", path.as_posix())
    try:
        seeded = dbt.dbtRunner().invoke(
            [
                "seed",
                "--project-dir", str(DBT_DIR),
                "--profiles-dir", str(DBT_DIR),
                "--target-path", str(tmp / "target"),
                "--no-partial-parse",
                "--quiet",
            ]
        )  # fmt: skip
        assert seeded.success, seeded.exception
        result = dbt.dbtRunner().invoke(
            [
                "run",
                "--project-dir", str(DBT_DIR),
                "--profiles-dir", str(DBT_DIR),
                "--target-path", str(tmp / "target"),
                "--no-partial-parse",
                "--quiet",
            ]
        )  # fmt: skip
    finally:
        mp.undo()
    assert result.success, result.exception
    return path


@pytest.fixture(scope="module")
def files(db):
    # dbt keeps its own connection open in this process, so match its config.
    with duckdb.connect(str(db)) as con:
        return export_stats.build(con)


def test_one_file_per_page(files):
    assert sorted(files) == [
        "artists/artA.json",
        "charts/2026-W45.json",
        "charts/2026-W46.json",
        "charts/2026-W48.json",
        "index.json",
        "overview.json",
        "recent.json",
        "record.json",
        "sessions.json",
        "years/2026.json",
    ]
    index = files["index.json"]
    assert index["weeks"] == ["2026-W48", "2026-W46", "2026-W45"]
    assert index["artists"] == [{"id": "artA", "name": "Artist artA", "plays": 6}]
    assert index["years"] == [2026]


def test_chart_movement(files):
    def artists(week):
        return {a["id"]: a for a in files[f"charts/{week}.json"]["artists"]}

    w45, w46, w48 = artists("2026-W45"), artists("2026-W46"), artists("2026-W48")
    assert (w45["artA"]["rank"], w45["artA"]["movement"]) == (1, "new")
    assert (w46["artB"]["rank"], w46["artB"]["previous_rank"], w46["artB"]["movement"]) == (
        1,
        2,
        "up",
    )
    assert (w46["artA"]["movement"], w46["artA"]["peak_rank"]) == ("down", 1)
    # Off the chart in W47, back in W48.
    assert w48["artA"]["movement"] == "re-entry"
    assert w48["artA"]["previous_rank"] is None
    assert w48["artA"]["weeks_on_chart"] == 3
    chart = files["charts/2026-W46.json"]
    assert (chart["newer_week"], chart["older_week"]) == ("2026-W48", "2026-W45")


def test_overview_periods_end_at_the_latest_play(files):
    overview = files["overview.json"]
    assert overview["totals"]["plays"] == 15
    assert overview["hourly_plays"] == [15 if h == 12 else 0 for h in range(24)]
    seven = overview["periods"]["7d"]["artists"]
    assert [(a["id"], a["plays"]) for a in seven] == [("bad-id!", 5), ("artA", 2)]
    everything = overview["periods"]["all"]["artists"]
    assert [a["id"] for a in everything] == ["artA", "bad-id!", "artB"]
    spark = everything[0]["spark"]
    assert len(spark) == 12 and spark[-4:] == [3, 1, 0, 2]
    assert overview["sparkline_weeks"][-1] == "2026-W48"
    assert overview["chart"]["week"] == "2026-W48"
    assert overview["streaks"]["longest"]["days"] == 2
    assert overview["streaks"]["current"]["end"] == "2026-11-24"
    assert len(overview["recent"]) == 10
    assert files["recent.json"]["plays"][0]["artist_id"] == "bad-id!"


def test_record_has_every_play_by_day_and_minute(files):
    record = files["record.json"]
    assert (record["first_day"], record["last_day"]) == ("2026-11-02", "2026-11-24")
    assert len(record["plays"]) == 15
    # Midday in Jakarta plus five minutes per play; the third play is another track.
    assert record["plays"][:3] == ["0 725 0", "0 730 0", "0 735 1"]
    assert record["plays"][-1].startswith("22 ")
    assert [t["id"] for t in record["tracks"]] == ["tA1", "tA2", "tB1", "tX1"]
    origin = {t["id"]: t["origin"] for t in record["tracks"]}
    assert (origin["tA1"], origin["tB1"]) == ("local", "unknown")  # artA has an Indonesian ISRC


def test_record_keeps_only_the_last_days(db, monkeypatch):
    monkeypatch.setattr(export_stats, "RECORD_DAYS", 2)
    with duckdb.connect(str(db)) as con:
        record = export_stats.build(con)["record.json"]
    assert (record["first_day"], len(record["plays"])) == ("2026-11-23", 7)
    assert record["plays"][0] == "0 725 0"


def test_sessions_hold_their_plays_by_start_and_length(files):
    sessions = files["sessions.json"]
    assert (sessions["first_day"], sessions["last_day"]) == ("2026-11-02", "2026-11-24")
    assert [len(s["plays"]) for s in sessions["sessions"]] == [3, 1, 3, 1, 2, 5]
    # A play is stamped when it ends: the first ended at 12:05 and lasted three minutes.
    first = sessions["sessions"][0]
    assert (first["start"], first["minutes"]) == ("2026-11-02T12:02", 13.0)
    assert first["plays"] == ["0.0 3.0 0", "5.0 3.0 0", "10.0 3.0 1"]
    assert sessions["tracks"][0] == {
        "id": "tA1",
        "name": "Song tA1",
        "artist_id": "artA",
        "artist": "Artist artA",
        "origin": "local",
    }


def test_sessions_keep_only_the_last_days(db, monkeypatch):
    monkeypatch.setattr(export_stats, "SESSION_DAYS", 2)
    with duckdb.connect(str(db)) as con:
        sessions = export_stats.build(con)["sessions.json"]
    assert (sessions["first_day"], len(sessions["sessions"])) == ("2026-11-23", 2)


def test_artist_and_year_pages(files):
    artist = files["artists/artA.json"]
    assert (artist["plays"], artist["tracks"], artist["best_chart_rank"]) == (6, 2, 1)
    assert artist["peak_week"] == {"week": "2026-W45", "plays": 3}
    assert artist["monthly"] == [{"month": "2026-11", "plays": 6}]
    assert artist["albums"] == 2
    assert [(t["id"], t["plays"]) for t in artist["top_tracks"]] == [("tA1", 5), ("tA2", 1)]
    assert [a["id"] for a in artist["top_albums"]] == ["altA1", "altA2"]

    year = files["years/2026.json"]
    assert year["plays"] == 15
    assert year["busiest_day"] == {"date": "2026-11-24", "plays": 5}
    assert len(year["hourly_plays"]) == 24 and year["hourly_plays"][12] == 15
    assert year["monthly"][10] == {"month": "2026-11", "plays": 15, "new_artists": 3}
    # Counts and top lists sit under different keys.
    assert (year["artists"], year["tracks"]) == (3, 4)
    assert [a["id"] for a in year["top_artists"]] == ["artA", "bad-id!", "artB"]


def test_origin_shares(files):
    # artA has an ID ISRC (6 plays); artB and bad-id! have none (9 plays).
    origin = files["overview.json"]["origin"]["all"]
    assert origin == {
        "local": {"plays": 6, "share": 0.4},
        "abroad": {"plays": 0, "share": 0.0},
        "unknown": {"plays": 9, "share": 0.6},
    }
    assert set(files["overview.json"]["origin"]) == {"7d", "30d", "90d", "365d", "all"}

    year = files["years/2026.json"]["origin"]
    assert year["groups"] == origin
    assert year["monthly"][10] == {"month": "2026-11", "local": 6, "abroad": 0, "unknown": 9}
    assert year["monthly"][0] == {"month": "2026-01", "local": 0, "abroad": 0, "unknown": 0}
    assert year["top_local_artists"] == [
        {"rank": 1, "id": "artA", "name": "Artist artA", "plays": 6}
    ]


def test_time_machine(files):
    # Dated plays: tA1 (2020) x5, tA2 (2026) x1, tB1 (1991, remastered) x4; tX1 has
    # the placeholder 0000, so its 5 plays have no age.
    age = files["overview.json"]["age"]["all"]
    assert age == {"dated_plays": 10, "median_age_years": 6.0, "new_music_share": 0.1}

    tm = files["years/2026.json"]["time_machine"]
    assert (tm["median_age_years"], tm["mean_age_years"]) == (6.0, 17.0)
    assert tm["reissue_share"] == 0.4
    assert tm["oldest_track"] == {
        "id": "tB1",
        "name": "Song tB1",
        "artist_id": "artB",
        "artist": "Artist artB",
        "release_year": 1991,
        "is_reissue": True,
        "plays": 4,
    }
    assert tm["decades"] == [
        {"decade": 1990, "plays": 4, "share": 0.4},
        {"decade": 2020, "plays": 6, "share": 0.6},
    ]
    assert tm["monthly"][10] == {
        "month": "2026-11",
        "dated_plays": 10,
        "median_age_years": 6.0,
        "low_sample": False,
    }
    assert tm["monthly"][0] == {
        "month": "2026-01",
        "dated_plays": 0,
        "median_age_years": None,
        "low_sample": True,
    }


def test_write_is_deterministic_and_removes_stale_pages(files, tmp_path):
    stale = tmp_path / "charts" / "2020-W01.json"
    stale.parent.mkdir(parents=True)
    stale.write_text("{}", encoding="utf-8")
    other = tmp_path / "notes.json"
    other.write_text("{}", encoding="utf-8")

    written, removed = export_stats.write_all(files, tmp_path)
    assert len(written) == len(files)
    assert removed == ["charts/2020-W01.json"]
    assert other.exists()  # only page folders are cleaned

    before = {p: p.read_bytes() for p in tmp_path.rglob("*.json")}
    assert export_stats.write_all(files, tmp_path) == ([], [])
    assert {p: p.read_bytes() for p in tmp_path.rglob("*.json")} == before
    assert all(b"\r\n" not in b for b in before.values())


def test_no_plays_gives_the_empty_shape():
    con = duckdb.connect()
    con.execute("create schema intermediate")
    con.execute(
        """
        create table intermediate.int_plays (
            played_at timestamptz, played_date date, week_start date, minutes double,
            artist_id varchar, album_id varchar, track_id varchar)
        """
    )
    assert export_stats.build(con) == export_stats.empty()
