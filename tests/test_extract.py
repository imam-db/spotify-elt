import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from pipeline import extract


class FakeResponse:
    def __init__(self, body: dict, status: int = 200):
        self._body = body
        self.status_code = status

    def json(self) -> dict:
        return self._body

    @property
    def text(self) -> str:
        return json.dumps(self._body)

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def item(played_at: str, track_id: str | None = "trk1", context: dict | None = None) -> dict:
    return {
        "played_at": played_at,
        "context": context,
        "track": {
            "id": track_id,
            "name": f"Song {track_id}",
            "duration_ms": 200000,
            "popularity": 50,
            "explicit": False,
            "external_ids": {"isrc": "ID1"},
            "artists": [{"id": "art1", "name": "One"}, {"id": "art2", "name": "Two"}],
            "album": {"id": "alb1", "name": "Album", "album_type": "album", "release_date": "2020"},
        },
    }


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# --- to_row ---------------------------------------------------------------


def test_to_row_flattens_item():
    row = extract.to_row(
        item("2026-12-01T10:00:00.000Z", context={"type": "playlist", "uri": "u"}), "now"
    )
    assert row["track_id"] == "trk1"
    assert row["artist_id"] == "art1"
    assert row["artists"] == [{"id": "art1", "name": "One"}, {"id": "art2", "name": "Two"}]
    assert row["album_release_date"] == "2020"
    assert row["context_type"] == "playlist"
    assert row["isrc"] == "ID1"
    assert row["ingested_at"] == "now"


def test_to_row_handles_missing_context():
    row = extract.to_row(item("2026-12-01T10:00:00.000Z", context=None), "now")
    assert row["context_type"] is None and row["context_uri"] is None


def test_to_row_skips_local_track_without_id():
    assert extract.to_row(item("2026-12-01T10:00:00.000Z", track_id=None), "now") is None


# --- cursor and merge -----------------------------------------------------


def test_latest_played_at_empty_dir(tmp_path):
    assert extract.latest_played_at(tmp_path) is None


def test_merge_dedupes_splits_by_month_and_is_idempotent(tmp_path):
    rows = [
        extract.to_row(item(ts), "now")
        for ts in [
            "2026-12-01T10:00:00.000Z",
            "2026-11-30T23:00:00.000Z",
            "2026-12-01T09:00:00.000Z",
            "2026-12-01T10:00:00.000Z",  # duplicate
        ]
    ]
    assert extract.merge_rows(rows, tmp_path) == 3
    assert sorted(p.name for p in tmp_path.iterdir()) == ["2026-11.jsonl", "2026-12.jsonl"]

    dec = read_rows(tmp_path / "2026-12.jsonl")
    assert [r["played_at"] for r in dec] == ["2026-12-01T09:00:00.000Z", "2026-12-01T10:00:00.000Z"]

    before = (tmp_path / "2026-12.jsonl").read_bytes()
    assert extract.merge_rows(rows, tmp_path) == 0
    assert (tmp_path / "2026-12.jsonl").read_bytes() == before

    assert extract.latest_played_at(tmp_path) == "2026-12-01T10:00:00.000Z"


def test_to_epoch_ms():
    assert extract.to_epoch_ms("1970-01-01T00:00:01.500Z") == 1500


# --- HTTP -----------------------------------------------------------------


def test_refresh_access_token_posts_refresh_grant():
    calls = []

    def post(url, data, auth, timeout):
        calls.append((url, data, auth))
        return FakeResponse({"access_token": "acc"})

    assert extract.refresh_access_token("id", "secret", "ref", post) == "acc"
    url, data, auth = calls[0]
    assert url == extract.TOKEN_URL
    assert data == {"grant_type": "refresh_token", "refresh_token": "ref"}
    assert auth == ("id", "secret")


def test_refresh_access_token_explains_revoked_token():
    def post(*args, **kwargs):
        return FakeResponse(
            {"error": "invalid_grant", "error_description": "Refresh token revoked"}, 400
        )

    with pytest.raises(SystemExit, match="invalid_grant: Refresh token revoked"):
        extract.refresh_access_token("id", "secret", "ref", post)


def test_fetch_follows_next_and_stops_on_empty_page():
    pages = {
        extract.RECENTLY_PLAYED_URL: {"items": [item("2026-12-01T10:00:00Z")], "next": "page2"},
        "page2": {"items": [item("2026-12-01T11:00:00Z")], "next": "page3"},
        "page3": {"items": [], "next": "page4"},
    }
    seen = []

    def get(url, params, headers, timeout):
        seen.append((url, params))
        assert headers["Authorization"] == "Bearer acc"
        return FakeResponse(pages[url])

    items = extract.fetch_recently_played("acc", 123, get)
    assert len(items) == 2
    assert seen[0] == (extract.RECENTLY_PLAYED_URL, {"limit": 50, "after": 123})
    assert [u for u, _ in seen] == [extract.RECENTLY_PLAYED_URL, "page2", "page3"]


def test_fetch_reports_spotify_error_body():
    body = {"error": {"status": 403, "message": "Forbidden"}}
    with pytest.raises(SystemExit, match="403.*Forbidden"):
        extract.fetch_recently_played("acc", None, lambda *a, **k: FakeResponse(body, 403))


# --- run ------------------------------------------------------------------

ENV = {"SPOTIFY_CLIENT_ID": "id", "SPOTIFY_CLIENT_SECRET": "s", "SPOTIFY_REFRESH_TOKEN": "r"}


def fake_post(*args, **kwargs):
    return FakeResponse({"access_token": "acc"})


def test_run_uses_cursor_from_existing_data(tmp_path):
    extract.merge_rows([extract.to_row(item("2026-12-01T10:00:00.000Z"), "old")], tmp_path)
    afters = []

    def get(url, params, headers, timeout):
        afters.append(params.get("after"))
        return FakeResponse(
            {"items": [item("2026-12-01T10:00:00.000Z"), item("2026-12-01T11:00:00.000Z")]}
        )

    added = extract.run(
        ENV, tmp_path, fake_post, get, now=lambda: datetime(2026, 12, 1, 12, tzinfo=UTC)
    )
    assert added == 1
    assert afters == [extract.to_epoch_ms("2026-12-01T10:00:00.000Z")]
    rows = read_rows(tmp_path / "2026-12.jsonl")
    assert rows[-1]["ingested_at"] == "2026-12-01T12:00:00+00:00"


def test_run_without_data_fetches_latest(tmp_path):
    def get(url, params, headers, timeout):
        assert "after" not in params
        return FakeResponse({"items": []})

    assert extract.run(ENV, tmp_path, fake_post, get) == 0
    assert list(tmp_path.iterdir()) == []


def test_run_requires_env(tmp_path):
    with pytest.raises(SystemExit, match="SPOTIFY_REFRESH_TOKEN"):
        extract.run({"SPOTIFY_CLIENT_ID": "id", "SPOTIFY_CLIENT_SECRET": "s"}, tmp_path)
