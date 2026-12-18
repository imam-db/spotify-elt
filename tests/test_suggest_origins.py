"""suggest_origins: which artists still need an origin, and appending them to the seed."""

import csv
import json

from pipeline import suggest_origins as so


def _write_plays(raw_dir, plays):
    raw_dir.mkdir()
    (raw_dir / "2026-12.jsonl").write_text(
        "".join(json.dumps(p) + "\n" for p in plays), encoding="utf-8"
    )


def _play(artist_id, name, when, isrc):
    return {"artist_id": artist_id, "artist_name": name, "played_at": when, "isrc": isrc}


PLAYS = [
    _play("a1", "Old Name", "2026-12-01T01:00:00Z", "FRX012300001"),
    _play("a1", "Anggun", "2026-12-02T01:00:00Z", "FRX012300002"),
    _play("a1", "Anggun", "2026-12-03T01:00:00Z", "IDA012300003"),
    _play("a2", "Padi", "2026-12-01T02:00:00Z", "ida012300004"),
    _play("a3", "Metallica", "2026-12-01T03:00:00Z", None),
    _play("a3", "Metallica", "2026-12-01T04:00:00Z", "QMX012300005"),
    _play("a4", "Done", "2026-12-01T05:00:00Z", "GBX012300006"),
]


def test_suggestions_skip_decided_and_order_by_plays(tmp_path):
    _write_plays(tmp_path / "raw", PLAYS)
    artists = so.read_plays(tmp_path / "raw")
    seed = [
        {"artist_id": "a4", "artist_name": "Done", "origin": "GB", "note": ""},
        {"artist_id": "a2", "artist_name": "Padi", "origin": " ", "note": ""},
    ]
    todo = so.suggestions(artists, seed)
    assert [a.artist_id for a in todo] == ["a1", "a3", "a2"]
    assert todo[0].artist_name == "Anggun"  # the latest name wins
    assert todo[0].guess == "ID"
    assert todo[1].guess == "unknown"
    assert todo[1].prefixes == {"-": 1, "QM": 1}
    assert todo[2].guess == "ID"  # lower-case prefix


def test_append_keeps_rows_and_adds_empty_origins(tmp_path):
    _write_plays(tmp_path / "raw", PLAYS)
    seed_path = tmp_path / "artist_origin.csv"
    seed_path.write_text(
        "artist_id,artist_name,origin,note\na4,Done,GB,kept\na2,Padi,,\n", encoding="utf-8"
    )
    seed = so.read_seed(seed_path)
    todo = so.suggestions(so.read_plays(tmp_path / "raw"), seed)

    assert so.append(seed_path, todo, seed) == 2  # a2 is already there
    with seed_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [r["artist_id"] for r in rows] == ["a4", "a2", "a1", "a3"]
    assert rows[0] == {"artist_id": "a4", "artist_name": "Done", "origin": "GB", "note": "kept"}
    assert all(r["origin"] == "" for r in rows[2:])

    assert (
        so.append(
            seed_path,
            so.suggestions(so.read_plays(tmp_path / "raw"), so.read_seed(seed_path)),
            so.read_seed(seed_path),
        )
        == 0
    )


def test_missing_seed_file(tmp_path):
    assert so.read_seed(tmp_path / "none.csv") == []
