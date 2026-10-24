"""One-time LOCAL helper: log in to Spotify in a browser and print a refresh token.

Usage (on your laptop, not in Cloud Run):
    SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... python scripts/get_refresh_token.py

The redirect URI (default http://127.0.0.1:8888/callback) must be registered in the
Spotify Developer Dashboard. Store the printed token in Secret Manager as
SPOTIFY_REFRESH_TOKEN; do not commit it. Nothing is written to disk.
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spotipy.cache_handler import MemoryCacheHandler  # noqa: E402
from spotipy.oauth2 import SpotifyOAuth  # noqa: E402

from utils.spotify_client import DEFAULT_REDIRECT_URI, SCOPE  # noqa: E402


def main() -> int:
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    if not (client_id and client_secret):
        print("Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET first.", file=sys.stderr)
        return 1
    auth = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI", DEFAULT_REDIRECT_URI),
        scope=SCOPE,
        cache_handler=MemoryCacheHandler(),
        open_browser=True,
    )
    token = auth.get_access_token(as_dict=True)
    print("\nSPOTIFY_REFRESH_TOKEN (keep secret, put it in Secret Manager):")
    print(token["refresh_token"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
