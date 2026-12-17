// Artist index: every artist with a page, by plays.
"use strict";

async function main() {
  const { index } = await artistPages();
  const artists = index?.artists ?? [];
  $("count").textContent = `${plural(artists.length, "artist")} with five plays or more`;
  $("list").innerHTML = artists.length
    ? artists
        .map(
          (a, i) =>
            `<li><span><span class="num" style="margin-right: 12px">${String(i + 1).padStart(2, "0")}</span><a href="/artist?id=${encodeURIComponent(a.id)}">${esc(a.name)}</a></span><span class="num">${fmtInt.format(a.plays)}</span></li>`,
        )
        .join("")
    : `<li>No artist has five plays yet.</li>`;
}

main().catch((error) => showError($("list"), error));
