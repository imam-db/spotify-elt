"""Spotify API Client wrapper

Attribution: parts of this client were adapted from <SOURCE / AUTHOR / LICENSE - TODO: fill in>.
"""
import spotipy
import os
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth
from datetime import datetime
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


SCOPE = (
    "user-read-recently-played user-top-read user-library-read "
    "user-read-playback-state user-read-currently-playing"
)
DEFAULT_REDIRECT_URI = "http://127.0.0.1:8888/callback"


def build_auth_manager(client_id: str, client_secret: str, refresh_token: str) -> SpotifyOAuth:
    """Headless OAuth: token kept in memory, refreshed from the refresh token, never opens a browser."""
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Missing SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET / SPOTIFY_REFRESH_TOKEN. "
            "Run scripts/get_refresh_token.py once locally to obtain the refresh token."
        )
    cache = MemoryCacheHandler(
        token_info={
            "access_token": "",
            "refresh_token": refresh_token,
            "expires_at": 0,  # force refresh on first use
            "scope": SCOPE,
            "token_type": "Bearer",
        }
    )
    return SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI", DEFAULT_REDIRECT_URI),
        scope=SCOPE,
        cache_handler=cache,
        open_browser=False,
    )


class SpotifyClient:
    """Wrapper untuk Spotify API dengan headless authentication"""

    def __init__(self, client_id: str, client_secret: str, refresh_token: str):
        self.sp = spotipy.Spotify(
            auth_manager=build_auth_manager(client_id, client_secret, refresh_token)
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
    
    def get_recently_played(self, limit: int = 50, after: str = None) -> List[Dict]:
        """
        Ambil recently played tracks dari Spotify
        Endpoint: GET https://api.spotify.com/v1/me/player/recently-played
        
        Args:
            limit: Jumlah tracks (max 50)
            after: Unix timestamp (milliseconds) atau ISO timestamp untuk incremental load
            
        Returns:
            List of dicts dengan track information lengkap
        """
        try:
            # Convert ISO timestamp to unix milliseconds if needed
            after_ms = None
            if after:
                from dateutil import parser
                dt = parser.parse(after)
                after_ms = int(dt.timestamp() * 1000)
                logger.info(f"Fetching tracks after {after} (unix: {after_ms})")
            
            # Call API with after parameter
            if after_ms:
                results = self.sp.current_user_recently_played(limit=limit, after=after_ms)
            else:
                results = self.sp.current_user_recently_played(limit=limit)
            
            tracks = []
            
            for item in results['items']:
                track = item['track']
                album = track['album']
                
                # Extract semua artists (untuk featuring/kolaborasi)
                all_artists = [{
                    'id': artist['id'],
                    'name': artist['name'],
                    'uri': artist['uri']
                } for artist in track['artists']]
                
                # Extract data lengkap
                track_data = {
                    # Playback info
                    'played_at': item['played_at'],
                    
                    # Track details
                    'track_id': track['id'],
                    'track_name': track['name'],
                    'track_uri': track['uri'],
                    'track_number': track.get('track_number'),
                    'disc_number': track.get('disc_number'),
                    'duration_ms': track['duration_ms'],
                    'popularity': track['popularity'],
                    'explicit': track['explicit'],
                    'is_local': track.get('is_local', False),
                    'preview_url': track.get('preview_url'),
                    'isrc': track.get('external_ids', {}).get('isrc'),
                    
                    # Artist info (primary + all artists)
                    'artist_id': track['artists'][0]['id'],
                    'artist_name': track['artists'][0]['name'],
                    'all_artists': all_artists,
                    
                    # Album details
                    'album_id': album['id'],
                    'album_name': album['name'],
                    'album_uri': album['uri'],
                    'album_type': album.get('album_type'),
                    'album_release_date': album.get('release_date'),
                    'album_release_date_precision': album.get('release_date_precision'),
                    'album_total_tracks': album.get('total_tracks'),
                    'album_images': album.get('images', []),
                    
                    # Metadata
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
    
    def get_artist_details(self, artist_ids: List[str]) -> List[Dict]:
        """
        Ambil detail lengkap untuk artists
        Endpoint: GET https://api.spotify.com/v1/artists
        
        Args:
            artist_ids: List of artist IDs (max 50)
            
        Returns:
            List of dicts dengan artist details
        """
        try:
            # Spotify API allows max 50 artists per request
            results = self.sp.artists(artist_ids)
            artists = []
            
            for artist in results['artists']:
                if artist:  # Sometimes returns None
                    artist_data = {
                        'artist_id': artist['id'],
                        'artist_name': artist['name'],
                        'artist_uri': artist['uri'],
                        'genres': artist.get('genres', []),
                        'popularity': artist.get('popularity'),
                        'followers': artist.get('followers', {}).get('total'),
                        'images': artist.get('images', []),
                        'ingestion_timestamp': datetime.utcnow().isoformat()
                    }
                    artists.append(artist_data)
            
            logger.info(f"Successfully fetched details for {len(artists)} artists")
            return artists
            
        except Exception as e:
            logger.error(f"Error fetching artist details: {e}")
            raise
    
    def get_album_details(self, album_ids: List[str]) -> List[Dict]:
        """
        Ambil detail lengkap untuk albums
        Endpoint: GET https://api.spotify.com/v1/albums
        
        Args:
            album_ids: List of album IDs (max 20)
            
        Returns:
            List of dicts dengan album details
        """
        try:
            # Spotify API allows max 20 albums per request
            results = self.sp.albums(album_ids)
            albums = []
            
            for album in results['albums']:
                if album:  # Sometimes returns None
                    album_data = {
                        'album_id': album['id'],
                        'album_name': album['name'],
                        'album_uri': album['uri'],
                        'album_type': album.get('album_type'),
                        'release_date': album.get('release_date'),
                        'release_date_precision': album.get('release_date_precision'),
                        'total_tracks': album.get('total_tracks'),
                        'label': album.get('label'),
                        'popularity': album.get('popularity'),
                        'genres': album.get('genres', []),
                        'artists': [{
                            'id': artist['id'],
                            'name': artist['name'],
                            'uri': artist['uri']
                        } for artist in album.get('artists', [])],
                        'images': album.get('images', []),
                        'copyrights': album.get('copyrights', []),
                        'available_markets': album.get('available_markets', []),
                        'ingestion_timestamp': datetime.utcnow().isoformat()
                    }
                    albums.append(album_data)
            
            logger.info(f"Successfully fetched details for {len(albums)} albums")
            return albums
            
        except Exception as e:
            logger.error(f"Error fetching album details: {e}")
            raise
    
    def get_current_playback(self) -> Dict:
        """
        Ambil informasi playback saat ini (currently playing)
        Endpoint: GET https://api.spotify.com/v1/me/player
        
        Returns:
            Dict dengan playback information atau None jika tidak ada yang diputar
        """
        try:
            playback = self.sp.current_playback()
            
            if not playback:
                logger.info("No active playback")
                return None
            
            track = playback.get('item')
            if not track:
                return None
            
            playback_data = {
                'timestamp': playback.get('timestamp'),
                'progress_ms': playback.get('progress_ms'),
                'is_playing': playback.get('is_playing'),
                'currently_playing_type': playback.get('currently_playing_type'),
                
                # Device info
                'device_id': playback.get('device', {}).get('id'),
                'device_name': playback.get('device', {}).get('name'),
                'device_type': playback.get('device', {}).get('type'),
                'device_volume': playback.get('device', {}).get('volume_percent'),
                
                # Playback settings
                'shuffle_state': playback.get('shuffle_state'),
                'repeat_state': playback.get('repeat_state'),
                
                # Context (playlist/album/artist)
                'context_type': playback.get('context', {}).get('type') if playback.get('context') else None,
                'context_uri': playback.get('context', {}).get('uri') if playback.get('context') else None,
                
                # Track info
                'track_id': track['id'],
                'track_name': track['name'],
                'artist_name': track['artists'][0]['name'],
                'album_name': track['album']['name'],
                
                'ingestion_timestamp': datetime.utcnow().isoformat()
            }
            
            logger.info(f"Currently playing: {track['name']} by {track['artists'][0]['name']}")
            return playback_data
            
        except Exception as e:
            logger.error(f"Error fetching current playback: {e}")
            raise
    
    def get_user_playlists(self, limit: int = 50) -> List[Dict]:
        """
        Ambil playlists user
        Endpoint: GET https://api.spotify.com/v1/me/playlists
        
        Args:
            limit: Jumlah playlists (max 50)
            
        Returns:
            List of dicts dengan playlist information
        """
        try:
            results = self.sp.current_user_playlists(limit=limit)
            playlists = []
            
            for playlist in results['items']:
                playlist_data = {
                    'playlist_id': playlist['id'],
                    'playlist_name': playlist['name'],
                    'playlist_uri': playlist['uri'],
                    'description': playlist.get('description'),
                    'owner_id': playlist['owner']['id'],
                    'owner_name': playlist['owner']['display_name'],
                    'public': playlist.get('public'),
                    'collaborative': playlist.get('collaborative'),
                    'total_tracks': playlist['tracks']['total'],
                    'snapshot_id': playlist['snapshot_id'],
                    'images': playlist.get('images', []),
                    'ingestion_timestamp': datetime.utcnow().isoformat()
                }
                playlists.append(playlist_data)
            
            logger.info(f"Successfully fetched {len(playlists)} playlists")
            return playlists
            
        except Exception as e:
            logger.error(f"Error fetching playlists: {e}")
            raise
    
    def get_top_artists(self, time_range: str = "medium_term", limit: int = 50) -> List[Dict]:
        """
        Ambil top artists user dengan detail lengkap
        Endpoint: GET https://api.spotify.com/v1/me/top/artists
        
        Args:
            time_range: short_term (4 weeks), medium_term (6 months), long_term (years)
            limit: Jumlah artists (max 50)
            
        Returns:
            List of dicts dengan artist information
        """
        try:
            results = self.sp.current_user_top_artists(time_range=time_range, limit=limit)
            artists = []
            
            for artist in results['items']:
                artist_data = {
                    'artist_id': artist['id'],
                    'artist_name': artist['name'],
                    'artist_uri': artist['uri'],
                    'genres': artist.get('genres', []),
                    'popularity': artist.get('popularity'),
                    'followers': artist.get('followers', {}).get('total'),
                    'images': artist.get('images', []),
                    'time_range': time_range,
                    'ingestion_timestamp': datetime.utcnow().isoformat()
                }
                artists.append(artist_data)
            
            logger.info(f"Successfully fetched {len(artists)} top artists")
            return artists
            
        except Exception as e:
            logger.error(f"Error fetching top artists: {e}")
            raise
    
    def get_complete_listening_snapshot(self, recently_played_limit: int = 50) -> Dict:
        """
        Ambil snapshot lengkap dari listening activity user
        Menggabungkan recently played, current playback, top tracks, dan top artists
        
        Args:
            recently_played_limit: Jumlah recently played tracks
            
        Returns:
            Dict dengan semua data listening activity
        """
        try:
            logger.info("Fetching complete listening snapshot...")
            
            snapshot = {
                'snapshot_timestamp': datetime.utcnow().isoformat(),
                'recently_played': [],
                'current_playback': None,
                'top_tracks_short': [],
                'top_tracks_medium': [],
                'top_artists_short': [],
                'top_artists_medium': [],
                'saved_tracks_sample': [],
                'playlists': []
            }
            
            # Recently played dengan audio features
            logger.info("Fetching recently played tracks...")
            snapshot['recently_played'] = self.get_recently_played(
                limit=recently_played_limit, 
                include_audio_features=True
            )
            
            # Current playback
            logger.info("Fetching current playback...")
            snapshot['current_playback'] = self.get_current_playback()
            
            # Top tracks (short & medium term)
            logger.info("Fetching top tracks...")
            snapshot['top_tracks_short'] = self.get_top_tracks(time_range="short_term", limit=20)
            snapshot['top_tracks_medium'] = self.get_top_tracks(time_range="medium_term", limit=20)
            
            # Top artists (short & medium term)
            logger.info("Fetching top artists...")
            snapshot['top_artists_short'] = self.get_top_artists(time_range="short_term", limit=20)
            snapshot['top_artists_medium'] = self.get_top_artists(time_range="medium_term", limit=20)
            
            # Sample of saved tracks
            logger.info("Fetching saved tracks sample...")
            snapshot['saved_tracks_sample'] = self.get_saved_tracks(limit=20)
            
            # User playlists
            logger.info("Fetching user playlists...")
            snapshot['playlists'] = self.get_user_playlists(limit=50)
            
            logger.info("✅ Complete listening snapshot fetched successfully!")
            return snapshot
            
        except Exception as e:
            logger.error(f"Error fetching complete listening snapshot: {e}")
            raise
