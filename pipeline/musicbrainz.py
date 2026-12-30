"""Country of an artist from MusicBrainz, as a suggestion for the origin seed (ADR 0011).

Spotify's API has no country for an artist, and an ISRC prefix names the registrant,
not the artist. MusicBrainz, an open music database, keeps a country or area per
artist. The lookup goes by the artist's Spotify link first, which is exact, then by
ISRC, because an ISRC pins the exact recording the plays came from, and falls back to
an exact-name search that must be unambiguous.

The answer is only a suggestion: MusicBrainz can be empty or wrong for smaller
Indonesian artists, so the owner still decides what goes into `origin`.

MusicBrainz asks for at most one request a second and a User-Agent that names the
application: https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

import requests

API = "https://musicbrainz.org/ws/2"
USER_AGENT = "spotify-elt/0.1 ( https://github.com/imam-db/spotify-elt )"
SPOTIFY_ARTIST = "https://open.spotify.com/artist/"
URL_BATCH = 20
NAME_CHECK = ", check: matched by name only"
Fetch = Callable[[str, dict], dict | None]


@dataclass(frozen=True)
class Match:
    country: str  # ISO 3166-1 alpha-2, e.g. "ID"
    ref: str  # the artist's id in the source: an MBID or a Wikidata item
    name: str
    via: str  # "spotify id", "isrc" or "name"
    source: str = "musicbrainz"  # or "wikidata"

    @property
    def note(self) -> str:
        # A name match can be another artist with the same name: say so in the seed.
        check = NAME_CHECK if self.via == "name" else ""
        who = f"{self.name} ({self.ref})" if self.name else self.ref
        return f"{self.source} {self.country} via {self.via}: {who}{check}"

    @property
    def label(self) -> str:
        """The country for the printed list, starred when matched by name only."""
        return self.country + ("*" if self.via == "name" else "")


def http_fetch(min_interval: float = 1.1, retries: int = 4, sleep=time.sleep) -> Fetch:
    """A fetch that waits between calls, returns None on 404, and retries a 503.

    MusicBrainz answers 503 when a client goes over its rate, and sometimes drops the
    connection; the call is tried again after Retry-After, or after 2, 4, 8 … seconds."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    last = [0.0]

    def fetch(path: str, params: dict) -> dict | None:
        for attempt in range(retries + 1):
            wait = last[0] + min_interval - time.monotonic()
            if wait > 0:
                sleep(wait)
            last[0] = time.monotonic()
            try:
                res = session.get(f"{API}/{path}", params={**params, "fmt": "json"}, timeout=20)
            except requests.ConnectionError:
                if attempt == retries:
                    raise
                sleep(2 ** (attempt + 1))
                continue
            if res.status_code == 503 and attempt < retries:
                after = res.headers.get("Retry-After", "")
                sleep(float(after) if after.isdigit() else 2 ** (attempt + 1))
                continue
            if res.status_code == 404:
                return None
            res.raise_for_status()
            return res.json()
        return None  # not reached: the last attempt returns or raises

    return fetch


def _country(artist: dict) -> str | None:
    """The artist's country, or the ISO code of its area when the country is empty."""
    if artist.get("country"):
        return artist["country"].upper()
    codes = (artist.get("area") or {}).get("iso-3166-1-codes") or []
    return codes[0].upper() if len(codes) == 1 else None


def _same(a: str, b: str) -> bool:
    return a.casefold().strip() == b.casefold().strip()


def by_spotify_ids(fetch: Fetch, artist_ids: list[str], log=print) -> dict[str, Match]:
    """Artists MusicBrainz links to these Spotify artist pages, many per request."""
    matches = {}
    for start in range(0, len(artist_ids), URL_BATCH):
        batch = artist_ids[start : start + URL_BATCH]
        params = {"resource": [SPOTIFY_ARTIST + i for i in batch], "inc": "artist-rels"}
        try:
            found = fetch("url", params) or {}
        except Exception as error:  # one failed batch should not stop the rest
            log(f"  musicbrainz failed for {len(batch)} Spotify ids: {error}")
            continue
        # One link found is answered as the link itself, several as a list.
        for url in found.get("urls", [found] if found.get("resource") else []):
            artists = {
                r["artist"]["id"]: r["artist"] for r in url.get("relations", []) if r.get("artist")
            }
            if len(artists) != 1:
                continue
            artist = next(iter(artists.values()))
            country = _country(artist)
            if country:
                artist_id = url["resource"].rsplit("/", 1)[-1]
                matches[artist_id] = Match(country, artist["id"], artist["name"], "spotify id")
    return matches


def by_isrc(fetch: Fetch, isrc: str, artist_name: str) -> Match | None:
    """The credited artist on a recording with this ISRC whose name matches ours."""
    found = fetch(f"isrc/{isrc}", {"inc": "artist-credits"})
    mbids = {
        credit["artist"]["id"]: credit["artist"]["name"]
        for rec in (found or {}).get("recordings", [])
        for credit in rec.get("artist-credit", [])
        if _same(credit.get("artist", {}).get("name", ""), artist_name)
    }
    if len(mbids) != 1:
        return None
    mbid, name = next(iter(mbids.items()))
    artist = fetch(f"artist/{mbid}", {})
    country = _country(artist or {})
    return Match(country, mbid, name, "isrc") if country else None


def by_name(fetch: Fetch, artist_name: str) -> Match | None:
    """An exact-name search with a single top-score hit; anything less is too unsure."""
    quoted = artist_name.replace("\\", "\\\\").replace('"', '\\"')
    found = fetch("artist", {"query": f'artist:"{quoted}"', "limit": 5})
    hits = [
        a
        for a in (found or {}).get("artists", [])
        if a.get("score", 0) == 100 and _same(a.get("name", ""), artist_name)
    ]
    if len(hits) != 1:
        return None
    country = _country(hits[0])
    return Match(country, hits[0]["id"], hits[0]["name"], "name") if country else None


def lookup(fetch: Fetch, artist_name: str, isrcs: list[str]) -> Match | None:
    for isrc in isrcs[:2]:
        match = by_isrc(fetch, isrc, artist_name)
        if match:
            return match
    return by_name(fetch, artist_name)
