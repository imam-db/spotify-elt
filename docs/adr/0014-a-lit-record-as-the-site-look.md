# 0014. The site gets its own look: a lit vinyl record on yellow

- Status: Accepted
- Date: 2027-01-02

## Context

The site was built to mock-ups in the spirit of Last.fm profiles and vvizh.com: near-black, neon green, a serif for titles ([spec](../specs/listening-stats.md)). It is tidy, but its first screen is a title and four numbers, every section carries the same weight, and black with green sits close to Spotify's own look. Nothing on it could only belong to this data.

## Decision

listening.vvizh.com gets a look of its own, set by the sample in `tools/style-sample.html`, which the owner approved on 2 January 2027:

- The home page opens with the listening history as a vinyl record on a 24-hour dial: one band per day, one dot per play, the colour showing where the artist is from.
- A yellow page, near-black ink, pale blue as the second colour, and one typeface (Archivo) in heavy and normal weights.
- Rankings, charts and tables stay, below the record and in the same palette.
- From vvizh.com it keeps the name in the header and the link back.

The change goes out in stages, each judged by the owner before the next ([visual style](../specs/visual-style.md)).

## Options considered

- Keep following vvizh.com: no work and one family of pages, but the portfolio is the frame and each project in it has its own look already.
- Keep the look and only add the listening clock (#47): a good chart, but a sum per hour hides the single plays and the days.

## Consequences

- Every page has to move over. Until the last one has, the new pages stay off the live site, so visitors never see two looks.
- The site needs a new export with single plays by time and the origin of their artist.
- The record needs WebGL2. Browsers without it get the listening clock instead, which holds the same hours.
- Spotify's guidelines ([0007](0007-listening-subdomain-and-spotify-attribution.md)) still hold: the logo turns black on yellow, covers stay whole, and names keep linking to Spotify.
- The preview picture and the card on vvizh.com need new screenshots at the end.
- How smoothly it runs on a phone is not known yet. If it is too slow, it gets lighter without changing the look.
