// Draws the dashboard from data/dashboard.json (written by pipeline/export_site.py, ADR 0006).
// Plain JavaScript and SVG: no framework, no build step.
"use strict";

const SVG = "http://www.w3.org/2000/svg";
const TZ = "Asia/Jakarta";
const fmtInt = new Intl.NumberFormat("en-GB");
const SHORT_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const RAMP = ["--ramp-1", "--ramp-2", "--ramp-3", "--ramp-4", "--ramp-5"];

const $ = (id) => document.getElementById(id);

function el(name, attrs = {}, parent) {
  const node = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

function esc(text) {
  return String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

// Local calendar dates arrive as YYYY-MM-DD; format them without shifting time zones.
function fmtDay(iso, opts = { day: "numeric", month: "short", year: "numeric" }) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { ...opts, timeZone: "UTC" });
}

function fmtInstant(iso) {
  const d = new Date(iso);
  const day = d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: TZ });
  const time = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: TZ });
  return `${day}, ${time} WIB`;
}

function plural(n, word) {
  return `${fmtInt.format(n)} ${word}${n === 1 ? "" : "s"}`;
}

// Top of a four-tick axis whose ticks are whole numbers: 4 × a 1-2-5 step.
function niceMax(value) {
  const raw = Math.max(1, value / 4);
  const mag = 10 ** Math.floor(Math.log10(raw));
  for (const m of [1, 2, 5, 10]) if (m * mag >= raw) return 4 * m * mag;
  return 40 * mag;
}

// Rectangle with only the data end (the top) rounded.
function topRounded(x, y, w, h) {
  const r = Math.min(4, w / 2, h);
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
}

// Rectangle with only the data end (the right) rounded.
function rightRounded(x, y, w, h) {
  const r = Math.min(4, h / 2, w);
  return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`;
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
    const { innerWidth: vw, innerHeight: vh } = window;
    const box = this.node.getBoundingClientRect();
    let x = event.clientX + pad;
    let y = event.clientY + pad;
    if (x + box.width > vw - 8) x = event.clientX - box.width - pad;
    if (y + box.height > vh - 8) y = event.clientY - box.height - pad;
    this.node.style.left = `${Math.max(8, x)}px`;
    this.node.style.top = `${Math.max(8, y)}px`;
  },
  hide() {
    if (this.node) this.node.hidden = true;
  },
};

// A transparent hit target bigger than the mark, with hover state and tooltip.
function hover(hit, mark, html) {
  hit.addEventListener("pointerenter", (e) => {
    mark.classList.add("on");
    tooltip.show(html, e);
  });
  hit.addEventListener("pointermove", (e) => tooltip.move(e));
  hit.addEventListener("pointerleave", () => {
    mark.classList.remove("on");
    tooltip.hide();
  });
}

// Spotify's design guidelines: names from Spotify link back to Spotify.
const SPOTIFY = "https://open.spotify.com";
const spotifyUrl = (kind, id) => `${SPOTIFY}/${kind}/${encodeURIComponent(id)}`;
const spotifyLink = (kind, id, text) =>
  id ? `<a href="${spotifyUrl(kind, id)}" target="_blank" rel="noopener">${esc(text)}</a>` : esc(text);

function table(headers, rows) {
  const head = headers.map(([label, num]) => `<th${num ? ' class="num"' : ""} scope="col">${label}</th>`).join("");
  const body = rows
    .map((cells) => `<tr>${cells.map(([v, num]) => `<td${num ? ' class="num"' : ""}>${v}</td>`).join("")}</tr>`)
    .join("");
  return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

function drawDaily(container, daily) {
  container.replaceChildren();
  const W = Math.max(320, container.clientWidth);
  const H = 220;
  const m = { top: 8, right: 4, bottom: 24, left: 32 };
  const iw = W - m.left - m.right;
  const ih = H - m.top - m.bottom;
  const max = niceMax(Math.max(...daily.map((d) => d.plays), 1));
  const y = (v) => m.top + ih - (v / max) * ih;
  const band = iw / daily.length;
  // Thin marks: at most 16 px wide, so a few days of data do not draw slabs.
  const bw = Math.min(16, Math.max(1, band - 2));

  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-labelledby": "h-daily" }, container);
  for (let i = 0; i <= 4; i++) {
    const v = (max / 4) * i;
    el("line", { class: i ? "gridline" : "baseline", x1: m.left, x2: W - m.right, y1: y(v), y2: y(v) }, svg);
    el("text", { x: m.left - 6, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = fmtInt.format(v);
  }

  // Label the first day and each month start, skipping any label that would touch the previous one.
  // Month starts win: the first day gets a label only when the first month start is far enough away.
  const firstMonth = daily.findIndex((d) => d.date.endsWith("-01"));
  const labelFirst = firstMonth !== 0 && (firstMonth < 0 || firstMonth * band >= 56);
  let lastLabel = -Infinity;
  daily.forEach((d, i) => {
    const x = m.left + i * band + (band - bw) / 2;
    const lx = m.left + i * band;
    // With room for a label under every day (few days of data), label each one.
    const wanted = band >= 56 || (i === 0 ? labelFirst || firstMonth === 0 : d.date.endsWith("-01"));
    if (wanted && lx - lastLabel >= 56) {
      const centred = band >= 56;
      el("text", { x: centred ? lx + band / 2 : lx, y: H - 6, "text-anchor": centred ? "middle" : "start" }, svg).textContent =
        fmtDay(d.date, { day: "numeric", month: "short" });
      lastLabel = lx;
    }
    const h = y(0) - y(d.plays);
    const bar = el("path", { class: "bar", d: d.plays ? topRounded(x, y(d.plays), bw, h) : "" }, svg);
    const hit = el("rect", { class: "hit", x: m.left + i * band, y: m.top, width: band, height: ih }, svg);
    hover(
      hit,
      bar,
      `<b>${fmtDay(d.date, { weekday: "short", day: "numeric", month: "short", year: "numeric" })}</b>` +
        `${plural(d.plays, "play")} · ${fmtInt.format(Math.round(d.minutes))} min`,
    );
  });
}

function drawHourly(container, hourly) {
  container.replaceChildren();
  const W = Math.max(320, container.clientWidth);
  const left = 36;
  const cell = (W - left) / 24;
  const ch = Math.min(cell, 28);
  const top = 4;
  const H = top + ch * 7 + 22;
  const max = Math.max(...hourly.plays.flat(), 1);
  const css = getComputedStyle(document.documentElement);
  const level = (v) => (v === 0 ? "--cell-empty" : RAMP[Math.min(4, Math.ceil((v / max) * 5) - 1)]);

  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-labelledby": "h-hourly" }, container);
  hourly.plays.forEach((row, r) => {
    el("text", { x: 0, y: top + r * ch + ch / 2 + 4 }, svg).textContent = SHORT_DAYS[r];
    row.forEach((v, c) => {
      const rect = el(
        "rect",
        {
          class: "cell",
          x: left + c * cell,
          y: top + r * ch,
          width: cell,
          height: ch,
          rx: 3,
          fill: css.getPropertyValue(level(v)).trim(),
        },
        svg,
      );
      const hh = String(c).padStart(2, "0");
      const next = String((c + 1) % 24).padStart(2, "0");
      hover(rect, rect, `<b>${hourly.days[r]}, ${hh}:00–${next}:00</b>${plural(v, "play")}`);
    });
  });
  for (let c = 0; c < 24; c += 3) {
    el("text", { x: left + c * cell + 2, y: H - 4 }, svg).textContent = String(c).padStart(2, "0");
  }

  const ramp = $("ramp");
  ramp.innerHTML =
    `<i style="background:var(--cell-empty)"></i><span>0</span>` +
    RAMP.map((v) => `<i style="background:var(${v})"></i>`).join("") +
    `<span>${plural(max, "play")} in one hour</span>`;
}

function drawArtists(container, artists) {
  container.replaceChildren();
  const W = Math.max(320, container.clientWidth);
  const row = 30;
  const bh = 14;
  const labelW = Math.min(200, W * 0.38);
  const valueW = 44;
  const H = artists.length * row;
  const max = Math.max(...artists.map((a) => a.plays), 1);
  const x = (v) => (v / max) * (W - labelW - valueW);

  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-labelledby": "h-artists" }, container);
  artists.forEach((a, i) => {
    const y = i * row;
    const name = a.name.length > 26 ? `${a.name.slice(0, 25)}…` : a.name;
    el("text", { class: "label", x: 0, y: y + row / 2 + 4 }, svg).textContent = name;
    const bar = el("path", { class: "bar", d: rightRounded(labelW, y + (row - bh) / 2, x(a.plays), bh) }, svg);
    el("text", { class: "value", x: labelW + x(a.plays) + 6, y: y + row / 2 + 4 }, svg).textContent = fmtInt.format(
      a.plays,
    );
    // The whole row opens the artist on Spotify; the table view has the same links.
    const link = a.id
      ? el("a", { href: spotifyUrl("artist", a.id), target: "_blank", rel: "noopener", "aria-label": `${a.name} on Spotify` }, svg)
      : svg;
    const hit = el("rect", { class: "hit", x: 0, y, width: W, height: row }, link);
    hover(
      hit,
      bar,
      `<b>${esc(a.name)}</b>${plural(a.plays, "play")} · ${fmtInt.format(Math.round(a.minutes))} min · ` +
        plural(a.tracks, "track") +
        (a.id ? "<br>Click to open on Spotify" : ""),
    );
  });
}

function render(data) {
  const t = data.totals;
  $("as-of").textContent = data.as_of
    ? `Data up to ${fmtInstant(data.as_of)} · times in WIB (UTC+7)`
    : "No data yet · times in WIB (UTC+7)";

  if (!t.plays) {
    $("empty").hidden = false;
    return;
  }
  $("dashboard").hidden = false;
  $("t-plays").textContent = fmtInt.format(t.plays);
  $("t-hours").textContent = fmtInt.format(Math.round(t.minutes / 60));
  $("t-artists").textContent = fmtInt.format(t.artists);
  $("t-tracks").textContent = fmtInt.format(t.tracks);
  $("t-range").textContent = `From ${fmtDay(t.first_day)} to ${fmtDay(t.last_day)}.`;

  $("tb-daily").innerHTML = table(
    [["Date"], ["Plays", true], ["Minutes", true]],
    [...data.daily].reverse().map((d) => [[fmtDay(d.date)], [fmtInt.format(d.plays), true], [fmtInt.format(Math.round(d.minutes)), true]]),
  );
  $("tb-hourly").innerHTML = table(
    [["Hour"], ...SHORT_DAYS.map((d) => [d, true])],
    Array.from({ length: 24 }, (_, h) => [
      [`${String(h).padStart(2, "0")}:00`],
      ...data.hourly.plays.map((row) => [fmtInt.format(row[h]), true]),
    ]),
  );
  $("tb-artists").innerHTML = table(
    [["#", true], ["Artist"], ["Plays", true], ["Minutes", true], ["Tracks", true]],
    data.top_artists.map((a, i) => [
      [i + 1, true],
      [spotifyLink("artist", a.id, a.name)],
      [fmtInt.format(a.plays), true],
      [fmtInt.format(Math.round(a.minutes)), true],
      [fmtInt.format(a.tracks), true],
    ]),
  );
  $("tb-tracks").innerHTML = table(
    [["#", true], ["Track"], ["Plays", true], ["Days in rotation", true]],
    data.top_tracks.map((s, i) => [
      [i + 1, true],
      [`${spotifyLink("track", s.id, s.name)}<span class="sub">${spotifyLink("artist", s.artist_id, s.artist)}</span>`],
      [fmtInt.format(s.plays), true],
      [fmtInt.format(s.days_in_rotation), true],
    ]),
  );

  const draw = () => {
    drawDaily($("c-daily"), data.daily);
    drawHourly($("c-hourly"), data.hourly);
    drawArtists($("c-artists"), data.top_artists);
  };
  draw();
  let pending;
  window.addEventListener("resize", () => {
    cancelAnimationFrame(pending);
    pending = requestAnimationFrame(draw);
  });
}

fetch("/data/dashboard.json", { cache: "no-cache" })
  .then((r) => {
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  })
  .then(render)
  .catch((err) => {
    $("as-of").textContent = `Could not load the data (${err.message}).`;
  });
