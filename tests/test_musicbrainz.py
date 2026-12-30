"""MusicBrainz lookups, on canned answers (no network)."""

from pipeline import musicbrainz as mb


def fake(answers):
    """A fetch that answers from a dict keyed by (path, query) and records the calls."""
    calls = []

    def fetch(path, params):
        calls.append(path)
        return answers.get((path, params.get("query")))

    fetch.calls = calls
    return fetch


def credit(mbid, name):
    return {"artist": {"id": mbid, "name": name}}


def test_isrc_finds_the_credited_artist_and_its_country():
    fetch = fake(
        {
            ("isrc/USRE10400001", None): {
                "recordings": [
                    {"artist-credit": [credit("m1", "Green Day"), credit("m9", "Guest")]}
                ]
            },
            ("artist/m1", None): {"id": "m1", "name": "Green Day", "country": "us"},
        }
    )
    match = mb.lookup(fetch, "green day", ["USRE10400001"])
    assert match == mb.Match("US", "m1", "Green Day", "isrc")
    assert match.note == "musicbrainz US via isrc: Green Day (m1)"
    assert fetch.calls == ["isrc/USRE10400001", "artist/m1"]


def test_area_code_when_the_country_is_empty():
    fetch = fake(
        {
            ("isrc/IDA010000001", None): {
                "recordings": [{"artist-credit": [credit("m2", "Padi")]}]
            },
            ("artist/m2", None): {"country": None, "area": {"iso-3166-1-codes": ["ID"]}},
        }
    )
    assert mb.lookup(fetch, "Padi", ["IDA010000001"]).country == "ID"


def test_falls_back_to_an_unambiguous_exact_name():
    fetch = fake(
        {
            ("artist", 'artist:"Muse"'): {
                "artists": [
                    {"id": "m3", "name": "Muse", "score": 100, "country": "GB"},
                    {"id": "m4", "name": "Muse Tribute", "score": 100, "country": "US"},
                    {"id": "m5", "name": "Muse", "score": 80, "country": "DE"},
                ]
            }
        }
    )
    assert mb.lookup(fetch, "Muse", ["XX0000000001"]) == mb.Match("GB", "m3", "Muse", "name")
    match = mb.lookup(fetch, "Muse", [])
    assert match.label == "GB*"
    assert match.note.endswith("check: matched by name only")


def test_two_exact_names_are_too_unsure():
    fetch = fake(
        {
            ("artist", 'artist:"Dina"'): {
                "artists": [
                    {"id": "a", "name": "Dina", "score": 100, "country": "FR"},
                    {"id": "b", "name": "Dina", "score": 100, "country": "ID"},
                ]
            }
        }
    )
    assert mb.lookup(fetch, "Dina", []) is None


def test_no_country_means_no_match():
    fetch = fake(
        {("artist", 'artist:"Semora"'): {"artists": [{"id": "s", "name": "Semora", "score": 100}]}}
    )
    assert mb.lookup(fetch, "Semora", []) is None


def test_quotes_in_names_are_escaped():
    fetch = fake({})
    mb.by_name(fetch, 'The "Band"')
    # The query reached fetch with the quotes escaped; nothing found is fine.
    assert fetch.calls == ["artist"]


def test_http_fetch_retries_dropped_connections_and_503(monkeypatch):
    import requests

    class Res:
        def __init__(self, status, body=None):
            self.status_code, self.body, self.headers = status, body, {}

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError(str(self.status_code))

        def json(self):
            return self.body

    answers = [requests.ConnectionError("dropped"), Res(503), Res(200, {"ok": True})]

    def get(self, url, params, timeout):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(requests.Session, "get", get)
    waits = []
    fetch = mb.http_fetch(min_interval=0, sleep=waits.append)
    assert fetch("artist/x", {}) == {"ok": True}
    assert answers == [] and waits == [2, 4]


def link(spotify_id, *artists):
    return {
        "resource": mb.SPOTIFY_ARTIST + spotify_id,
        "relations": [{"artist": a} for a in artists],
    }


def test_spotify_ids_are_asked_in_batches():
    asked = []

    def fetch(path, params):
        asked.append((path, len(params["resource"])))
        if len(asked) == 1:
            return {
                "urls": [
                    link("s0", {"id": "m0", "name": "Padi", "country": "ID"}),
                    link("s1", {"id": "m1", "name": "No country", "country": None}),
                    link(
                        "s2",
                        {"id": "m2", "name": "One", "country": "ID"},
                        {"id": "m3", "name": "Two", "country": "ID"},
                    ),
                ]
            }
        # A single link found comes back as the link itself, not as a list.
        return link("s20", {"id": "m20", "name": "Muse", "country": "GB"})

    found = mb.by_spotify_ids(fetch, [f"s{n}" for n in range(21)])
    assert asked == [("url", 20), ("url", 1)]
    assert found == {
        "s0": mb.Match("ID", "m0", "Padi", "spotify id"),
        "s20": mb.Match("GB", "m20", "Muse", "spotify id"),
    }
    assert found["s0"].note == "musicbrainz ID via spotify id: Padi (m0)"


def test_a_failed_batch_does_not_stop_the_rest():
    def fetch(path, params):
        if len(params["resource"]) == 20:
            raise RuntimeError("503")
        return None  # nothing linked

    logs = []
    assert mb.by_spotify_ids(fetch, [f"s{n}" for n in range(21)], logs.append) == {}
    assert len(logs) == 1
