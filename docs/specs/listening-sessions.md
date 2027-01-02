# Listening sessions

Status: the owner wants changes to the first sample; three versions are built, waiting for a choice. Nothing of this is in the pipeline or on the site.

## Aim

Show how the owner listens, not only how much: how long one sitting lasts, when the longest one was, and which songs it held. The other charts count plays per day or hour; none of them knows which songs belong together.

For the pipeline it adds sessionization: turning a stream of events into sessions with window functions, modelled and tested in dbt.

## What a session is

Plays in a row belong to one session. A gap of 30 minutes or more without music starts a new one.

The gap runs from the end of one song to the start of the next. Before the model is written, check whether `played_at` marks the start or the end of a play, since the two readings differ by the length of a song.

The limit was tried on the real data of 2 January 2027 (657 plays), by a script that prints counts only and takes four minutes for every song:

| Gap | Sessions | Median length | Longest | Sessions of one song |
| --- | --- | --- | --- | --- |
| 15 min | 47 | 43 min | 213 min | 11 |
| 20 min | 41 | 61 min | 213 min | 6 |
| **30 min** | **37** | **82 min** | **213 min** | **4** |
| 45 min | 36 | 89 min | 213 min | 3 |
| 60 min | 34 | 96 min | 265 min | 1 |

Between 30 and 45 minutes the result hardly changes, so 30 is a safe choice. No session passes midnight yet, but the model must allow it: a session belongs to the day on which it starts.

## The idea

A session is a strip of cassette tape, in the look of [the record](visual-style.md).

- On yellow: a cassette with a pale-blue label that names the day, the times and the number of songs. Its tape is pulled out over the page. One coloured piece is one song: amber Indonesian, pale blue abroad, hollow not yet known. Silence stays bare tape.
- The two reels hold all listening of the period: what was played before this session is on the right reel, the rest on the left.
- On black: every session as a tape from its first song, the longest on top, with a line at the median. Here length can be compared exactly.
- Choosing a row rewinds the cassette and loads that session.

On the cassette a longer session gives a longer tape, but not in exact proportion: a session of 20 minutes would otherwise be a stub that nobody can read. The times under the tape show the real scale.

## Attempts

| Attempt | File | Verdict | On the phone |
| --- | --- | --- | --- |
| 1. Cassette with pulled-out tape, 2027-01-02 | `tools/sessions-sample.html` | 2027-01-02: "Ada yang diubah" (cassette and tape, the list, the movement, text and layout), asked for several versions | Not tried |
| 2. Three versions, 2027-01-02 | `tools/sessions/{a,b,c}.html` | Not judged yet | Not tried yet |

The three versions share the made-up data and the cassette (`kit.js`, `kit.css`):

| Version | Form | What it shows best | Movement |
| --- | --- | --- | --- |
| A | All sessions on one tape that winds down the page, newest first; a white piece is a break | All listening at once, song by song | A roll lays the tape down as the reader scrolls |
| B | A pile of cassettes, one for each session, the longest at the bottom | How long a session lasts, and the median | Tapes drop onto the pile; the chosen one sticks out |
| C | A deck that plays one session, and a table of days by hours | At what hour sessions start and end | The cassette drops in and plays, with working keys |

Weak points: in A a long session runs over several rows, so lengths are hard to compare. In B the shortest tapes have no room for a date on a phone. In C a phone shows the shares of each origin in a session instead of its songs.

## Technical limits

- The sample uses made-up plays. It never reads `site/data`.
- One HTML file, WebGL2, no library. It stops drawing when nothing moves, and lowers its sharpness below 45 frames a second.
- With `prefers-reduced-motion` the finished tape shows at once.

## After approval

1. dbt: `int_sessions` from `int_plays` with `lag` and a running sum; a mart with one row per session; a unit test for the gap, for a session of one song and for one that passes midnight.
2. Export: sessions in a JSON file for the site.
3. Site: where it goes (own page or a part of the overview) is still to be decided.

## Done when

- [ ] The owner approves the look
- [ ] The meaning of `played_at` is checked and written down here
- [ ] The model and its tests are built
- [ ] The site shows it with real data, and it is smooth on the owner's phone
