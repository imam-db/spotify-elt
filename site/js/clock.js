// The listening clock: plays per hour on a 24-hour dial, midnight on top, clockwise.
// The sums and shapes are plain functions, tested with node --test tests/site/.
"use strict";

const DIAL = { size: 440, inner: 60, outer: 180 };

const hourName = (h) => `${String(h).padStart(2, "0")}:00`;

// Busiest hour (the earliest one on a tie) and the share of plays from 18:00 to 06:00.
function clockFacts(hours) {
  const total = hours.reduce((sum, n) => sum + n, 0);
  const max = Math.max(0, ...hours);
  const night = hours.reduce((sum, n, h) => sum + (h >= 18 || h < 6 ? n : 0), 0);
  return {
    total,
    max,
    peak: total ? hours.indexOf(max) : null,
    tied: total > 0 && hours.filter((n) => n === max).length > 1,
    nightShare: total ? night / total : 0,
  };
}

// A point on the dial; hour 0 is at the top, 6 on the right, 12 at the bottom.
function dialPoint(hour, radius) {
  const angle = (hour / 24) * 2 * Math.PI - Math.PI / 2;
  const c = DIAL.size / 2;
  return [c + radius * Math.cos(angle), c + radius * Math.sin(angle)];
}

// The ring segment from one hour to another, between two radii.
function ringPath(from, to, inner, outer) {
  const at = (hour, radius) => dialPoint(hour, radius).map((n) => n.toFixed(2)).join(" ");
  const large = to - from > 12 ? 1 : 0;
  return `M${at(from, outer)}A${outer} ${outer} 0 ${large} 1 ${at(to, outer)}L${at(to, inner)}A${inner} ${inner} 0 ${large} 0 ${at(from, inner)}Z`;
}

// Draws the clock, a sentence beside it and a table. `period` says what the hours cover.
function hourClock(container, hours, { period = "" } = {}) {
  const facts = clockFacts(hours);
  if (facts.peak === null) {
    container.replaceChildren();
    return;
  }
  const { size, inner, outer } = DIAL;
  const c = size / 2;
  const svg = svgEl("svg", {
    viewBox: `0 0 ${size} ${size}`,
    role: "img",
    "aria-label": `Plays by hour of day on a 24-hour clock, ${period}. Busiest hour ${hourName(facts.peak)} with ${plural(facts.max, "play")}.`,
  });
  svgEl("path", { class: "night", d: ringPath(18, 30, inner, outer) }, svg);
  svgEl("circle", { class: "rim", cx: c, cy: c, r: outer }, svg);
  const wedges = hours.map((n, h) =>
    n ? svgEl("path", { class: h === facts.peak ? "wedge peak" : "wedge", d: ringPath(h + 0.06, h + 0.94, inner, inner + ((outer - inner) * n) / facts.max) }, svg) : null,
  );
  const text = (cls, x, y, value) => {
    svgEl("text", { class: cls, x, y, "text-anchor": "middle", "dominant-baseline": "central" }, svg).textContent = value;
  };
  for (let h = 0; h < 24; h += 3) text(h % 6 ? "hour" : "hour main", ...dialPoint(h, outer + 20), String(h).padStart(2, "0"));
  text("hole", c, c - 20, "Busiest");
  text("hole big", c, c + 8, hourName(facts.peak));
  // Hit areas run the full depth of the ring, so short wedges are easy to reach too.
  hours.forEach((n, h) => {
    const hit = svgEl("path", { class: "hit", d: ringPath(h, h + 1, inner, outer) }, svg);
    hit.addEventListener("pointerenter", (e) => {
      wedges[h]?.classList.add("on");
      tooltip.show(`<b>${hourName(h)} – ${hourName((h + 1) % 24)}</b>${esc(plural(n, "play"))}`, e);
    });
    hit.addEventListener("pointermove", (e) => tooltip.move(e));
    hit.addEventListener("pointerleave", () => {
      wedges[h]?.classList.remove("on");
      tooltip.hide();
    });
  });
  const fig = document.createElement("figure");
  fig.className = "clock";
  fig.appendChild(svg);

  const side = document.createElement("div");
  const lead = facts.tied
    ? `<em>${hourName(facts.peak)}</em> is one of my busiest hours, with <b>${plural(facts.max, "play")}</b>.`
    : `<em>${hourName(facts.peak)}</em> is my busiest hour, with <b>${plural(facts.max, "play")}</b>.`;
  side.innerHTML = `<p class="prose">${lead} <b>${pct(facts.nightShare)}</b> of plays came between 18:00 and 06:00, the shaded half.</p>
    <details><summary>Show as table</summary><table class="plain"><thead><tr><th scope="col">Hour</th><th scope="col">Plays</th></tr></thead><tbody>${hours
      .map((n, h) => `<tr><td>${hourName(h)}</td><td>${fmtInt.format(n)}</td></tr>`)
      .join("")}</tbody></table></details>`;
  container.classList.add("clock-row");
  container.replaceChildren(fig, side);
}

if (typeof module !== "undefined") module.exports = { clockFacts, dialPoint, ringPath, DIAL };
