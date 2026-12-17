import json

from pipeline import import_legacy

FEB_ROW = {
    "played_at": "2026-02-10T08:00:00.000Z",
    "track_id": "trk1",
    "track_name": "Song",
    "artist_id": "art1",
    "artist_name": "Artist",
    "all_artists": [{"id": "art1", "name": "Artist", "uri": "spotify:artist:art1"}],
    "album_id": "alb1",
    "album_name": "Album",
    "album_images": [{"url": "x"}],
    "duration_ms": 1000,
    "popularity": 10,
    "explicit": False,
    "ingestion_timestamp": "2026-02-10T09:00:00.123456",
}
OCT_ROW = {
    **FEB_ROW,
    "played_at": "2026-10-24T08:00:00.000Z",
    "_loaded_at": "2026-10-24T09:00:00+00:00",
    "_batch_id": "abc",
}


def test_maps_feb_row_and_treats_naive_timestamp_as_utc():
    row = import_legacy.legacy_to_row(FEB_ROW)
    assert row["artists"] == [{"id": "art1", "name": "Artist"}]
    assert row["ingested_at"] == "2026-02-10T09:00:00.123456+00:00"
    assert row["context_type"] is None
    assert "album_images" not in row


def test_prefers_loaded_at_for_oct_rows():
    assert import_legacy.legacy_to_row(OCT_ROW)["ingested_at"] == "2026-10-24T09:00:00+00:00"


def test_falls_back_to_primary_artist():
    old = {k: v for k, v in FEB_ROW.items() if k != "all_artists"}
    assert import_legacy.legacy_to_row(old)["artists"] == [{"id": "art1", "name": "Artist"}]


def test_skips_rows_without_track_id():
    assert import_legacy.legacy_to_row({**FEB_ROW, "track_id": None}) is None


def test_import_folder_reads_nested_files_and_is_idempotent(tmp_path):
    src = tmp_path / "legacy"
    (src / "2026" / "02" / "10").mkdir(parents=True)
    (src / "recently_played" / "dt=2026-10-24").mkdir(parents=True)
    (src / "2026" / "02" / "10" / "a.jsonl").write_text(
        json.dumps(FEB_ROW) + "\n" + json.dumps(FEB_ROW) + "\n", encoding="utf-8"
    )
    (src / "recently_played" / "dt=2026-10-24" / "b.jsonl").write_text(
        json.dumps(OCT_ROW) + "\n", encoding="utf-8"
    )
    out = tmp_path / "raw"

    assert import_legacy.import_folder(src, out) == (3, 2)
    assert sorted(p.name for p in out.iterdir()) == ["2026-02.jsonl", "2026-10.jsonl"]
    assert import_legacy.import_folder(src, out) == (3, 0)
