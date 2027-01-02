// Artist page: ?id=<Spotify artist id>.
"use strict";

const ID = /^[0-9A-Za-z]{1,64}$/;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

async function main() {
  const id = new URLSearchParams(location.search).get("id") ?? "";
  if (!ID.test(id)) throw new Error("no artist id");
  const a = await getJSON(`/data/artists/${id}.json`);

  document.title = `${a.name} · vvizh.`;
  $("name").textContent = a.name;
  $("name").style.setProperty("--word", Math.max(...a.name.split(/\s+/).map((w) => w.length)));
  $("rank").textContent = `#${a.rank} artist of all time`;
  $("open").href = spotifyUrl("artist", a.id);
  $("dates").textContent = `First played ${fmtInstant(a.first_played_at)}, last played ${fmtInstant(a.last_played_at)}`;
  const stats = [
    ["Plays", fmtInt.format(a.plays)],
    ["Minutes", a.minutes.toLocaleString("en-GB", { maximumFractionDigits: 1 })],
    ["Tracks", fmtInt.format(a.tracks)],
    ["Albums", fmtInt.format(a.albums)],
    ["Best weekly rank", a.best_chart_rank ? `#${a.best_chart_rank}` : "–"],
    ["Weeks on chart", fmtInt.format(a.weeks_on_chart)],
  ];
  $("stats").innerHTML = stats.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
  $("peak").textContent = `Peak week: ${a.peak_week.week}, ${plural(a.peak_week.plays, "play")}`;

  const points = a.monthly.map((m) => {
    const [y, mo] = m.month.split("-").map(Number);
    return { label: `${MONTHS[mo - 1]} ${y}`, tick: a.monthly.length <= 12 ? MONTHS[mo - 1] : mo === 1 ? String(y) : "", value: m.plays };
  });
  barChart($("monthly"), points, { caption: `Month: plays of ${a.name} per month` });

  $("tracks").innerHTML = rankTable("track", a.top_tracks.map((t, i) => ({ ...t, rank: i + 1 })), { noArtist: true });
  $("albums").innerHTML = coverGrid(a.top_albums);
}

main().catch((error) => {
  document.title = "Artist not found · vvizh.";
  $("main").innerHTML = `<section class="wrap hero lost"><div><h1 class="title">Artist not found</h1><p class="lede">Only artists with five plays or more have a page.</p><p class="pager"><a href="/artists">See all artists</a></p></div><div class="disc" aria-hidden="true"></div></section>`;
  console.error(error);
});
