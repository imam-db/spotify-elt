"""Unit tests for the Spotify client"""
import pytest
from unittest.mock import Mock, patch
from utils.spotify_client import SpotifyClient


@pytest.fixture
def mock_spotify_client():
    """Mock Spotify client"""
    with patch('utils.spotify_client.spotipy.Spotify') as mock:
        client = SpotifyClient(
            client_id="test_id",
            client_secret="test_secret",
            refresh_token="test_refresh"
        )
        yield client, mock


def test_get_recently_played_success(mock_spotify_client):
    """Test successful fetch of recently played tracks"""
    client, mock_sp = mock_spotify_client
    
    # Mock response
    mock_response = {
        'items': [
            {
                'played_at': '2024-01-01T12:00:00Z',
                'track': {
                    'id': 'track1',
                    'name': 'Test Track',
                    'uri': 'spotify:track:track1',
                    'artists': [{'id': 'artist1', 'name': 'Test Artist', 'uri': 'spotify:artist:artist1'}],
                    'album': {'id': 'album1', 'name': 'Test Album', 'uri': 'spotify:album:album1'},
                    'duration_ms': 180000,
                    'popularity': 75,
                    'explicit': False
                }
            }
        ]
    }
    
    client.sp.current_user_recently_played = Mock(return_value=mock_response)
    
    # Test
    tracks = client.get_recently_played(limit=1)
    
    assert len(tracks) == 1
    assert tracks[0]['track_name'] == 'Test Track'
    assert tracks[0]['artist_name'] == 'Test Artist'


def test_get_recently_played_empty(mock_spotify_client):
    """Test when no tracks are returned"""
    client, mock_sp = mock_spotify_client
    
    mock_response = {'items': []}
    client.sp.current_user_recently_played = Mock(return_value=mock_response)
    
    tracks = client.get_recently_played(limit=50)
    
    assert len(tracks) == 0


def test_missing_refresh_token_fails_fast():
    with pytest.raises(RuntimeError):
        SpotifyClient(client_id="a", client_secret="b", refresh_token=None)


def test_auth_is_headless_and_in_memory():
    from spotipy.cache_handler import MemoryCacheHandler
    from utils.spotify_client import build_auth_manager

    auth = build_auth_manager("a", "b", "r")
    assert auth.open_browser is False
    assert isinstance(auth.cache_handler, MemoryCacheHandler)
    assert auth.cache_handler.get_cached_token()["refresh_token"] == "r"


def test_refresh_uses_refresh_token_without_browser():
    from utils.spotify_client import build_auth_manager

    auth = build_auth_manager("a", "b", "r")
    with patch("webbrowser.open") as browser, patch.object(
        auth, "refresh_access_token", return_value={"access_token": "new", "expires_at": 9999999999, "scope": "user-read-recently-played"}
    ) as refresh:
        assert auth.get_access_token(as_dict=False) == "new"
    refresh.assert_called_once_with("r")
    browser.assert_not_called()
