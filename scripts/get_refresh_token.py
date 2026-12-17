"""Run once on your laptop: log in to Spotify and print a refresh token.

    uv run python scripts/get_refresh_token.py

Needs SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env, and the redirect URI
`http://127.0.0.1:8888/callback` registered in the Spotify Developer Dashboard.
Store the result as the SPOTIFY_REFRESH_TOKEN secret on GitHub. Never commit it.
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
    cache_handler=MemoryCacheHandler(),  # never write the token to disk
    open_browser=True,
)
token = oauth.get_access_token(as_dict=True, check_cache=False)
print("\nSPOTIFY_REFRESH_TOKEN:\n")
print(token["refresh_token"])
print("\nStore it on GitHub:  gh secret set SPOTIFY_REFRESH_TOKEN")
