"""List played artists whose origin the seed does not give yet (ADR 0011).

Reads the raw plays (data/raw/recently_played/*.jsonl) and the seed
(dbt_spotify/seeds/artist_origin.csv). Prints artists missing from the seed or
with an empty origin, most played first, with the ISRC prefixes seen and the
default the models would use (ID when an ISRC starts with ID, else unknown).

--append adds the missing artists to the seed with an empty origin, for the
owner to fill in. The script never writes a country itself: an ISRC prefix
names the registrant, often a distributor abroad, not the artist.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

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


def append(seed: Path, todo: list[Artist], seed_rows: list[dict]) -> int:
    """Add artists missing from the seed with an empty origin; keep existing rows."""
    present = {r["artist_id"] for r in seed_rows}
    new = [a for a in todo if a.artist_id not in present]
    rows = seed_rows + [
        {"artist_id": a.artist_id, "artist_name": a.artist_name, "origin": "", "note": ""}
        for a in new
    ]
    seed.parent.mkdir(parents=True, exist_ok=True)
    with seed.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return len(new)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument("--append", action="store_true", help="add missing artists to the seed")
    args = parser.parse_args()

    seed_rows = read_seed(args.seed)
    todo = suggestions(read_plays(args.raw), seed_rows)
    for a in todo:
        prefixes = " ".join(f"{p}:{n}" for p, n in a.prefixes.most_common())
        print(f"{a.plays:5d}  {a.guess:<7}  {prefixes:<16}  {a.artist_name}  ({a.artist_id})")
    print(f"{len(todo)} artists without an origin")
    if args.append:
        print(f"{append(args.seed, todo, seed_rows)} added to {args.seed}")


if __name__ == "__main__":
    main()
