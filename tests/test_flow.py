"""Tests for the flow entrypoint and state handling (no Prefect server needed)."""
from unittest.mock import Mock, patch

import pytest

from flows import spotify_etl
from utils.state_manager import StateManager


def test_latest_played_at_uses_max_not_first():
    tracks = [{"played_at": "2024-01-01T10:00:00Z"}, {"played_at": "2024-01-01T12:00:00Z"}]
    assert spotify_etl.latest_played_at(tracks) == "2024-01-01T12:00:00Z"


def test_state_manager_reads_gcs_only():
    gcs = Mock()
    gcs.download_json.return_value = {"last_played_at": "X"}
    assert StateManager(gcs).get_last_timestamp() == "X"


def test_state_manager_missing_state_returns_none():
    gcs = Mock()
    gcs.download_json.side_effect = Exception("404")
    assert StateManager(gcs).get_last_timestamp() is None


def test_cli_rejects_bad_limit():
    with pytest.raises(SystemExit):
        spotify_etl.main(["--limit", "99"])


def test_flow_runs_without_server_and_saves_max_timestamp():
    tracks = [{"played_at": "2024-01-01T10:00:00Z"}, {"played_at": "2024-01-01T12:00:00Z"}]
    gcs = Mock()
    gcs.download_json.side_effect = Exception("404")
    gcs.upload_json.return_value = "gs://b/raw/x.jsonl"
    with patch.object(spotify_etl, "GCSClient", return_value=gcs), \
         patch.object(spotify_etl, "extract_spotify_data", return_value=tracks), \
         patch.object(spotify_etl, "load_to_gcs", return_value="gs://b/raw/x.jsonl"):
        result = spotify_etl.spotify_elt_flow.fn(limit=50)
    assert result["status"] == "success"
    assert result["last_timestamp"] == "2024-01-01T12:00:00Z"


def test_raw_path_is_hive_partitioned_and_unique():
    from datetime import datetime, timezone
    p = spotify_etl.raw_object_path(datetime(2026, 10, 24, 9, 5, 7, tzinfo=timezone.utc), "abc")
    assert p == "raw/spotify/recently_played/dt=2026-10-24/20261024T090507Z_abc.jsonl"


def test_raw_metadata_keeps_record_unchanged():
    from datetime import datetime, timezone
    rec = {"played_at": "2026-10-24T09:00:00Z", "track_id": "t1"}
    out = spotify_etl.add_raw_metadata([rec], "b1", datetime(2026, 10, 24, tzinfo=timezone.utc))
    assert out[0] == {**rec, "_loaded_at": "2026-10-24T00:00:00+00:00", "_batch_id": "b1"}
    assert "_batch_id" not in rec
