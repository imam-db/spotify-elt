from unittest.mock import patch

import pytest

from utils.gcs_client import GCSClient


def test_uses_adc_with_project_from_env(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "my-proj")
    with patch("utils.gcs_client.storage.Client") as client:
        GCSClient("bucket")
    client.assert_called_once_with(project="my-proj")


def test_missing_bucket_fails_fast():
    with pytest.raises(RuntimeError):
        GCSClient("")


def test_upload_jsonl_is_write_once(monkeypatch):
    from unittest.mock import MagicMock, patch
    with patch("utils.gcs_client.storage.Client") as client:
        from utils.gcs_client import GCSClient
        c = GCSClient("bkt")
        c.bucket.name = "bkt"
        uri = c.upload_jsonl([{"a": 1}], "raw/x/dt=2026-01-01/f.jsonl")
        blob = c.bucket.blob.return_value
        args, kwargs = blob.upload_from_string.call_args
        assert args[0] == '{"a": 1}\n' and kwargs["if_generation_match"] == 0
        assert uri == "gs://bkt/raw/x/dt=2026-01-01/f.jsonl"
