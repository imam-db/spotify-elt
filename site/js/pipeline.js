// /pipeline: the hourly runs of the last 7 days, read live from GitHub, and the dbt build
// facts from pipeline.json (spec listening-angles). Slot rules live in slots.js.
"use strict";

const RUNS_URL = "https://api.github.com/repos/imam-db/spotify-elt/actions/workflows/ingest.yml/runs";
const RUNS_PAGE = "https://github.com/imam-db/spotify-elt/actions/workflows/ingest.yml";
// The first ingest run; slots before it are drawn as "not started yet".
const PIPELINE_START = Date.parse("2026-12-17T06:34:19Z");
const STATUS = {
  ontime: ["On time", "ran on schedule, from Cloudflare or GitHub"],
  madeup: ["Made up", "run by the Cloudflare backup or by hand"],
  failed: ["Failed", "a run started and failed"],
  missed: ["Missed", "no run"],
  pending: ["This hour", "not over yet"],
  future: ["Later today", ""],
  before: ["Before the start", "the pipeline did not exist yet"],
};
const TRIGGER_NAMES = { cloudflare: "Cloudflare hourly", schedule: "GitHub schedule", backup: "Cloudflare backup", manual: "by hand" };

function ago(ms) {
  const min = Math.round(ms / 60000);
  if (min < 60) return plural(min, "minute");
  const h = Math.floor(min / 60);
  return min % 60 ? `${h}h ${String(min % 60).padStart(2, "0")}m` : plural(h, "hour");
}

// Three pages of 100 cover 8 days of hourly runs plus GitHub's fallback, backup and manual runs.
// Unauthenticated: 60 calls an hour per visitor, and the repo is public.
async function fetchRuns(since) {
  const runs = [];
  for (let page = 1; page <= 3; page += 1) {
    const url = `${RUNS_URL}?per_page=100&page=${page}&created=${encodeURIComponent(`>=${new Date(since).toISOString()}`)}`;
    const res = await fetch(url, { headers: { Accept: "application/vnd.github+json" } });
    if (!res.ok) throw new Error(`GitHub API: HTTP ${res.status}`);
    const body = await res.json();
    runs.push(...body.workflow_runs);
    if (runs.length >= body.total_count || body.workflow_runs.length < 100) break;
  }
  return runs;
}

function stripSvg(rows) {
  const small = window.innerWidth < 800; // narrow cells; the strip then scrolls at full size
  const CW = small ? 22 : 40;
  const CH = 26;
  const GX = 4;
  const GY = 6;
  const LX = 72;
  const TY = 22;
  const W = LX + 24 * (CW + GX) - GX;
  const H = TY + rows.length * (CH + GY) - GY;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, class: "strip", style: `min-width: ${small ? W : W * 0.85}px`, "aria-hidden": "true" });
  for (let h = 0; h < 24; h += 3) {
    const t = svgEl("text", { x: LX + h * (CW + GX) + CW / 2, y: 12, "text-anchor": "middle" }, svg);
    t.textContent = String(h).padStart(2, "0");
  }
  rows.forEach((row, r) => {
    const y = TY + r * (CH + GY);
    const label = svgEl("text", { x: 0, y: y + CH / 2 + 4, class: "day" }, svg);
    label.textContent = fmtDay(row.day, { weekday: "short", day: "numeric" });
    for (const c of row.cells) {
      const x = LX + c.hour * (CW + GX);
      const shape =
        c.status === "before" || c.status === "future"
          ? svgEl("circle", { cx: x + CW / 2, cy: y + CH / 2, r: 1.5, class: `cell ${c.status}` }, svg)
          : svgEl("rect", { x: x + 0.5, y: y + 0.5, width: CW - 1, height: CH - 1, rx: 3, class: `cell ${c.status}` }, svg);
      const hit = svgEl("rect", { x, y: y - GY / 2, width: CW + GX, height: CH + GY, class: "hit" }, svg);
      const [name, note] = STATUS[c.status];
      const who = c.triggers.map((t) => TRIGGER_NAMES[t]).join(" and ");
      const tip = `<b>${esc(fmtDay(row.day, { weekday: "short", day: "numeric", month: "short" }))}, ${String(c.hour).padStart(2, "0")}:17 WIB</b>${esc(name)}${
        who ? ` · ${esc(who)}` : note ? ` · ${esc(note)}` : ""
      }`;
      hit.addEventListener("pointerenter", (e) => {
        shape.classList.add("on");
        tooltip.show(tip, e);
      });
      hit.addEventListener("pointermove", (e) => tooltip.move(e));
      hit.addEventListener("pointerleave", () => {
        shape.classList.remove("on");
        tooltip.hide();
      });
    }
  });
  return svg;
}

function stripTable(rows) {
  const body = rows
    .filter((row) => row.cells.some((c) => c.status !== "before"))
    .map((row) => {
      const count = (s) => row.cells.filter((c) => c.status === s).length;
      const missed = row.cells.filter((c) => c.status === "missed" || c.status === "failed").map((c) => String(c.hour).padStart(2, "0"));
      return `<tr><td>${esc(fmtDay(row.day, { weekday: "short", day: "numeric", month: "short" }))}</td><td>${count("ontime")}</td><td>${count(
        "madeup",
      )}</td><td>${count("missed") + count("failed")}</td><td>${missed.length ? missed.join(", ") : "–"}</td></tr>`;
    })
    .join("");
  return `<details><summary>Show as table</summary><table class="plain"><thead><tr><th scope="col">Day</th><th scope="col">On time</th><th scope="col">Made up</th><th scope="col">Missed or failed</th><th scope="col">Hours missed</th></tr></thead><tbody>${body}</tbody></table></details>`;
}

function renderRuns(runs, now, lastPlay) {
  const rows = slotStrip(runs, now, { start: PIPELINE_START });
  const s = slotSummary(runs, rows, now);
  const fresh = [];
  if (s.lastSuccess) fresh.push(`last successful run ${ago(now - s.lastSuccess)} ago`);
  if (lastPlay) fresh.push(`last play ${ago(now - lastPlay)} ago`);
  $("fresh").textContent = `Runs read live from GitHub${fresh.length ? `: ${fresh.join(", ")}` : ""}`;
  const missed = s.statuses.missed + s.statuses.failed;
  const stats = [
    ["On time", s.statuses.ontime, "hours run on schedule"],
    ["Made up", s.statuses.madeup, `from ${plural(s.triggers.backup, "backup run")} and ${plural(s.triggers.manual, "run")} by hand`],
    ["Missed", missed, s.failures ? `${plural(s.failures, "failed run")}` : "no failed runs"],
    ["Longest gap", s.longestGap ? ago(s.longestGap) : "–", "between two successful runs"],
  ];
  $("runs").innerHTML = `<dl class="stats tiles">${stats
    .map(([k, v, sub]) => `<div><dt>${k}</dt><dd>${typeof v === "number" ? fmtInt.format(v) : v}</dd><dd class="sub2">${esc(sub)}</dd></div>`)
    .join("")}</dl>
    <figure class="figure strip-fig">
      <div class="strip-scroll" role="img" aria-label="${esc(
        `Hourly slots for the last 7 days in WIB: ${s.statuses.ontime} on time, ${s.statuses.madeup} made up, ${missed} missed.`,
      )}" id="strip"></div>
      <figcaption><ul class="legend">
        <li><span class="key ontime" aria-hidden="true"></span>On time (Cloudflare hourly or GitHub schedule)</li>
        <li><span class="key madeup" aria-hidden="true"></span>Made up (Cloudflare backup or by hand)</li>
        <li><span class="key missed" aria-hidden="true"></span>Missed</li>
        <li><span class="key failed" aria-hidden="true"></span>Failed</li>
        <li>· not started yet, or later today</li>
      </ul></figcaption>
    </figure>
    ${stripTable(rows)}
    <p class="note"><a class="more" href="${RUNS_PAGE}">Every run on GitHub</a></p>`;
  $("strip").appendChild(stripSvg(rows));
}

// The kind of check, said in words, for the test table.
function testName(t) {
  if (t.kind === "unit") return t.name;
  if (!t.check || t.check === "singular") return t.name; // its file name says what it checks
  return t.column ? `${t.check} · ${t.column}` : t.check;
}

function renderBuild(facts) {
  const c = facts.counts;
  const models = Object.values(c.models).reduce((a, b) => a + b, 0);
  const tests = c.data_tests + c.unit_tests;
  const b = facts.last_build;
  const ran = b.pass + b.warn + b.fail + b.error;
  const allPass = ran > 0 && b.warn + b.fail + b.error === 0;
  $("flow-dbt").textContent = `${plural(models, "model")}, ${plural(tests, "test")}`;
  $("dbt-version").textContent = `From the last build · dbt ${facts.dbt_version}`;
  const fresh = facts.freshness?.[0];
  const verdict = ran === 0 ? "Not run" : allPass ? "All pass" : b.fail + b.error ? `${fmtInt.format(b.fail + b.error)} failing` : `${fmtInt.format(b.warn)} warning`;
  const tiles = [
    ["Models", fmtInt.format(models), `${c.models.staging ?? 0} staging · ${c.models.intermediate ?? 0} intermediate · ${c.models.marts ?? 0} marts`],
    ["Tests", fmtInt.format(tests), `${c.data_tests} data tests · ${c.unit_tests} unit tests`],
    ["Last build", verdict, `${b.pass} pass · ${b.warn} warn · ${b.fail + b.error} fail`],
    ["Freshness rule", fresh?.warn_after ? `${fresh.warn_after.replace(/ (\w+)$/, (m, unit) => ` ${unit}s`)}` : "–", "warns when no new data for longer"],
  ];
  const order = { unit: 0, singular: 1, data: 2 };
  const kindOf = (t) => (t.kind === "unit" ? "unit" : !t.check || t.check === "singular" ? "singular" : "data");
  const sorted = [...facts.tests].sort(
    (x, y) => (x.status === "pass") - (y.status === "pass") || order[kindOf(x)] - order[kindOf(y)] || (x.model ?? "").localeCompare(y.model ?? "") || x.name.localeCompare(y.name),
  );
  const row = (t) =>
    `<tr><th scope="row"><a href="${esc(t.url)}" target="_blank" rel="noopener">${esc(testName(t))}</a>${t.model ? `<span class="sub small-only">${esc(t.model)}</span>` : ""}</th><td>${t.model ? esc(t.model) : kindOf(t) === "data" ? "raw source" : "–"}</td><td class="num">${
      kindOf(t) === "unit" ? "unit test" : kindOf(t) === "singular" ? "singular" : esc(t.check)
    }</td><td class="r"><span class="badge ${esc(t.status)}">${esc(t.status.toUpperCase())}</span></td></tr>`;
  const head = `<thead><tr><th scope="col" style="width:40%">Test</th><th scope="col" style="width:30%">Model</th><th scope="col" style="width:18%">Check</th><th scope="col" class="r" style="width:12%">Status</th></tr></thead>`;
  const first = sorted.slice(0, 8);
  const rest = sorted.slice(8);
  $("build").innerHTML = `<dl class="stats tiles">${tiles
    .map(([k, v, sub]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd><dd class="sub2">${esc(sub)}</dd></div>`)
    .join("")}</dl>
    <table class="rk tests">${head}<tbody>${first.map(row).join("")}</tbody></table>
    ${rest.length ? `<details><summary>Show all ${fmtInt.format(sorted.length)} tests</summary><table class="rk tests">${head}<tbody>${rest.map(row).join("")}</tbody></table></details>` : ""}`;
}

async function main() {
  const now = Date.now();
  const since = now - 8 * 24 * 3600 * 1000; // the strip starts at 00:00 WIB six days ago, inside this
  const [facts, overview] = await Promise.all([getJSON("/data/pipeline.json").catch(() => null), getJSON("/data/overview.json").catch(() => null)]);
  if (facts) renderBuild(facts);
  else $("build").innerHTML = `<div class="empty">Build facts are not exported yet.</div>`;
  const lastPlay = overview?.as_of ? Date.parse(overview.as_of) : null;
  try {
    const runs = await fetchRuns(since);
    renderRuns(runs, now, lastPlay);
  } catch (error) {
    console.error(error);
    $("runs").innerHTML = `<div class="empty">Could not read the runs from GitHub just now (its API allows 60 calls an hour per visitor). <a class="more" href="${RUNS_PAGE}">See them on GitHub</a></div>`;
  }
}

main().catch((error) => showError($("main"), error));
