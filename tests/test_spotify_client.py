"""Unit tests untuk Spotify Client"""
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
            redirect_uri="http://127.0.0.1:8888/callback"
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
                    'artists': [{'id': 'artist1', 'name': 'Test Artist'}],
                    'album': {'id': 'album1', 'name': 'Test Album'},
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
