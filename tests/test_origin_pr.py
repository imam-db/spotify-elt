"""Text for the weekly origin pull request."""

import datetime as dt
from collections import Counter

from pipeline import musicbrainz as mb
from pipeline import origin_pr
from pipeline.suggest_origins import Artist

CHANGELOG = """# Changelog

Notable changes, newest first.

| Date | PR / commit | Change | Spec / ADR |
| --- | --- | --- | --- |
| 2026-12-18 | [#1](x) | Old | - |

## 2026-12-18: old ([#1](x))

- Old.
"""


def artist(aid, name, plays, prefixes):
    return Artist(aid, name, plays, "2026-12-19T00:00:00Z", Counter(prefixes))


def test_report_lists_artists_with_their_suggestions():
    todo = [artist("a1", "Of Monsters | Men", 5, {"US": 5}), artist("a2", "Semora", 1, {"QM": 1})]
    matches = {"a1": mb.Match("IS", "m1", "Of Monsters and Men", "name")}
    text = origin_pr.report(todo, matches)
    assert text.startswith("2 artists have plays but no `origin`")
    assert "| 5 | Of Monsters \\| Men | US:5 | unknown | IS, musicbrainz via name (check) |" in text
    assert "| 1 | Semora | QM:1 | unknown | – |" in text
    assert text.index("Of Monsters") < text.index("Semora")


def test_no_artists_no_report():
    assert origin_pr.report([], {}) == ""


def test_changelog_row_and_section_go_on_top():
    out = origin_pr.add_changelog(CHANGELOG, 42, 3, 1, dt.date(2026, 12, 21))
    lines = out.splitlines()
    header = lines.index("| --- | --- | --- | --- |")
    assert lines[header + 1].startswith(
        "| 2026-12-21 | [#42](https://github.com/imam-db/spotify-elt/pull/42) "
        "| Seed: 3 artists without"
    )
    assert lines[header + 2].startswith("| 2026-12-18 | [#1]")
    assert out.index("## 2026-12-21: weekly origin suggestions") < out.index("## 2026-12-18: old")
    assert "1 got a suggested country" in out


def test_one_artist_is_singular():
    out = origin_pr.add_changelog(CHANGELOG, 7, 1, 0, dt.date(2026, 12, 21))
    assert "Seed: 1 artist without an origin" in out
