import json

import pytest

from pipeline import import_history

PRIVATE = {
    "ip_addr": "203.0.113.7",
    "conn_country": "ID",
    "platform": "android",
    "offline": False,
    "offline_timestamp": 0,
    "username": "someone",
}


def stream(ts, track="trk1", ms=200_000, **extra):
    return {
        "ts": ts,
        "ms_played": ms,
        "master_metadata_track_name": "Song",
        "master_metadata_album_artist_name": "Artist",
        "master_metadata_album_album_name": "Album",
        "spotify_track_uri": f"spotify:track:{track}" if track else None,
        "episode_name": None,
        "reason_start": "trackdone",
        "reason_end": "trackdone",
        "shuffle": False,
        "skipped": False,
        "incognito_mode": False,
        **PRIVATE,
        **extra,
    }


EXPORT = [
    stream("2019-03-04T12:34:56Z"),
    stream("2019-03-04T12:34:56Z"),  # duplicate
    stream("2019-03-05T01:00:00Z", track="trk2", ms=4_000, skipped=True),  # short stream
    stream("2019-04-01T00:00:00Z", incognito_mode=True),
    stream("2019-04-02T00:00:00Z", track=None, spotify_episode_uri="spotify:episode:e1"),
    stream("2020-01-01T00:00:00+00:00", track="trk3"),
]


@pytest.fixture
def export_dir(tmp_path):
    folder = tmp_path / "export"
    folder.mkdir()
    (folder / "Streaming_History_Audio_2019-2020_0.json").write_text(
        json.dumps(EXPORT), encoding="utf-8"
    )
    (folder / "Streaming_History_Video_2020.json").write_text("[]", encoding="utf-8")
    return folder


def read_all(out):
    return [json.loads(line) for p in sorted(out.glob("*.jsonl")) for line in p.open()]


def test_keeps_only_allowlisted_fields(export_dir, tmp_path):
    out = tmp_path / "out"
    import_history.import_folder(export_dir, out)
    rows = read_all(out)
    assert rows
    for row in rows:
        assert set(row) == set(import_history.KEPT_KEYS)
    text = "".join(p.read_text(encoding="utf-8") for p in out.glob("*.jsonl"))
    for value in ("203.0.113.7", "android", "someone"):
        assert value not in text


def test_drops_incognito_and_non_tracks_and_dedupes(export_dir, tmp_path):
    out = tmp_path / "out"
    counts = import_history.import_folder(export_dir, out)
    assert counts["read"] == 6
    assert counts["kept"] == 4
    assert counts["added"] == 3  # the duplicate is not added twice
    assert counts["dropped"] == {
        "incognito": 1,
        "not a track (episode, audiobook or local file)": 1,
    }
    assert sorted(p.name for p in out.glob("*.jsonl")) == ["2019-03.jsonl", "2020-01.jsonl"]


def test_short_streams_are_kept_for_skip_stats(export_dir, tmp_path):
    out = tmp_path / "out"
    import_history.import_folder(export_dir, out)
    short = [r for r in read_all(out) if r["track_id"] == "trk2"]
    assert short == [
        {
            "played_at": "2019-03-05T01:00:00Z",
            "track_id": "trk2",
            "ms_played": 4000,
            "track_name": "Song",
            "artist_name": "Artist",
            "album_name": "Album",
            "reason_start": "trackdone",
            "reason_end": "trackdone",
            "shuffle": False,
            "skipped": True,
        }
    ]


def test_timestamps_normalised_to_utc_z(export_dir, tmp_path):
    out = tmp_path / "out"
    import_history.import_folder(export_dir, out)
    assert {r["played_at"] for r in read_all(out)} >= {"2020-01-01T00:00:00Z"}


def test_second_run_adds_nothing_and_is_byte_identical(export_dir, tmp_path):
    out = tmp_path / "out"
    import_history.import_folder(export_dir, out)
    before = {p.name: p.read_bytes() for p in out.glob("*.jsonl")}
    counts = import_history.import_folder(export_dir, out)
    assert counts["added"] == 0
    assert {p.name: p.read_bytes() for p in out.glob("*.jsonl")} == before


def test_missing_export_files_is_an_error(tmp_path):
    with pytest.raises(SystemExit):
        import_history.import_folder(tmp_path, tmp_path / "out")
