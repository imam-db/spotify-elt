# Listening sessions

Status: done. Version A, chosen by the owner, is live at [listening.vvizh.com/sessions](https://listening.vvizh.com/sessions) since 2027-01-02 (#51) and runs smoothly on the owner's phone.

## Aim

Show how the owner listens, not only how much: how long one sitting lasts, when the longest one was, and which songs it held. The other charts count plays per day or hour; none of them knows which songs belong together.

For the pipeline it adds sessionization: turning a stream of events into sessions with window functions, modelled and tested in dbt.

## What a session is

Plays in a row belong to one session. A gap of 30 minutes or more without music starts a new one.

The gap runs from the end of one song to the start of the next. Spotify does not say whether `played_at` marks the start or the end of a play, so this was measured on the real data. Of 610 pairs of plays less than 15 minutes apart, the time between them equals the length of the second song (to 3 seconds) in 515, and the length of the first in only 21. So **`played_at` is the end of a play**, and its start is that time minus the time listened. A skipped song would then start before the song in front of it had ended; its start moves up to that end.

The limit was tried on the real data of 2 January 2027 (657 plays), by a script that prints counts only and takes four minutes for every song:

| Gap | Sessions | Median length | Longest | Sessions of one song |
| --- | --- | --- | --- | --- |
| 15 min | 47 | 43 min | 213 min | 11 |
| 20 min | 41 | 61 min | 213 min | 6 |
| **30 min** | **37** | **82 min** | **213 min** | **4** |
| 45 min | 36 | 89 min | 213 min | 3 |
| 60 min | 34 | 96 min | 265 min | 1 |

Between 30 and 45 minutes the result hardly changes, so 30 is a safe choice. The finished model, with the real length of every song, gives 36 sessions from the same plays: median 88 minutes, longest 212, three of one song. No session passes midnight yet, but the model must allow it: a session belongs to the day on which it starts.

## The idea

The owner chose version A of the samples: all sessions of the last 30 days on one tape, in the look of [the record](visual-style.md).

- On yellow: a cassette with a pale-blue label that gives the hours, the days and the number of songs. Its tape runs down the whole page, from the last song back in time.
- One coloured piece is one song, as long on the tape as it was played: amber Indonesian, pale blue abroad, hollow not yet known. Silence inside a session stays bare tape, and a white piece of leader tape marks the break between two sessions.
- A roll lays the tape down as the reader scrolls. The reel in the cassette empties as the tape runs out.
- Day and length stand above the sessions that have room for them, and the longest one is named.
- A song answers to the pointer, or to a tap, with its links to Spotify. The rest of the tape dims, so its session stands out.

## Attempts

| Attempt | File | Verdict | On the phone |
| --- | --- | --- | --- |
| 1. Cassette with pulled-out tape, 2027-01-02 | `tools/sessions-sample.html` | 2027-01-02: "Ada yang diubah" (cassette and tape, the list, the movement, text and layout), asked for several versions | Not tried |
| 2. Three versions, 2027-01-02 | `tools/sessions/{a,b,c}.html` | 2027-01-02: "Versi A" | Not tried |
| 3. Version A as a page of the site, 2027-01-02 | `site/sessions.html` | 2027-01-02: "Lancar dan pas" | Smooth |

The three versions share the made-up data and the cassette (`kit.js`, `kit.css`):

| Version | Form | What it shows best | Movement |
| --- | --- | --- | --- |
| A | All sessions on one tape that winds down the page, newest first; a white piece is a break | All listening at once, song by song | A roll lays the tape down as the reader scrolls |
| B | A pile of cassettes, one for each session, the longest at the bottom | How long a session lasts, and the median | Tapes drop onto the pile; the chosen one sticks out |
| C | A deck that plays one session, and a table of days by hours | At what hour sessions start and end | The cassette drops in and plays, with working keys |

Weak points: in A a long session runs over several rows, so lengths are hard to compare. In B the shortest tapes have no room for a date on a phone. In C a phone shows the shares of each origin in a session instead of its songs.

## How it is built

- **dbt**: `int_session_plays` gives every play its session, with `lag` and a running sum; `listening_sessions` has one row per session. The limit is the var `session_gap_minutes`, so changing it later is one line and a rebuild; that is why it has no ADR. Two unit tests cover the gap of just under and exactly 30 minutes, a skipped song, sessions of one song and sessions past midnight. Two data tests check that every play is in exactly one session and that sessions are never closer together than the limit.
- **Export**: `sessions.json` holds the sessions of the last 30 days and their plays, packed like `record.json`.
- **Site**: a page of its own, `/sessions`, second in the menu. WebGL2 without a library. It draws only while something moves and lowers its sharpness below 45 frames a second.
- Without WebGL2 the table of all sessions opens instead; it is there for every reader under "Show as table".
- With `prefers-reduced-motion` the finished tape shows at once.
- Until the first hourly run after the release has written `sessions.json`, the page says that it fills itself in.

## Done when

- [x] The owner chooses the look (version A)
- [x] The meaning of `played_at` is checked and written down here
- [x] The model and its tests are built
- [x] The site shows it with real data, and it is smooth on the owner's phone
