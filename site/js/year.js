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
  renderOrigin(y, year, pages);
  renderAge(y, year);
}

// Local vs abroad (spec listening-angles). Hidden when the export has no `origin` yet.
function renderOrigin(y, year, pages) {
  const o = y.origin;
  if (!o) return;
  const g = o.groups;
  const n = (key) => g[key]?.plays ?? 0;
  $("origin-sec").hidden = false;
  const unknown = n("unknown") ? `, and ${plural(n("unknown"), "play")} from artists not placed yet` : "";
  $("origin-lead").innerHTML = `<em>${pct(g.local?.share ?? 0)}</em> of my plays in ${year} were Indonesian music. <b>${plural(
    n("abroad"),
    "play",
  )}</b> came from artists abroad${unknown}.`;
  $("origin-bar").innerHTML = originBar(g).replace('class="share"', 'class="share tall"');
  const months = o.monthly.map((m, i) => {
    const known = m.local + m.abroad + m.unknown;
    return {
      label: `${MONTH_NAMES[i]} ${year}`,
      tick: MONTH_NAMES[i],
      value: known ? Math.round((m.local / known) * 100) : 0,
      note: known ? `${m.local} of ${plural(known, "play")}` : "",
    };
  });
  barChart($("origin-months"), months, {
    caption: `Month: share of plays by Indonesian artists per month in ${year}`,
    valueLabel: "Indonesian share, %",
    format: (v) => `${v}% Indonesian`,
    width: 560,
  });
  const top = o.top_local_artists;
  $("local-artists").innerHTML = top.length ? rankTable("artist", top, { pages }) : `<p class="note">No Indonesian artists yet.</p>`;
}

// Time machine: how old the music was when played. Hidden without `time_machine`.
function renderAge(y, year) {
  const t = y.time_machine;
  if (!t || t.median_age_years === null || t.median_age_years === undefined) return;
  $("age-sec").hidden = false;
  const median = Math.round(t.median_age_years);
  $("age-big").innerHTML = `${median}<span> ${median === 1 ? "year" : "years"}</span>`;
  const reissue = t.reissue_share ? ` Remasters and reissues, counted from their own release, were <b>${pct(t.reissue_share)}</b>.` : "";
  $("age-lead").innerHTML = `is the median age of what I played in ${year}. <em>${pct(t.new_music_share ?? 0)}</em> came out within a year of the play.${reissue}`;
  const old = t.oldest_track;
  $("oldest").innerHTML = old
    ? `<a class="oldest" href="${spotifyUrl("track", old.id)}" target="_blank" rel="noopener">${cover({ name: old.name })}<span><span class="label" style="display:block">Oldest track played</span><span class="title" style="display:block">${esc(
        old.name,
      )}</span><span class="num">${esc(old.artist)} · ${old.release_year} · ${plural(old.plays, "play")}</span></span></a>`
    : "";
  const most = Math.max(1, ...t.decades.map((d) => d.plays));
  const decades = $("decades");
  decades.innerHTML = t.decades
    .map(
      (d) =>
        `<li class="${d.plays === most ? "most" : ""}"><span class="num">${d.decade}s</span><span class="track" aria-hidden="true"><span class="fill" style="display:block;width:${Math.max(
          (d.plays / most) * 100,
          1.5,
        ).toFixed(1)}%"></span></span><span class="v">${pct(d.share)}<span class="num">· ${fmtInt.format(d.plays)}</span></span></li>`,
    )
    .join("");
  $("decades-table").innerHTML = `<summary>Show as table</summary><table class="plain"><thead><tr><th scope="col">Decade</th><th scope="col">Plays</th><th scope="col">Share</th></tr></thead><tbody>${t.decades
    .map((d) => `<tr><td>${d.decade}s</td><td>${fmtInt.format(d.plays)}</td><td>${pct(d.share)}</td></tr>`)
    .join("")}</tbody></table>`;
  const months = t.monthly.map((m, i) => ({
    label: `${MONTH_NAMES[i]} ${year}`,
    tick: MONTH_NAMES[i],
    value: m.median_age_years,
    hollow: m.low_sample,
    note: m.dated_plays ? `${plural(m.dated_plays, "dated play")}${m.low_sample ? ", too few to trust" : ""}` : "",
  }));
  barChart($("age-months"), months, {
    caption: `Month: median age of the music played per month in ${year}, in years`,
    valueLabel: "Median age, years",
    format: (v) => `median ${plural(v, "year")}`,
  });
}

main().catch((error) => showError($("main"), error));
