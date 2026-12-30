"""Text for the weekly origin pull request (spec weekly-origin-suggestions).

report(): the Markdown body of the pull request, from the list suggest_origins makes.
add_changelog(): the CHANGELOG row and section for that pull request, once it has a number.

    python -m pipeline.origin_pr changelog --pr 42 --artists 3 --found 2
"""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

REPO_URL = "https://github.com/imam-db/spotify-elt"
ADR = "[ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md)"
TABLE_HEADER = "| --- | --- | --- | --- |\n"


def report(todo, matches: dict) -> str:
    """Pull request body: one row per artist without an origin, most played first."""
    if not todo:
        return ""
    lines = [
        f"{len(todo)} artists have plays but no `origin` in "
        "`dbt_spotify/seeds/artist_origin.csv`; until they get one, plays without an ID ISRC "
        'show as "Not yet known" on the site.',
        "",
        "| Plays | Artist | ISRC prefixes | Default | Suggestion |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for a in todo:
        prefixes = " ".join(f"{p}:{n}" for p, n in a.prefixes.most_common())
        m = matches.get(a.artist_id)
        mb = (
            "–"
            if m is None
            else f"{m.country}, {m.source} via {m.via}" + (" (check)" if m.via == "name" else "")
        )
        name = a.artist_name.replace("|", "\\|")
        lines.append(f"| {a.plays} | {name} | {prefixes} | {a.guess} | {mb} |")
    lines += [
        "",
        "To finish (ADR 0011: the owner decides every origin):",
        "",
        "1. Fill `origin` for each new row with a country code. A suggestion is in `note`:",
        "   by Spotify ID is exact; one matched by name only can be another artist with the",
        "   same name.",
        "2. Push to this branch; CI runs then (it does not start on a pull request the bot opens).",
        '3. Merge. An empty `origin` is allowed and means "not decided yet".',
    ]
    return "\n".join(lines) + "\n"


def add_changelog(text: str, pr: int, artists: int, found: int, today: dt.date) -> str:
    """Add the pull request's row under the table header and its section above the first one."""
    link = f"[#{pr}]({REPO_URL}/pull/{pr})"
    noun = "artist" if artists == 1 else "artists"
    row = (
        f"| {today.isoformat()} | {link} | Seed: {artists} {noun} without an origin from the "
        f"weekly job, {found} with a suggested country | {ADR} |\n"
    )
    section = (
        f"## {today.isoformat()}: weekly origin suggestions ({link})\n\n"
        "### Changed\n"
        f"- `dbt_spotify/seeds/artist_origin.csv`: `.github/workflows/origins.yml` found {artists} "
        f"{noun} with plays and no origin and added the new ones; {found} got a suggested "
        "country in `note`. `origin` is filled by the owner before merging.\n\n"
    )
    if TABLE_HEADER not in text or "\n## " not in text:
        raise ValueError("CHANGELOG has no table header or no section")
    text = text.replace(TABLE_HEADER, TABLE_HEADER + row, 1)
    first = text.index("\n## ") + 1
    return text[:first] + section + text[first:]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    log = sub.add_parser("changelog", help="add the pull request to CHANGELOG.md")
    log.add_argument("--pr", type=int, required=True)
    log.add_argument("--artists", type=int, required=True)
    log.add_argument("--found", type=int, required=True)
    log.add_argument("--file", type=Path, default=Path("CHANGELOG.md"))
    args = parser.parse_args()

    text = args.file.read_text(encoding="utf-8")
    today = dt.datetime.now(dt.UTC).date()
    args.file.write_text(
        add_changelog(text, args.pr, args.artists, args.found, today), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
