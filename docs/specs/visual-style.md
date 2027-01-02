# Visual style

Status: look approved by the owner on 2 January 2027 ([ADR 0014](../adr/0014-a-lit-record-as-the-site-look.md)). On the branch `feat/record-home`, stage 1 (version A below) is approved and stage 2 is built and waits for the owner's verdict. Not tested on a phone yet. Nothing on the live site has changed.

## Aim

Give listening.vvizh.com a look of its own, led by one picture that only this data can draw. From vvizh.com it keeps the name and the link back.

The site so far is tidy but reads like any music statistics page: the first screen is a title and four numbers, every section has the same weight, and black with neon green sits close to Spotify's own look.

## The idea

The listening history is a vinyl record, seen from above on a yellow page.

- The record is a 24-hour dial with midnight at the top. One band is one day, the newest on the outside. One raised dot is one play.
- Amber is an Indonesian artist, pale blue an artist from abroad, a hollow ring one whose origin is not known.
- A lamp low over the edge lights one hour. The label in the middle names that hour and its number of songs.
- On opening, the lamp goes round once and the dots are pressed in as it passes. It then rests on the hour of the last play.
- The lamp follows the pointer, and a dot answers with its song. "Play the day" turns the record into a music box: 24 hours in 26 seconds.

## Attempts

| Attempt | File | Verdict | On the phone |
| --- | --- | --- | --- |
| 1. Lit vinyl record on yellow, 2027-01-02 | `tools/style-sample.html` | Approved 2027-01-02: "Ya, ini gayanya" | Not tested yet |

After the first build the owner asked for changes to the dots, colours, type and layout, and chose between three versions on 2 January 2027:

| Version | Dots | Colour and type | Layout | Verdict |
| --- | --- | --- | --- | --- |
| A | Round | Yellow, wide Archivo, title on one line | Record at nearly full width, legend and player in the corners | Chosen |
| B | Slim notches | Pale blue, condensed Archivo | Record left, text right | Not chosen; its notches are used on phones |
| C | Short segments | Brick red, serif title | Text left, record right | Not chosen |

## Technical limits

- The sample uses made-up plays. It never reads `site/data`.
- One HTML file, WebGL2, no library. It stops drawing when nothing moves, and lowers its sharpness below 45 frames a second.
- With `prefers-reduced-motion` the finished record shows at once.
- `data/record.json` holds every play of the last 30 days as `"day minute track"`: days since `first_day`, minutes since local midnight, and the position in `tracks`. Each track carries its name, artist and origin.
- The record shows as many days as stay readable: about 25 on a laptop, 10 on a phone, never fewer than 10. The text and the counts follow.
- Songs in a row are about four minutes apart. From 900 px wide the dial has room for a round dot per song, all of one size within a ring unless the next song follows sooner. Below that each song is a slim notch across its ring, so the gap between two songs stays visible.
- On a laptop the record is taller than the screen, so the song is named on a card beside its dot as well as next to the buttons.
- A dot on a phone is too small to hit exactly. A tap takes the nearest song, and two buttons walk to the song before and after.
- The canvas stops at 2,000 px, and gets less sharp by itself when a device cannot keep up.
- Without WebGL2, or before the first export with `record.json`, the listening clock takes the record's place.

## Stages

Each stage is judged before the next starts. All of them stay on a branch until stage 3 is approved, then go live together.

1. **Home, first screen** (approved on 2 January 2027: "Pas, lanjut tahap 2"). Export `data/record.json`: the plays of the last 30 days with their time, track, artist and origin. Draw the record from it. On a phone, a tap picks the nearest play and the gaps between songs in a row stay visible. Without WebGL2, show the listening clock (#47).
2. **Home, the rest** (built, waiting for the verdict). The page follows the object: a yellow sleeve, a pale blue label with what was played in the chosen period, and black vinyl with the weekly chart and the last songs. The four totals became one sentence. Origin colours always sit on black, as on the record. An album without artwork is drawn as a record with its rank on the label; artwork, once the catalog has it, is shown whole (ADR 0007). The listening clock left the home page, since the record shows the same hours, and stays only as the fallback. Shared rules are in `site/theme.css`, switched on with `<body class="vinyl">`.
3. **The other pages.** Charts, artists, artist, year (which keeps the listening clock), pipeline and 404.
4. **Around it.** Link preview picture, and new screenshots for the card on vvizh.com.

To make: the black Spotify logo, a fallback picture of the record for link previews, and the Archivo font files served from the site itself.

## Done when

- [x] The owner approves the look.
- [ ] It runs smoothly on the owner's phone.
- [x] An ADR records the choice.
- [ ] Stages 1 to 4 are done.
