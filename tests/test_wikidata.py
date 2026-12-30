"""Wikidata lookups by Spotify artist ID, on canned answers (no network)."""

from pipeline import wikidata as wd


def row(spotify, item, level, country):
    values = {
        "spotify": spotify,
        "item": f"http://www.wikidata.org/entity/{item}",
        "level": level,
        "country": country,
    }
    return {k: {"value": v} for k, v in values.items()}


def answer(*rows):
    return lambda sparql: {"results": {"bindings": list(rows)}}


def test_country_of_origin_wins_over_citizenship():
    query = answer(row("s1", "Q1", "citizen", "FR"), row("s1", "Q1", "origin", "ID"))
    match = wd.by_spotify_ids(query, ["s1"])["s1"]
    assert (match.country, match.via, match.source) == ("ID", "spotify id", "wikidata")
    assert match.note == "wikidata ID via spotify id: Q1"


def test_two_countries_or_two_items_are_left_out():
    query = answer(
        row("s1", "Q1", "citizen", "ID"),
        row("s1", "Q1", "citizen", "NL"),
        row("s2", "Q2", "origin", "ID"),
        row("s2", "Q3", "origin", "ID"),
    )
    assert wd.by_spotify_ids(query, ["s1", "s2"]) == {}


def test_only_plain_ids_reach_the_query():
    asked = []

    def query(sparql):
        asked.append(sparql)
        return {"results": {"bindings": []}}

    wd.by_spotify_ids(query, ["abc123", 'x" } DROP'])
    assert '"abc123"' in asked[0] and "DROP" not in asked[0]
