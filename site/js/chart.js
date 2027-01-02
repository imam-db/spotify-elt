// Weekly chart: one ISO week, ?week=YYYY-Www (the latest week when absent).
"use strict";

const WEEK = /^\d{4}-W\d{2}$/;

async function main() {
  const { index, pages } = await artistPages();
  const weeks = index?.weeks ?? [];
  if (!weeks.length) {
    $("body").innerHTML = `<div class="wrap"><p class="empty">No weekly chart yet.</p></div>`;
    return;
  }
  const asked = new URLSearchParams(location.search).get("week");
  const week = WEEK.test(asked ?? "") && weeks.includes(asked) ? asked : weeks[0];
  const chart = await getJSON(`/data/charts/${week}.json`);

  const title = weekTitle(chart);
  const [name, dates] = title.split(" · ");
  $("title").textContent = name;
  $("dates").textContent = dates;
  document.title = `${title} · vvizh.`;
  const link = (w, text) => (w ? `<a href="/chart?week=${w}">${text}</a>` : `<span class="off">${text}</span>`);
  $("pager").innerHTML = `${link(chart.older_week, "Older week")}${link(chart.newer_week, "Newer week")}`;

  for (const [kind, key] of [["artist", "artists"], ["album", "albums"], ["track", "tracks"]]) {
    const rows = chart[key];
    $(key).innerHTML = rows.length
      ? rankTable(kind, rows, { pages, moves: new Map(rows.map((r) => [r.id, r])), moveLabel: "Move", chartCols: kind === "artist" })
      : `<p class="note">Nothing this week.</p>`;
  }
}

main().catch((error) => showError($("body"), error));
