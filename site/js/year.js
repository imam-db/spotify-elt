// Year in review: ?y=YYYY (the latest year when absent).
"use strict";

const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function hoursAndMinutes(minutes) {
  const h = Math.floor(minutes / 60);
  const m = Math.round(minutes % 60);
  return h ? `${plural(h, "hour")} ${plural(m, "minute")}` : plural(m, "minute");
}

async function main() {
  const { index, pages } = await artistPages();
  const years = index?.years ?? [];
  if (!years.length) {
    $("main").innerHTML = `<section class="section"><div class="empty">No plays yet.</div></section>`;
    return;
  }
  const asked = Number(new URLSearchParams(location.search).get("y"));
  const year = years.includes(asked) ? asked : years[0];
  const y = await getJSON(`/data/years/${year}.json`);

  document.title = `${year} in listening · vvizh.`;
  $("year").textContent = year;
  const first = fmtDay(localDay(y.first_played_at), { day: "numeric", month: "short" });
  const last = fmtDay(localDay(y.last_played_at), { day: "numeric", month: "short" });
  $("range").textContent = `Year in review · ${first} – ${last}`;
  $("summary").innerHTML = `<b>${plural(y.plays, "play")}</b> and <b>${hoursAndMinutes(y.minutes)}</b> of music across <b>${plural(
    y.artists,
    "artist",
  )}</b>. The busiest day was <em>${fmtDay(y.busiest_day.date, { day: "numeric", month: "long" })}</em>, with ${plural(y.busiest_day.plays, "play")}.`;
  $("pager").innerHTML = years.length > 1 ? years.map((v) => (v === year ? `<span>${v}</span>` : `<a href="/year?y=${v}">${v}</a>`)).join("") : "";

  const [artist] = y.top_artists;
  const [album] = y.top_albums;
  const [track] = y.top_tracks;
  const card = (label, href, name, meta, external) =>
    `<a href="${href}"${external ? ' target="_blank" rel="noopener"' : ""}><p class="label">${label}</p><p class="big">${esc(name)}</p><span class="num">${meta}</span></a>`;
  $("trio").innerHTML = [
    artist && card("Top artist", pages.has(artist.id) ? `/artist?id=${encodeURIComponent(artist.id)}` : spotifyUrl("artist", artist.id), artist.name, plural(artist.plays, "play"), !pages.has(artist.id)),
    album && card("Top album", spotifyUrl("album", album.id), album.name, `${esc(album.artist)} · ${plural(album.plays, "play")}`, true),
    track && card("Top track", spotifyUrl("track", track.id), track.name, `${esc(track.artist)} · ${plural(track.plays, "play")}`, true),
  ].join("");

  const hours = y.hourly_plays.map((n, h) => ({ label: `${String(h).padStart(2, "0")}:00`, tick: String(h).padStart(2, "0"), value: n }));
  barChart($("hours"), hours, { tickEvery: 3, caption: `Hour: plays by hour of day in ${year}, WIB` });
  const months = y.monthly.map((m, i) => ({ label: `${MONTH_NAMES[i]} ${year}`, tick: MONTH_NAMES[i], value: m.plays }));
  barChart($("months"), months, { caption: `Month: plays per month in ${year}` });
  const newArtists = y.monthly.reduce((sum, m) => sum + m.new_artists, 0);
  $("new").textContent = `${plural(newArtists, "new artist")} this year`;

  $("h-artists").textContent = `Top artists of ${year}`;
  $("h-albums").textContent = `Top albums of ${year}`;
  $("artists").innerHTML = rankTable("artist", y.top_artists, { pages });
  $("albums").innerHTML = coverGrid(y.top_albums.slice(0, 6), { showArtist: true });
}

main().catch((error) => showError($("main"), error));
