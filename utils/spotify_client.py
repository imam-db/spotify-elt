"""Spotify API Client wrapper"""
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from datetime import datetime
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class SpotifyClient:
    """Wrapper untuk Spotify API dengan authentication"""
    
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str):
        self.sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=client_id,
                client_secret=client_secret,
                redirect_uri=redirect_uri,
                scope="user-read-recently-played user-top-read user-library-read"
            )
        )
    
    def _make_request(self, endpoint: str, params: dict = None) -> dict:
        """
        Helper method untuk custom API calls
        
        Args:
            endpoint: API endpoint path (e.g., 'me/player/recently-played')
            params: Query parameters
            
        Returns:
            API response as dict
        """
        try:
            # Spotipy punya method internal untuk custom requests
            response = self.sp._get(endpoint, args=params)
            return response
        except Exception as e:
            logger.error(f"Error making request to {endpoint}: {e}")
            raise
    
    def get_recently_played(self, limit: int = 50) -> List[Dict]:
        """
        Ambil recently played tracks dari Spotify
        Endpoint: GET https://api.spotify.com/v1/me/player/recently-played
        
        Args:
            limit: Jumlah tracks (max 50)
            
        Returns:
            List of dicts dengan track information
        """
        try:
            results = self.sp.current_user_recently_played(limit=limit)
            tracks = []
            
            for item in results['items']:
                track = item['track']
                
                # Extract data yang dibutuhkan
                track_data = {
                    'played_at': item['played_at'],
                    'track_id': track['id'],
                    'track_name': track['name'],
                    'artist_id': track['artists'][0]['id'],
                    'artist_name': track['artists'][0]['name'],
                    'album_id': track['album']['id'],
                    'album_name': track['album']['name'],
                    'duration_ms': track['duration_ms'],
                    'popularity': track['popularity'],
                    'explicit': track['explicit'],
                    'ingestion_timestamp': datetime.utcnow().isoformat()
                }
                tracks.append(track_data)
            
            logger.info(f"Successfully fetched {len(tracks)} tracks")
            return tracks
            
        except Exception as e:
            logger.error(f"Error fetching recently played: {e}")
            raise
    
    def get_top_tracks(self, time_range: str = "medium_term", limit: int = 50) -> List[Dict]:
        """
        Ambil top tracks user
        Endpoint: GET https://api.spotify.com/v1/me/top/tracks
        
        Args:
            time_range: short_term (4 weeks), medium_term (6 months), long_term (years)
            limit: Jumlah tracks (max 50)
            
        Returns:
            List of dicts dengan track information
        """
        try:
            results = self.sp.current_user_top_tracks(time_range=time_range, limit=limit)
            tracks = []
            
            for track in results['items']:
                track_data = {
                    'track_id': track['id'],
                    'track_name': track['name'],
                    'artist_id': track['artists'][0]['id'],
                    'artist_name': track['artists'][0]['name'],
                    'album_id': track['album']['id'],
                    'album_name': track['album']['name'],
                    'duration_ms': track['duration_ms'],
                    'popularity': track['popularity'],
                    'explicit': track['explicit'],
                    'time_range': time_range,
                    'ingestion_timestamp': datetime.utcnow().isoformat()
                }
                tracks.append(track_data)
            
            logger.info(f"Successfully fetched {len(tracks)} top tracks")
            return tracks
            
        except Exception as e:
            logger.error(f"Error fetching top tracks: {e}")
            raise
    
    def get_saved_tracks(self, limit: int = 50) -> List[Dict]:
        """
        Ambil saved/liked tracks user
        Endpoint: GET https://api.spotify.com/v1/me/tracks
        
        Args:
            limit: Jumlah tracks (max 50)
            
        Returns:
            List of dicts dengan track information
        """
        try:
            results = self.sp.current_user_saved_tracks(limit=limit)
            tracks = []
            
            for item in results['items']:
                track = item['track']
                
                track_data = {
                    'added_at': item['added_at'],
                    'track_id': track['id'],
                    'track_name': track['name'],
                    'artist_id': track['artists'][0]['id'],
                    'artist_name': track['artists'][0]['name'],
                    'album_id': track['album']['id'],
                    'album_name': track['album']['name'],
                    'duration_ms': track['duration_ms'],
                    'popularity': track['popularity'],
                    'explicit': track['explicit'],
                    'ingestion_timestamp': datetime.utcnow().isoformat()
                }
                tracks.append(track_data)
            
            logger.info(f"Successfully fetched {len(tracks)} saved tracks")
            return tracks
            
        except Exception as e:
            logger.error(f"Error fetching saved tracks: {e}")
            raise
    
    def get_audio_features(self, track_ids: List[str]) -> List[Dict]:
        """
        Ambil audio features untuk tracks (danceability, energy, tempo, dll)
        Endpoint: GET https://api.spotify.com/v1/audio-features
        
        Args:
            track_ids: List of track IDs (max 100)
            
        Returns:
            List of dicts dengan audio features
        """
        try:
            results = self.sp.audio_features(track_ids)
            features = []
            
            for feature in results:
                if feature:  # Sometimes returns None
                    feature_data = {
                        'track_id': feature['id'],
                        'danceability': feature['danceability'],
                        'energy': feature['energy'],
                        'key': feature['key'],
                        'loudness': feature['loudness'],
                        'mode': feature['mode'],
                        'speechiness': feature['speechiness'],
                        'acousticness': feature['acousticness'],
                        'instrumentalness': feature['instrumentalness'],
                        'liveness': feature['liveness'],
                        'valence': feature['valence'],
                        'tempo': feature['tempo'],
                        'time_signature': feature['time_signature'],
                        'ingestion_timestamp': datetime.utcnow().isoformat()
                    }
                    features.append(feature_data)
            
            logger.info(f"Successfully fetched audio features for {len(features)} tracks")
            return features
            
        except Exception as e:
            logger.error(f"Error fetching audio features: {e}")
            raise
