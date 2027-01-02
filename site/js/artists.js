// Artist index: every artist with a page, by plays.
"use strict";

// A festival poster: three headliners, then ever smaller names. Each entry is where a size ends.
const SIZES = [3, 10, 30, Infinity];

async function main() {
  const { index } = await artistPages();
  const artists = index?.artists ?? [];
  $("count").textContent = `${plural(artists.length, "artist")} with five plays or more`;
  $("list").innerHTML = artists.length
    ? artists
        .map((a, i) => {
          const size = SIZES.findIndex((last) => i < last) + 1;
          const first = i > 0 && SIZES.includes(i); // each size starts on a line of its own
          return `${first ? '<li class="break" aria-hidden="true"></li>' : ""}<li class="size-${size}"><a href="/artist?id=${encodeURIComponent(a.id)}">${esc(a.name)}</a><span class="num">${fmtInt.format(a.plays)}<span class="vh"> plays</span></span></li>`;
        })
        .join("")
    : `<li>No artist has five plays yet.</li>`;
}

main().catch((error) => showError($("list"), error));
