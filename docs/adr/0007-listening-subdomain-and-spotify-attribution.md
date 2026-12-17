# 0007. Dashboard moves to listening.vvizh.com and follows Spotify's design guidelines

- Status: Accepted
- Date: 2026-12-17

## Context

ADR 0006 put the dashboard at `spotify.vvizh.com`, with a "vvizh. / spotify" crumb. Spotify's [design and branding guidelines](https://developer.spotify.com/documentation/design) for apps that use its Web API say:

- Spotify's trademarks must not be part of the name of a website, product or service, and the Spotify brand must not be paired with another brand. Saying that something is *for* Spotify is allowed.
- Any Spotify metadata on screen (artist and track names) must carry the full Spotify logo, and must link back to Spotify. A link that opens Spotify is labelled "Open Spotify", "Play on Spotify" or "Listen on Spotify".
- The green logo is only for black or white backgrounds; on other backgrounds the monochrome logo is used. It is at least 70 px wide on screen, with a clear zone of half the icon's height.

The page showed artist and track names with no logo and no links, and its host name used the trademark.

## Decision

- **Host.** The dashboard is served at `listening.vvizh.com`. `spotify.vvizh.com` stays attached to the same Worker only to answer `301` to the same path on the new host, so links already shared keep working. The redirect is `site/_worker.js`, which runs before the static files (`run_worker_first`) and is kept out of the public files by `site/.assetsignore`. Keeping it in `site/` means the existing Workers Builds watch path (`site/**`) covers it.
- **Naming.** The page title and crumb say "What I listen to" and "vvizh. / listening". The text still says the data comes from Spotify, which describes the source and does not name the site.
- **Attribution.** The header shows "Listening data from" and Spotify's official full logo, white RGB version, from the guidelines' download (`site/spotify-logo-white.svg`, unmodified), 24 px high (about 88 px wide), with 12 px of space around it, and an "Open Spotify" link.
- **Links.** The export carries Spotify IDs (`id` on artists and tracks, `artist_id` on tracks). Every artist and track name in the tables links to `open.spotify.com`, and each row of the top-artists chart opens that artist.

## Options considered

- **Keep `spotify.vvizh.com`.** Simplest, but it puts the trademark in the site's name, which the guidelines rule out.
- **Redirect with a Cloudflare redirect rule instead of a Worker.** No code, but the rule would live only in the dashboard, outside the repo. The Worker is fourteen lines and versioned with the site.
- **Detach `spotify.vvizh.com` entirely.** Breaks links already shared (the vvizh card, the README, link previews).
- **Restyle the page in Spotify's look.** The guidelines ask partners not to look like Spotify; the page keeps its vvizh palette, whose greens differ from Spotify Green.

## Consequences

- Every request now runs the small Worker before the static files. That counts against the Workers free-tier request quota, which this page is far below.
- The vvizh card and the README link to `listening.vvizh.com`.
- The repo is still called `spotify-elt`, and the Spotify developer app's name is set in Spotify's dashboard; neither is covered by this change.
- If Spotify's guidelines change, this ADR is the place to start.
