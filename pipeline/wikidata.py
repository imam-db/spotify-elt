"""Country of an artist from Wikidata, found by Spotify artist ID (ADR 0011).

Wikidata (CC0) stores the Spotify artist ID of many artists (property P1902), so the
match is exact: another artist with the same name cannot slip in. The country is the
first of these that is known: country of origin (P495), the country of the place the
group was formed (P740), or citizenship (P27). An artist with two countries on that
level is left out, because the owner has to choose.
"""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Callable

import requests

from pipeline.musicbrainz import Match

ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "artist-origin-lookup/1.0"
BATCH = 300
LEVELS = ("origin", "formed", "citizen")
Query = Callable[[str], dict]

SPARQL = """SELECT ?spotify ?item ?level ?country WHERE {
  VALUES ?spotify { %s }
  ?item wdt:P1902 ?spotify .
  { ?item wdt:P495/wdt:P297 ?country . BIND("origin" AS ?level) }
  UNION { ?item wdt:P740/wdt:P17/wdt:P297 ?country . BIND("formed" AS ?level) }
  UNION { ?item wdt:P27/wdt:P297 ?country . BIND("citizen" AS ?level) }
}"""


def http_query(retries: int = 3, sleep=time.sleep) -> Query:
    def query(sparql: str) -> dict:
        for attempt in range(retries + 1):
            try:
                res = requests.post(
                    ENDPOINT,
                    data={"query": sparql, "format": "json"},
                    headers={"User-Agent": USER_AGENT},
                    timeout=60,
                )
                if res.status_code not in (429, 500, 502, 503, 504) or attempt == retries:
                    res.raise_for_status()
                    return res.json()
            except (requests.ConnectionError, requests.Timeout):
                if attempt == retries:
                    raise
            sleep(2 ** (attempt + 1))
        raise AssertionError("not reached: the last attempt returns or raises")

    return query


def by_spotify_ids(query: Query, artist_ids: list[str]) -> dict[str, Match]:
    found: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    items: dict[str, set] = defaultdict(set)
    # Spotify IDs are letters and digits only; anything else must not reach the query.
    ids = [i for i in artist_ids if i.isascii() and i.isalnum()]
    for start in range(0, len(ids), BATCH):
        values = " ".join(f'"{i}"' for i in ids[start : start + BATCH])
        for row in query(SPARQL % values)["results"]["bindings"]:
            artist_id = row["spotify"]["value"]
            found[artist_id][row["level"]["value"]].add(row["country"]["value"].upper())
            items[artist_id].add(row["item"]["value"].rsplit("/", 1)[-1])
    matches = {}
    for artist_id, levels in found.items():
        countries = next(levels[level] for level in LEVELS if level in levels)
        if len(countries) == 1 and len(items[artist_id]) == 1:
            qid = next(iter(items[artist_id]))
            matches[artist_id] = Match(next(iter(countries)), qid, "", "spotify id", "wikidata")
    return matches
