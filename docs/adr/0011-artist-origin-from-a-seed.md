# 0011. Artist origin comes from a seed kept by hand; ISRC is only a default

- Status: Accepted
- Date: 2026-12-18

## Context

The [local vs abroad view](../specs/listening-angles.md) needs to know whether an artist is Indonesian. Spotify's API does not give an artist's country. Every track has an ISRC, whose first two letters name the country of the registrant. On the 115 plays of 2026-12-18 only 57% carry `ID`, yet most of the rest are Indonesian artists released through distributors abroad: `FR` for Anggun, Mahalini and Dewa 19, `DG` for Skastra, `AE` for Rio Clappy, and the distributor ranges `QM`, `QZ`, `QT`.

## Decision

`dbt_spotify/seeds/artist_origin.csv` maps a Spotify artist id to a country code, kept by the owner. A play takes its origin from the seed when the primary artist is there, else `ID` when the ISRC starts with `ID`, else `unknown`. A non-`ID` ISRC never means foreign. `pipeline/suggest_origins.py` lists the artists missing from the seed, most played first, but never fills in a country itself. The site always shows the unknown share.

## Options considered

- ISRC prefix alone: automatic, but wrong for a large part of Indonesian music, and the error points one way (it makes local music look smaller).
- MusicBrainz, which has an artist area for many artists: free and open, but coverage of Indonesian artists is patchy, it adds a rate-limited network call to the job, and names have to be matched across catalogues. It can later fill suggestions in `suggest_origins.py` without changing this decision.
- A language detector on track titles: guesses language, not origin, and fails on English-titled Indonesian songs.

## Consequences

- The numbers are as right as the seed. New artists start as `unknown` (or `ID` from ISRC) until the owner adds them; a dbt warning fires when unknown passes 10% of plays.
- The seed is public in the repo, which is fine: it holds artist ids and countries, nothing about the listener.
- One more file to keep up, a few lines a week at the current pace.
