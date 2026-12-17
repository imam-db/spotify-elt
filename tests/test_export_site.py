import json
from datetime import date, timedelta

import duckdb
import pytest

from pipeline import export_site


@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("create schema marts")
    con.execute(
        """
        create table marts.daily_listening (
            date_day date, play_count bigint, total_minutes double,
            unique_tracks bigint, unique_artists bigint)
        """
    )
    con.execute(
        """
        create table marts.listening_patterns (
            day_of_week bigint, day_name varchar, played_hour bigint, play_count bigint)
        """
    )
    con.execute(
        """
        create table marts.artist_totals (
            artist_id varchar, artist_name varchar, play_count bigint, total_minutes double,
            unique_tracks bigint, days_played bigint,
            first_played_at timestamptz, last_played_at timestamptz)
        """
    )
    con.execute(
        """
        create table marts.track_popularity (
            track_id varchar, track_name varchar, artist_id varchar, artist_name varchar,
            total_plays bigint, days_in_rotation bigint, last_played_at timestamptz)
        """
    )
    yield con
    con.close()


def seed(con):
    start = date(2026, 9, 1)
    for i in range(100):  # 100 days, plays only on even days
        con.execute(
            "insert into marts.daily_listening values (?, ?, ?, 1, 1)",
            [start + timedelta(days=i), 2 if i % 2 == 0 else 0, 7.5 if i % 2 == 0 else 0.0],
        )
    con.execute(
        "insert into marts.listening_patterns values (1, 'Monday', 8, 3), (7, 'Sunday', 23, 5)"
    )
    con.execute(
        """
        insert into marts.artist_totals values
          ('a1', 'Bravo', 40, 120.0, 5, 20, '2026-09-01 01:00+00', '2026-12-09 13:00+00'),
          ('a2', 'Alpha', 40, 120.0, 3, 10, '2026-09-02 01:00+00', '2026-12-01 01:00+00'),
          ('a3', 'Ceria', 20, 200.0, 2, 5, '2026-09-03 01:00+00', '2026-11-01 01:00+00')
        """
    )
    con.execute(
        """
        insert into marts.track_popularity values
          ('t1', 'Lagu', 'a1', 'Bravo', 12, 30, '2026-12-09 13:00+00'),
          ('t2', 'Song', 'a2', 'Alpha', 12, 10, '2026-12-01 01:00+00'),
          ('t3', 'Tune', 'a3', 'Ceria', 3, 2, '2026-11-01 01:00+00')
        """
    )


def test_empty_marts_give_the_empty_shape(con):
    data = export_site.build(con)
    assert data == export_site.empty()
    assert data["as_of"] is None
    assert len(data["hourly"]["plays"]) == 7
    assert all(len(row) == 24 for row in data["hourly"]["plays"])


def test_totals_and_as_of(con):
    seed(con)
    data = export_site.build(con)
    assert data["as_of"] == "2026-12-09T13:00:00Z"
    assert data["totals"] == {
        "plays": 100,
        "minutes": 375.0,
        "artists": 3,
        "tracks": 3,
        "first_day": "2026-09-01",
        "last_day": "2026-12-08",
    }


def test_daily_keeps_the_last_90_days_including_zero_days(con):
    seed(con)
    daily = export_site.build(con)["daily"]
    assert len(daily) == 90
    assert daily[0]["date"] == "2026-09-11"
    assert daily[-1]["date"] == "2026-12-09"
    assert {d["plays"] for d in daily} == {0, 2}


def test_hourly_grid_is_zero_filled_monday_first(con):
    seed(con)
    grid = export_site.build(con)["hourly"]
    assert grid["days"][0] == "Monday"
    assert grid["plays"][0][8] == 3
    assert grid["plays"][6][23] == 5
    assert sum(map(sum, grid["plays"])) == 8


def test_top_lists_are_ordered_with_ties_broken(con):
    seed(con)
    data = export_site.build(con)
    # Same plays and minutes: name breaks the tie.
    assert [a["name"] for a in data["top_artists"]] == ["Alpha", "Bravo", "Ceria"]
    # Same plays: most recently played first.
    assert [t["name"] for t in data["top_tracks"]] == ["Lagu", "Song", "Tune"]
    assert data["top_tracks"][0]["last_played_at"] == "2026-12-09T13:00:00Z"
    # Spotify IDs travel with the names, so the page can link back to Spotify.
    assert data["top_artists"][0]["id"] == "a2"
    assert (data["top_tracks"][0]["id"], data["top_tracks"][0]["artist_id"]) == ("t1", "a1")


def test_write_is_deterministic(con, tmp_path):
    seed(con)
    out = tmp_path / "dashboard.json"
    assert export_site.write(export_site.build(con), out) is True
    first = out.read_bytes()
    assert export_site.write(export_site.build(con), out) is False
    assert out.read_bytes() == first
    assert json.loads(first)["schema_version"] == 1
    assert b"\r\n" not in first
