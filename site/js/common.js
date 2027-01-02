// Shared helpers for every page. The pages read the JSON files that
// pipeline/export_stats.py writes (spec listening-stats). Plain JavaScript and SVG:
// no framework and no build step.
"use strict";

const SVG = "http://www.w3.org/2000/svg";
const TZ = "Asia/Jakarta";
const fmtInt = new Intl.NumberFormat("en-GB");
const $ = (id) => document.getElementById(id);

function esc(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

function svgEl(name, attrs = {}, parent) {
  const node = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

async function getJSON(path) {
  const res = await fetch(path, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`);
  return res.json();
}

// Local calendar dates arrive as YYYY-MM-DD; format them without shifting time zones.
function fmtDay(iso, opts = { day: "numeric", month: "short", year: "numeric" }) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { ...opts, timeZone: "UTC" });
}

function fmtTime(iso) {
  return new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: TZ });
}

function fmtInstant(iso) {
  const day = new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: TZ });
  return `${day}, ${fmtTime(iso)} WIB`;
}

function localDay(iso) {
  return new Date(iso).toLocaleDateString("en-CA", { timeZone: TZ });
}

function plural(n, word) {
  return `${fmtInt.format(n)} ${word}${n === 1 ? "" : "s"}`;
}

function weekTitle(chart) {
  const week = Number(chart.week.split("-W")[1]);
  const start = fmtDay(chart.week_start, { day: "numeric", month: "short" });
  const end = fmtDay(chart.week_end, { day: "numeric", month: "short", year: "numeric" });
  return `Week ${week} · ${start} – ${end}`;
}

// Spotify's design guidelines: names from Spotify link back to Spotify (ADR 0007).
const spotifyUrl = (kind, id) => `https://open.spotify.com/${kind}/${encodeURIComponent(id)}`;
const spotifyLink = (kind, id, text) =>
  id ? `<a href="${spotifyUrl(kind, id)}" target="_blank" rel="noopener">${esc(text)}</a>` : esc(text);

// Artists with a page of their own link there; the page links on to Spotify.
function artistLink(id, name, pages) {
  if (id && pages?.has(id)) return `<a href="/artist?id=${encodeURIComponent(id)}">${esc(name)}</a>`;
  return spotifyLink("artist", id, name);
}

function itemLink(kind, row, pages) {
  if (kind === "artist") return artistLink(row.id, row.name, pages);
  return spotifyLink(kind, row.id, row.name);
}

// Album art comes from the track catalog (spec phase 1). Until then, styles.css draws the
// album as a record with its rank on the label.
function cover(item) {
  if (item.image) return `<img class="cover" src="${esc(item.image)}" alt="" width="300" height="300" loading="lazy">`;
  return `<span class="cover" aria-hidden="true"></span>`;
}

const MOVES = { up: "▲", down: "▼", same: "=", new: "NEW", "re-entry": "RE" };
function movement(entry) {
  if (!entry) return "";
  const m = entry.movement;
  let text = MOVES[m] ?? "";
  let label = m === "re-entry" ? "Re-entry" : m === "new" ? "New this week" : m;
  if ((m === "up" || m === "down") && entry.previous_rank) {
    const diff = Math.abs(entry.previous_rank - entry.rank);
    text += ` ${diff}`;
    label = `${m === "up" ? "Up" : "Down"} ${diff} from #${entry.previous_rank}`;
  } else if (m === "same") {
    label = "Same as last week";
  }
  return `<span class="mvt ${esc(m)}" title="${esc(label)}"><span aria-hidden="true">${esc(text)}</span><span class="vh">${esc(label)}</span></span>`;
}

// A small line of weekly plays, oldest first; the last week gets a dot.
function sparkline(values, label) {
  const w = 72;
  const h = 22;
  const max = Math.max(1, ...values);
  const step = values.length > 1 ? w / (values.length - 1) : 0;
  const pts = values.map((v, i) => [i * step, h - 2 - (v / max) * (h - 4)]);
  const line = pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const [lx, ly] = pts[pts.length - 1];
  return `<svg class="spark" width="${w}" height="${h}" viewBox="-3 -1 ${w + 6} ${h + 2}" role="img" aria-label="${esc(label)}"><polyline points="${line}" fill="none" stroke-width="2" stroke-linejoin="round"></polyline><circle cx="${lx}" cy="${ly}" r="2.5"></circle></svg>`;
}

// One ranking table for artists, albums or tracks.
// opts: {pages, moves: Map(id -> chart entry), sparkWeeks, rankKey}
function rankTable(kind, rows, opts = {}) {
  const noun = { artist: "Artist", album: "Album", track: "Track" }[kind];
  const withMove = Boolean(opts.moves);
  const withSpark = Boolean(opts.sparkWeeks);
  const head = [
    `<th scope="col" class="w-rank">#</th>`,
    withMove ? `<th scope="col" class="w-mv">${esc(opts.moveLabel ?? "Week")}</th>` : "",
    `<th scope="col">${noun}</th>`,
    `<th scope="col" class="w-pl r">Plays</th>`,
    opts.chartCols ? `<th scope="col" class="w-pl c-ch r">Peak</th><th scope="col" class="w-pl c-ch r">Weeks</th>` : "",
    withSpark ? `<th scope="col" class="w-sp r">${opts.sparkWeeks.length} wk</th>` : "",
  ].join("");
  const body = rows
    .map((row) => {
      const sub = kind === "artist" || opts.noArtist ? "" : `<span class="sub">${artistLink(row.artist_id, row.artist, opts.pages)}</span>`;
      // On a phone the two chart columns become a line under the name.
      const peak = opts.chartCols ? `<span class="sub small-only">Peak #${row.peak_rank}, ${plural(row.weeks_on_chart, "week")}</span>` : "";
      const spark = withSpark
        ? `<td class="c-sp">${sparkline(row.spark ?? [], `${row.name}: plays per week over ${opts.sparkWeeks.length} weeks`)}</td>`
        : "";
      return `<tr><td class="num">${String(row.rank).padStart(2, "0")}</td>${
        withMove ? `<td>${movement(opts.moves.get(row.id))}</td>` : ""
      }<th scope="row">${itemLink(kind, row, opts.pages)}${sub}${peak}</th><td class="num plays r">${fmtInt.format(row.plays)}</td>${
        opts.chartCols ? `<td class="num c-ch r">#${row.peak_rank}</td><td class="num c-ch r">${row.weeks_on_chart}</td>` : ""
      }${spark}</tr>`;
    })
    .join("");
  return `<table class="rk"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

function coverGrid(rows, opts = {}) {
  return rows
    .map((row) => {
      const meta = [opts.showArtist ? esc(row.artist) : "", plural(row.plays, "play")].filter(Boolean).join(" · ");
      const rank = opts.ranked ? `<span class="num">${String(row.rank).padStart(2, "0")}</span>` : "";
      return `<li><a href="${spotifyUrl("album", row.id)}" target="_blank" rel="noopener">${cover(row)}<span class="cap">${rank}<span>${esc(row.name)}<span class="sub">${meta}</span></span></span></a></li>`;
    })
    .join("");
}

const tooltip = {
  node: null,
  show(html, event) {
    this.node ??= $("tooltip");
    this.node.innerHTML = html;
    this.node.hidden = false;
    this.move(event);
  },
  move(event) {
    const pad = 14;
    const box = this.node.getBoundingClientRect();
    let x = event.clientX + pad;
    let y = event.clientY + pad;
    if (x + box.width > window.innerWidth - 8) x = event.clientX - box.width - pad;
    if (y + box.height > window.innerHeight - 8) y = event.clientY - box.height - pad;
    this.node.style.left = `${Math.max(8, x)}px`;
    this.node.style.top = `${Math.max(8, y)}px`;
  },
  hide() {
    if (this.node) this.node.hidden = true;
  },
};

// Rectangle with only the data end (the top) rounded.
function topRounded(x, y, w, h) {
  const r = Math.min(6, w / 2, h);
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
}

// Vertical bars, one series. points: [{label, tick, value, hollow}]. The chart is drawn at
// the width it is shown at, so its text keeps its size; the tallest bar is labelled, every bar has a hover tooltip, and a
// table view follows the chart. A hollow bar is drawn as an outline: a value resting on
// too few plays to trust. `format` turns a value into the tooltip text.
function barChart(container, points, opts = {}) {
  drawBars(container, points, opts);
  let width = container.clientWidth;
  window.addEventListener("resize", () => {
    if (container.clientWidth === width) return;
    width = container.clientWidth;
    drawBars(container, points, opts);
  });
}

function drawBars(container, points, { unit = "play", tickEvery = 1, caption = "", valueLabel = "Plays", format } = {}) {
  const say = format ?? ((v) => plural(v, unit));
  const W = Math.round(container.clientWidth) || 1120;
  const H = W < 700 ? 220 : 300;
  const top = 30;
  const base = H - 32;
  const band = W / points.length;
  const bw = Math.min(points.length > 6 ? 64 : 120, Math.max(2, band * 0.66));
  const max = Math.max(1, ...points.map((p) => p.value));
  const fig = document.createElement("figure");
  fig.className = "figure";
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": caption });
  svgEl("line", { class: "grid", x1: 0, x2: W, y1: top, y2: top }, svg);
  svgEl("line", { class: "base", x1: 0, x2: W, y1: base, y2: base }, svg);
  const peak = points.findIndex((p) => p.value === max);
  points.forEach((p, i) => {
    const cx = band * i + band / 2;
    if (p.value > 0) {
      const h = ((base - top) * p.value) / max;
      const bar = svgEl("path", { class: `bar${p.hollow ? " hollow" : ""}${i === peak ? " peak" : ""}`, d: topRounded(cx - bw / 2, base - h, bw, h) }, svg);
      const hit = svgEl("rect", { class: "hit", x: band * i, y: 0, width: band, height: H }, svg);
      hit.addEventListener("pointerenter", (e) => {
        bar.classList.add("on");
        tooltip.show(`<b>${esc(p.label)}</b>${esc(say(p.value))}${p.note ? ` · ${esc(p.note)}` : ""}`, e);
      });
      hit.addEventListener("pointermove", (e) => tooltip.move(e));
      hit.addEventListener("pointerleave", () => {
        bar.classList.remove("on");
        tooltip.hide();
      });
    }
    if (i === peak && p.value > 0) {
      const t = svgEl("text", { class: "value", x: cx, y: base - ((base - top) * p.value) / max - 8, "text-anchor": "middle" }, svg);
      t.textContent = fmtInt.format(p.value);
    }
    if (i % tickEvery === 0) {
      const t = svgEl("text", { x: cx, y: H - 6, "text-anchor": "middle" }, svg);
      t.textContent = p.tick;
    }
  });
  fig.appendChild(svg);
  const open = container.querySelector("details")?.open;
  container.replaceChildren(fig);
  const rows = points.map((p) => `<tr><td>${esc(p.label)}</td><td>${p.value === null ? "–" : fmtInt.format(p.value)}${p.note ? ` (${esc(p.note)})` : ""}</td></tr>`).join("");
  const details = document.createElement("details");
  details.open = Boolean(open);
  details.innerHTML = `<summary>Show as table</summary><table class="plain"><thead><tr><th scope="col">${esc(
    caption.split(":")[0] || "Period",
  )}</th><th scope="col">${esc(valueLabel)}</th></tr></thead><tbody>${rows}</tbody></table>`;
  container.appendChild(details);
}

const pct = (share) => `${Math.round(share * 100)}%`;

// Where the music comes from (spec listening-angles): Indonesian, abroad, not yet known.
// One bar split three ways plus a legend with counts, so the groups differ by label too.
const ORIGINS = [
  ["local", "Indonesian"],
  ["abroad", "Abroad"],
  ["unknown", "Not yet known"],
];
function originBar(groups) {
  const parts = ORIGINS.map(([key, label]) => [key, label, groups?.[key] ?? { plays: 0, share: 0 }]);
  const said = parts.map(([, label, g]) => `${label} ${plural(g.plays, "play")} (${pct(g.share)})`).join(", ");
  const segs = parts
    .filter(([, , g]) => g.plays > 0)
    .map(([key, label, g]) => `<span class="seg ${key}" style="flex:${g.plays}" title="${esc(`${label}: ${plural(g.plays, "play")}`)}"></span>`)
    .join("");
  const legend = parts
    .map(([key, label, g]) => `<li><span class="key ${key}" aria-hidden="true"></span>${label} <b>${fmtInt.format(g.plays)}</b> <span class="num">${pct(g.share)}</span></li>`)
    .join("");
  return `<div class="share" role="img" aria-label="${esc(said)}">${segs}</div><ul class="legend">${legend}</ul>`;
}

function showError(target, error) {
  console.error(error);
  target.innerHTML = `<${target.tagName === "OL" ? "li" : "div"} class="wrap"><p class="empty">Could not load the data. Try again in a moment.</p></${target.tagName === "OL" ? "li" : "div"}>`;
}

// Every page needs the list of artists that have a page, for links.
async function artistPages() {
  try {
    const index = await getJSON("/data/index.json");
    return { index, pages: new Set(index.artists.map((a) => a.id)) };
  } catch {
    return { index: null, pages: new Set() };
  }
}
