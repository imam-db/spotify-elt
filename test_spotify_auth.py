"""Test Spotify authentication"""
import os
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()

client_id = os.getenv("SPOTIFY_CLIENT_ID")
client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")

print(f"Client ID: {client_id}")
print(f"Redirect URI: {redirect_uri}")

sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=client_id,
    client_secret=client_secret,
    redirect_uri=redirect_uri,
    scope="user-read-recently-played"
))

print("\nTrying to authenticate...")
results = sp.current_user_recently_played(limit=1)
print(f"✅ Success! Got {len(results['items'])} tracks")
