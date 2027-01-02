// Overview: totals, period rankings, the latest weekly chart and the last plays.
"use strict";

const PERIODS = [
  ["7d", "7 days", "Last 7 days"],
  ["30d", "30 days", "Last 30 days"],
  ["90d", "90 days", "Last 90 days"],
  ["365d", "12 months", "Last 12 months"],
  ["all", "All time", "All time"],
];

function renderTotals(data) {
  const t = data.totals;
  const items = [
    ["Plays", t.plays],
    ["Minutes", Math.round(t.minutes)],
    ["Artists", t.artists],
    ["Tracks", t.tracks],
  ];
  $("totals").innerHTML = items.map(([k, v]) => `<div><dt>${k}</dt><dd>${fmtInt.format(v)}</dd></div>`).join("");
  $("as-of").textContent = `Updated hourly · last play ${fmtInstant(data.as_of)}`;
}

// The record, or the listening clock where it cannot be drawn: no WebGL2, or an export from
// before record.json (spec visual-style).
function renderFirst(record, data, pages) {
  if (record && renderRecord(record, pages)) return;
  $("sleeve").classList.add("no-record");
  document.querySelector("h1").textContent = "What I listen to";
  if (!data.hourly_plays?.length) return;
  $("instead").hidden = false;
  hourClock($("instead"), data.hourly_plays, { period: "all plays, WIB" });
}

function renderPeriod(data, pages, moves, period) {
  const [, , long] = PERIODS.find(([key]) => key === period);
  const ranks = data.periods[period];
  $("n-albums").textContent = long;
  $("n-tracks").textContent = long;
  $("albums").innerHTML = coverGrid(ranks.albums.slice(0, 5), { ranked: true, showArtist: true });
  renderAngles(data, period);
  const opts = { pages, moves: null, sparkWeeks: data.sparkline_weeks };
  $("artists").innerHTML = rankTable("artist", ranks.artists, { ...opts, moves: moves.artist });
  $("tracks").innerHTML = rankTable("track", ranks.tracks.slice(0, 10), { ...opts, moves: moves.track, sparkWeeks: null });
}

// Local share and music age for the period (spec listening-angles). Older exports have
// neither key, so the cards stay hidden until the data arrives.
function renderAngles(data, period) {
  const origin = data.origin?.[period];
  const age = data.age?.[period];
  if (!origin || !age) {
    $("angles").hidden = true;
    return;
  }
  $("angles").hidden = false;
  const local = origin.local ?? { plays: 0, share: 0 };
  $("local-lead").innerHTML = `<b>${pct(local.share)}</b> of plays were Indonesian music`;
  $("origin").innerHTML = originBar(origin);
  const median = age.median_age_years;
  $("age-lead").innerHTML =
    median === null || median === undefined
      ? "No release dates yet for this period"
      : `<b>${plural(Math.round(median), "year")}</b> is the median age of the music`;
  $("age").innerHTML = [
    ["New music, out within a year", age.new_music_share === null || age.new_music_share === undefined ? "–" : pct(age.new_music_share)],
    ["Plays with a release date", fmtInt.format(age.dated_plays ?? 0)],
  ]
    .map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`)
    .join("");
}

// All plays on one clock, whatever period is picked above. Hidden until the export has it.
function renderHours(data) {
  if (!data.hourly_plays?.length) return;
  const since = fmtDay(data.totals.first_day, { day: "numeric", month: "short", year: "numeric" });
  $("hours-sec").hidden = false;
  $("n-hours").textContent = `All plays since ${since}, WIB`;
  hourClock($("hours"), data.hourly_plays, { period: `all plays since ${since}, WIB` });
}

function renderTabs(onPick, current) {
  const box = $("tabs");
  box.innerHTML = PERIODS.map(
    ([key, label]) =>
      `<button type="button" role="tab" data-period="${key}" aria-selected="${key === current}" tabindex="${key === current ? 0 : -1}">${label}</button>`,
  ).join("");
  const buttons = [...box.querySelectorAll("button")];
  const pick = (button, focus) => {
    for (const b of buttons) {
      const on = b === button;
      b.setAttribute("aria-selected", on);
      b.tabIndex = on ? 0 : -1;
    }
    if (focus) button.focus();
    onPick(button.dataset.period);
  };
  box.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (button) pick(button, false);
  });
  // Arrow keys move between tabs, as in the ARIA tabs pattern.
  box.addEventListener("keydown", (e) => {
    const i = buttons.indexOf(document.activeElement);
    if (i < 0) return;
    const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: buttons.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    pick(buttons[(next + buttons.length) % buttons.length], true);
  });
}

function renderChart(chart, pages) {
  if (!chart) {
    $("chart-title").textContent = "No chart yet";
    return;
  }
  $("chart-title").textContent = weekTitle(chart);
  $("chart").innerHTML = chart.artists
    .slice(0, 5)
    .map(
      (a) =>
        `<li><span class="pos">${a.rank}</span><span class="who">${artistLink(a.id, a.name, pages)}</span>${movement(a)}<span class="num">${plural(a.plays, "play")}</span></li>`,
    )
    .join("");
}

function renderRecent(data, pages) {
  const today = localDay(data.as_of);
  $("recent").innerHTML = data.recent
    .slice(0, 6)
    .map((p) => {
      const when = localDay(p.played_at) === today ? fmtTime(p.played_at) : fmtDay(localDay(p.played_at), { day: "numeric", month: "short" });
      return `<li><span class="num when">${when}</span><span class="what">${spotifyLink("track", p.track_id, p.track)}<span class="sub">${artistLink(p.artist_id, p.artist, pages)}</span></span></li>`;
    })
    .join("");
  const { current, longest } = data.streaks;
  const parts = [];
  if (current) parts.push(`Current streak: ${plural(current.days, "day")}`);
  if (longest) parts.push(`longest: ${plural(longest.days, "day")}`);
  $("streak").textContent = parts.join(" · ");
}

async function main() {
  const [data, { pages }, record] = await Promise.all([
    getJSON("/data/overview.json"),
    artistPages(),
    getJSON("/data/record.json").catch(() => null),
  ]);
  if (!data.totals.plays) {
    $("empty").hidden = false;
    $("sleeve").classList.add("no-record");
    return;
  }
  renderTotals(data);
  renderFirst(record, data, pages);
  const moves = { artist: new Map(), track: new Map() };
  for (const a of data.chart?.artists ?? []) moves.artist.set(a.id, a);
  for (const t of data.chart?.tracks ?? []) moves.track.set(t.id, t);

  const params = new URLSearchParams(location.search);
  let period = params.get("period");
  if (!PERIODS.some(([key]) => key === period)) period = "7d";
  renderTabs((next) => {
    const url = new URL(location.href);
    if (next === "7d") url.searchParams.delete("period");
    else url.searchParams.set("period", next);
    history.replaceState(null, "", url);
    renderPeriod(data, pages, moves, next);
  }, period);
  renderPeriod(data, pages, moves, period);
  renderHours(data);
  renderChart(data.chart, pages);
  renderRecent(data, pages);
  $("content").hidden = false;
}

main().catch((error) => showError(document.querySelector("main"), error));
