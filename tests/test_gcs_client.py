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
