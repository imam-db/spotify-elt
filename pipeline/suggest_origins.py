"""List played artists whose origin the seed does not give yet (ADR 0011).

Reads the raw plays (data/raw/recently_played/*.jsonl) and the seed
(dbt_spotify/seeds/artist_origin.csv). Prints artists missing from the seed or
with an empty origin, most played first, with the ISRC prefixes seen and the
default the models would use (ID when an ISRC starts with ID, else unknown).

--musicbrainz also asks MusicBrainz for each artist's country (pipeline/musicbrainz.py),
by ISRC first and then by exact name, at one request a second.

--append adds the missing artists to the seed with an empty origin, for the
owner to fill in; with --musicbrainz, a found country goes into `note`, also for
rows already in the seed with an empty origin and an empty note. The script never
writes `origin` itself: an ISRC prefix names the registrant, often a distributor
abroad, not the artist, and MusicBrainz can be empty or wrong for smaller artists.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pipeline import musicbrainz, origin_pr

DEFAULT_RAW = Path("data/raw/recently_played")
DEFAULT_SEED = Path("dbt_spotify/seeds/artist_origin.csv")
FIELDS = ["artist_id", "artist_name", "origin", "note"]


@dataclass
class Artist:
    artist_id: str
    artist_name: str
    plays: int = 0
    last_played_at: str = ""
    prefixes: Counter = field(default_factory=Counter)
    isrcs: Counter = field(default_factory=Counter)

    @property
    def guess(self) -> str:
        return "ID" if "ID" in self.prefixes else "unknown"


def read_plays(raw_dir: Path) -> dict[str, Artist]:
    artists: dict[str, Artist] = {}
    for path in sorted(raw_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            play = json.loads(line)
            artist_id = play.get("artist_id")
            if not artist_id:
                continue
            a = artists.setdefault(artist_id, Artist(artist_id, play.get("artist_name") or ""))
            a.plays += 1
            played = play.get("played_at") or ""
            if played >= a.last_played_at:
                a.last_played_at = played
                a.artist_name = play.get("artist_name") or a.artist_name
            isrc = (play.get("isrc") or "").strip()
            a.prefixes[isrc[:2].upper() if len(isrc) >= 2 else "-"] += 1
            if len(isrc) == 12:
                a.isrcs[isrc.upper()] += 1
    return artists


def read_seed(seed: Path) -> list[dict]:
    if not seed.exists():
        return []
    with seed.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def suggestions(artists: dict[str, Artist], seed_rows: list[dict]) -> list[Artist]:
    """Artists without an origin in the seed, most played first."""
    decided = {r["artist_id"] for r in seed_rows if (r.get("origin") or "").strip()}
    todo = [a for a in artists.values() if a.artist_id not in decided]
    return sorted(todo, key=lambda a: (-a.plays, a.artist_name.casefold(), a.artist_id))


def find_countries(
    fetch: musicbrainz.Fetch, todo: list[Artist], log=print
) -> dict[str, musicbrainz.Match]:
    """MusicBrainz matches by artist id; artists with no sure match are left out."""
    found = {}
    for i, a in enumerate(todo, 1):
        isrcs = [code for code, _ in a.isrcs.most_common()]
        try:
            match = musicbrainz.lookup(fetch, a.artist_name, isrcs)
        except Exception as error:  # one failed lookup should not stop the list
            log(f"  musicbrainz failed for {a.artist_name}: {error}")
            continue
        if match:
            found[a.artist_id] = match
        log(f"  [{i}/{len(todo)}] {a.artist_name}: {match.country if match else '-'}")
    return found


def append(
    seed: Path,
    todo: list[Artist],
    seed_rows: list[dict],
    matches: dict[str, musicbrainz.Match] | None = None,
) -> int:
    """Add artists missing from the seed with an empty origin; keep existing rows.

    A MusicBrainz match goes into `note` of new rows and of existing rows whose
    origin and note are both empty. `origin` is never written."""
    matches = matches or {}
    present = {r["artist_id"] for r in seed_rows}
    new = [a for a in todo if a.artist_id not in present]
    rows = []
    for r in seed_rows:
        m = matches.get(r["artist_id"])
        if m and not (r.get("origin") or "").strip() and not (r.get("note") or "").strip():
            r = {**r, "note": m.note}
        rows.append(r)
    rows += [
        {
            "artist_id": a.artist_id,
            "artist_name": a.artist_name,
            "origin": "",
            "note": matches[a.artist_id].note if a.artist_id in matches else "",
        }
        for a in new
    ]
    seed.parent.mkdir(parents=True, exist_ok=True)
    # Keep the line ending the file already has: DuckDB cannot read a seed that mixes them.
    ending = "\r\n" if seed.exists() and b"\r\n" in seed.read_bytes() else "\n"
    with seed.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator=ending, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return len(new)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument("--append", action="store_true", help="add missing artists to the seed")
    parser.add_argument(
        "--musicbrainz", action="store_true", help="look up each artist's country on MusicBrainz"
    )
    parser.add_argument(
        "--report", type=Path, help="write the list as Markdown, for the weekly pull request"
    )
    args = parser.parse_args()

    seed_rows = read_seed(args.seed)
    todo = suggestions(read_plays(args.raw), seed_rows)
    matches = {}
    if args.musicbrainz and todo:
        print(f"Asking MusicBrainz about {len(todo)} artists, one request a second…")
        matches = find_countries(musicbrainz.http_fetch(), todo)
    for a in todo:
        prefixes = " ".join(f"{p}:{n}" for p, n in a.prefixes.most_common())
        mb = matches[a.artist_id].label if a.artist_id in matches else "-"
        cols = [f"{a.plays:5d}", f"{a.guess:<7}"] + ([f"{mb:<3}"] if args.musicbrainz else [])
        cols += [f"{prefixes:<16}", f"{a.artist_name}  ({a.artist_id})"]
        print("  ".join(cols))
    print(
        f"{len(todo)} artists without an origin"
        + (f", {len(matches)} found on MusicBrainz" if args.musicbrainz else "")
    )
    if args.append:
        print(f"{append(args.seed, todo, seed_rows, matches)} added to {args.seed}")
    if args.report:
        args.report.write_text(origin_pr.report(todo, matches), encoding="utf-8")
    # For .github/workflows/origins.yml, like pipeline.extract's `added`.
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"artists={len(todo)}\nfound={len(matches)}\n")


if __name__ == "__main__":
    main()
