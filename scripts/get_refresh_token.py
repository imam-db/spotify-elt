"""Sekali jalan di laptop: login ke Spotify dan cetak refresh token.

    uv run --group dev python scripts/get_refresh_token.py

Butuh SPOTIFY_CLIENT_ID dan SPOTIFY_CLIENT_SECRET di .env, dan redirect URI
`http://127.0.0.1:8888/callback` terdaftar di Spotify Developer Dashboard.
Simpan hasilnya sebagai secret SPOTIFY_REFRESH_TOKEN di GitHub. Jangan commit.
"""

import os

from dotenv import load_dotenv
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()

oauth = SpotifyOAuth(
    client_id=os.environ["SPOTIFY_CLIENT_ID"],
    client_secret=os.environ["SPOTIFY_CLIENT_SECRET"],
    redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback"),
    scope="user-read-recently-played",
    cache_handler=MemoryCacheHandler(),  # jangan tulis token ke disk
    open_browser=True,
)
token = oauth.get_access_token(as_dict=True, check_cache=False)
print("\nSPOTIFY_REFRESH_TOKEN:\n")
print(token["refresh_token"])
print("\nSimpan ke GitHub:  gh secret set SPOTIFY_REFRESH_TOKEN")
