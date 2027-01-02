// The home page's record (spec visual-style): every play of the last days on a 24-hour dial,
// one ring per day, lit by a lamp that follows the pointer. WebGL2, no library.
// The sums are plain functions, tested with node --test tests/site/.
"use strict";

const TURN = Math.PI * 2;
// Geometry in units of the record's radius. VIEW is half the canvas.
const DISC = { view: 1.2, inner: 0.38, outer: 0.955, label: 0.3 };
const MIN_RINGS = 10; // a young history keeps normal bands instead of a few huge ones
// A large dial has room for round dots. On a small one the songs of an hour sit a few pixels
// apart, so each becomes a slim notch across its ring. `band` is the narrowest ring in px:
// what does not fit is left out, so a phone shows fewer days.
const LARGE = { band: 11, height: 0.0155, fill: 0.72, round: true };
const SMALL = { band: 8, height: 0.05, fill: 0.86, round: false };
const dialStyle = (width) => (width >= 900 ? LARGE : SMALL);
const SONG = 3.1 / 60; // hours; a short song, so dots of one ring share a size and rarely touch
const MAX_PIXELS = 2000; // canvas width; a large dial on a sharp screen needs no more

const clockAngle = (hour) => (hour / 24) * TURN;
const twoDigits = (n) => String(n).padStart(2, "0");

// record.json packs a play as "day minute track".
function readPlays(record) {
  return (record?.plays ?? []).map((text) => {
    const [day, minute, track] = text.split(" ").map(Number);
    return { day, hour: minute / 60, track: record.tracks[track] };
  });
}

// How many days a dial of this width can show.
function daysThatFit(width, days) {
  const band = ((width / 2 / DISC.view) * (DISC.outer - DISC.inner)) / dialStyle(width).band;
  return Math.min(days, Math.max(MIN_RINGS, Math.floor(band)));
}

// The plays of the last `shown` days, each with its place on the record. The newest day is on
// the outside. A bead is never wider than the time to the next song allows, so the gap between
// two songs stays visible.
function placeBeads(plays, days, shown, style = LARGE) {
  const rings = Math.max(shown, MIN_RINGS);
  const band = (DISC.outer - DISC.inner) / rings;
  const beads = plays
    .filter((p) => p.day >= days - shown)
    .map((p) => {
      const radius = DISC.outer - band * (days - 1 - p.day + 0.5);
      return { ...p, angle: clockAngle(p.hour), radius, height: Math.min(style.height, band * style.fill) };
    });
  beads.forEach((bead, i) => {
    const gaps = [beads[i - 1], beads[i + 1]].filter((other) => other?.day === bead.day).map((other) => Math.abs(other.angle - bead.angle) * bead.radius);
    const gap = Math.min(...gaps, 1);
    if (style.round) bead.width = bead.height = Math.min(bead.height, Math.max(0.0055, Math.min(gap, clockAngle(SONG) * bead.radius) * 0.86));
    else bead.width = Math.min(bead.height, Math.max(0.004, Math.min(gap, 0.0105) * 0.62));
  });
  return { rings, beads };
}

// The bead closest to a point on the record, or -1 when none is within `reach`.
function nearestBead(beads, x, y, reach) {
  let found = -1;
  beads.forEach((b, i) => {
    const gap = Math.hypot(x - Math.sin(b.angle) * b.radius, y - Math.cos(b.angle) * b.radius);
    if (gap < reach) [reach, found] = [gap, i];
  });
  return found;
}

// Plays per hour of the day, split by where the artist is from.
function hoursByOrigin(beads) {
  const hours = Array.from({ length: 24 }, () => ({ total: 0, local: 0, abroad: 0, unknown: 0 }));
  for (const b of beads) {
    hours[Math.floor(b.hour)].total += 1;
    hours[Math.floor(b.hour)][b.track.origin] += 1;
  }
  return hours;
}

const hourAt = (angle) => Math.floor((((angle / TURN) % 1) + 1) * 24 + 1e-6) % 24;

// ---- Drawing ----
const HEAD = `#version 300 es
  precision highp float;
  uniform float uLight, uSweep, uPx, uRings;
  const float IN = ${DISC.inner}, OUT = ${DISC.outer}, LABEL = ${DISC.label};
  vec2 dir(float a) { return vec2(sin(a), cos(a)); }
  // A lamp low over the edge of the record
  vec3 lamp() { return vec3(dir(uLight) * 1.18, 0.5); }
  float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }
  float noise(float x) { float i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(hash(i), hash(i + 1.), f); }`;

const DISC_V = `#version 300 es
  in vec2 a; out vec2 p; void main() { p = a * ${DISC.view.toFixed(2)}; gl_Position = vec4(a, 0, 1); }`;

const DISC_F = `${HEAD}
  in vec2 p; out vec4 col;
  float groove(vec3 L, vec2 q, float r, float w) {
    vec3 l = normalize(L - vec3(q, 0.)), h = normalize(l + vec3(0, 0, 1));
    float k = dot(h.xy, vec2(q.y, -q.x) / r);
    return exp(-k * k / (2. * w * w));
  }
  void main() {
    float r = max(length(p), 1e-4), aa = uPx;
    vec3 L = lamp();
    // The page: a shadow that falls away from the lamp, and hour marks
    vec2 away = -dir(uLight);
    float sh = .34 * (1. - smoothstep(.95, 1.1, length(p - away * .035)));
    sh = max(sh, .5 * (1. - smoothstep(.985, 1.025, length(p - away * .008))));
    float hours = atan(p.x, p.y) / 6.2831853 * 24.;
    float toHour = abs(fract(hours + .5) - .5) / 24. * 6.2831853 * r;
    float main6 = step(abs(fract(hours / 6. + .5) - .5) * 6., .5);
    float end = mix(1.05, 1.065, main6);
    float tick = (1. - smoothstep(.0022, .0022 + aa, toHour)) * smoothstep(1.03, 1.03 + aa, r) * (1. - smoothstep(end, end + aa, r));
    vec4 page = vec4(vec3(.09, .05, .03) * max(sh, tick * .85), max(sh, tick * .85));

    // Vinyl: fine grooves, smooth bands between the days
    float day = (r - IN) / (OUT - IN) * uRings;
    float inside = step(IN, r) * step(r, OUT);
    float edge = abs(fract(day + .5) - .5) * (OUT - IN) / uRings;
    float band = inside * (1. - smoothstep(.0014, .0014 + aa * 1.5, edge));
    band = max(band, 1. - inside);
    float fine = .55 * noise(r * 420.) + .45 * noise(r * 150. + 7.);
    float loud = .75 + .5 * noise(floor(day) * 3.7 + noise(hours * 1.3 + floor(day)) * 2.);
    float rough = mix(.5 + .8 * fine * loud, 1.15, band);
    float d = distance(L, vec3(p, 0.));
    float att = 1. / (.25 + pow(d, 2.6));
    vec3 warm = vec3(1., .86, .68), cool = vec3(.62, .74, 1.);
    vec3 c = vec3(.036, .028, .030);
    c += warm * att * rough * (.38 * groove(L, p, r, .045) + .15 * groove(L, p, r, .16));
    c += warm * att * .035;
    vec3 W = vec3(-1.5, 1.1, 1.6); // a window, so the record is an object before the lamp comes
    c += cool * rough * .045 * groove(W, p, r, .10);
    c *= mix(1., .55, band * .8);
    c += warm * band * inside * att * .10 * groove(L, p, r, .09);
    float rim = smoothstep(.962, .972, r) * (1. - smoothstep(.985, 1., r));
    c += warm * rim * att * .32 * groove(L, p, r, .3);

    // Paper label
    float lab = 1. - smoothstep(LABEL, LABEL + aa, r);
    float fib = noise(p.x * 210. + noise(p.y * 90.) * 5.) * .5 + noise(p.y * 240. + noise(p.x * 70.) * 5.) * .5;
    vec3 paper = vec3(.66, .80, .97) * (.84 + .07 * fib);
    paper *= .80 + .42 * att * (.6 + .4 * dot(normalize(p + 1e-4), dir(uLight)) * r / LABEL);
    paper *= 1. - .22 * (1. - smoothstep(0., .006, abs(r - LABEL + .023)));
    c = mix(c * (1. - .5 * (1. - smoothstep(LABEL, LABEL + .02, r))), paper, lab);
    // Spindle hole
    float hole = 1. - smoothstep(.021, .021 + aa, r);
    c = mix(c, vec3(.11, .07, .03), hole);
    c *= 1. - .35 * (1. - smoothstep(.021, .034, r)) * (1. - hole);

    float on = 1. - smoothstep(1. - aa, 1. + aa, r);
    col = mix(page, vec4(pow(c, vec3(.86)), 1.), on);
  }`;

const BEAD_V = `${HEAD}
  in vec2 a; in vec4 b; in float w; // corner; angle, radius, height, origin; width
  uniform float uPick, uTop;
  out vec2 uv; flat out float o, lit, press; flat out vec2 at, T, R;
  void main() {
    float since = (uSweep - b.x) / .5;                 // songs are pressed in as the lamp passes
    press = clamp(since, 0., 1.);
    float grow = press <= 0. ? 0. : 1. + 1.5 * pow(1. - press, 2.) * cos(press * 5.);
    float off = abs(mod(uLight - b.x + 3.14159265, 6.2831853) - 3.14159265);
    lit = exp(-off * off / (2. * .11 * .11));
    bool picked = float(gl_InstanceID) == uPick;
    float tall = b.z * grow * (1. + .22 * lit);
    vec2 size = vec2(max(w * grow, 1.3 * uPx), tall);
    if (picked) { size = vec2(max(b.z * 1.9, .042)); lit = 1.; press = 1.; }
    if (uTop > .5 && !picked) size = vec2(0.);          // second pass: only the picked song, on top
    R = dir(b.x); T = vec2(R.y, -R.x);
    at = R * b.y; uv = a * 1.9; o = b.w;
    gl_Position = vec4((at + (T * uv.x * size.x + R * uv.y * size.y) * .5) / ${DISC.view.toFixed(2)}, 0, 1);
  }`;

const BEAD_F = `${HEAD}
  in vec2 uv; flat in float o, lit, press; flat in vec2 at, T, R; out vec4 col;
  void main() {
    float d = length(uv), aa = fwidth(d);
    vec3 l = normalize(lamp() - vec3(at, 0.));
    vec2 side = vec2(dot(l.xy, T), dot(l.xy, R));
    float dist = distance(lamp(), vec3(at, 0.)), att = 1.5 / (.55 + dist * dist);
    float shadow = .6 * (1. - smoothstep(.7, 1.6, length(uv + side * .45)));
    vec3 base = o < .5 ? vec3(1., .66, .08) : o < 1.5 ? vec3(.60, .79, 1.) : vec3(.66, .62, .58);
    vec3 n = normalize(vec3((T * uv.x + R * uv.y) * .8, sqrt(max(1. - d * d * .8, .05))));
    float diff = .84 + .26 * att * max(dot(n, l), 0.) + .30 * lit;
    vec3 h = normalize(l + vec3(0, 0, 1));
    vec3 c = base * diff + vec3(1., .93, .82) * pow(max(dot(n, h), 0.), 26.) * (.16 * att + .6 * lit);
    c *= 1. - .22 * smoothstep(.55, 1., d);
    float body = 1. - smoothstep(1. - aa * .5, 1. + aa * .5, d);
    if (o > 1.5) body *= smoothstep(.42 - aa, .42 + aa, d);  // not yet known: a hollow ring
    float a = max(body, shadow * (1. - body)) * step(.001, press);
    col = vec4(c * body, a);
  }`;

const ORIGIN_CODE = { local: 0, abroad: 1, unknown: 2 };

// The WebGL side: takes beads, draws one frame for a given light. Null without WebGL2.
function recordPainter(canvas) {
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false });
  if (!gl) return null;
  const program = (vs, fs) => {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, src);
      gl.compileShader(shader);
      gl.attachShader(p, shader);
    }
    ["a", "b", "w"].forEach((name, i) => gl.bindAttribLocation(p, i, name));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || "shader did not link");
    const at = (name) => gl.getUniformLocation(p, name);
    return { p, light: at("uLight"), sweep: at("uSweep"), px: at("uPx"), rings: at("uRings"), pick: at("uPick"), top: at("uTop") };
  };
  let disc;
  let bead;
  try {
    disc = program(DISC_V, DISC_F);
    bead = program(BEAD_V, BEAD_F);
  } catch (error) {
    console.warn("record:", error.message);
    return null;
  }
  gl.bindVertexArray(gl.createVertexArray());
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const instances = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, instances);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 20, 0);
  gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2);
  gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 20, 16);
  gl.vertexAttribDivisor(2, 1);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  let count = 0;
  let rings = MIN_RINGS;
  return {
    load(placed) {
      count = placed.beads.length;
      rings = placed.rings;
      const data = placed.beads.flatMap((b) => [b.angle, b.radius, b.height, ORIGIN_CODE[b.track.origin] ?? 2, b.width]);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    },
    draw({ light, sweep, pick, sharp }) {
      const size = Math.min(MAX_PIXELS, Math.max(1, Math.round(canvas.clientWidth * sharp)));
      if (canvas.width !== size) canvas.width = canvas.height = size;
      gl.viewport(0, 0, size, size);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      const use = (pr) => {
        gl.useProgram(pr.p);
        gl.uniform1f(pr.light, light % TURN);
        gl.uniform1f(pr.sweep, sweep);
        gl.uniform1f(pr.px, (2 * DISC.view) / size);
        gl.uniform1f(pr.rings, rings);
      };
      use(disc);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      use(bead);
      gl.uniform1f(bead.pick, pick);
      gl.uniform1f(bead.top, 0);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
      if (pick >= 0) {
        gl.uniform1f(bead.top, 1);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
      }
    },
  };
}

// ---- Sound: the record as a music box. Made only after a press on the button ----
function musicBox() {
  const ctx = new AudioContext();
  const out = ctx.createDynamicsCompressor();
  out.connect(ctx.destination);
  const scale = [0, 2, 4, 7, 9];
  return {
    resume: () => ctx.resume(),
    // Newer days sound higher; Indonesian songs ring longer.
    pluck(bead) {
      const t = ctx.currentTime;
      const step = Math.round(((bead.radius - DISC.inner) / (DISC.outer - DISC.inner)) * 12);
      const pitch = 196 * 2 ** ((scale[step % 5] + 12 * Math.floor(step / 5)) / 12);
      const partials = bead.track.origin === "local" ? [[1, 0.09, 1.1], [2.76, 0.03, 0.35]] : [[1, 0.07, 0.7], [2, 0.02, 0.3]];
      for (const [mult, level, length] of partials) {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.frequency.value = pitch * mult;
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(level, t + 0.006);
        gain.gain.exponentialRampToValueAtTime(0.0001, t + length);
        osc.connect(gain).connect(out);
        osc.start(t);
        osc.stop(t + length);
      }
    },
  };
}

// ---- The page ----
const OPENING = 5.2; // seconds for the first turn of the lamp
const DAY_LENGTH = 26; // seconds for a played day
const PLAY = "Play the day";

// Fills the first screen. `pages` holds the artists with a page of their own.
// Returns false when the record cannot be drawn, so the caller can show the listening clock.
function renderRecord(record, pages) {
  const plays = readPlays(record);
  if (!plays.length) return false;
  const canvas = $("record");
  let painter = recordPainter(canvas);
  if (!painter) return false;

  const days = Math.round((Date.parse(record.last_day) - Date.parse(record.first_day)) / 864e5) + 1;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const box = $("dial");
  for (const h of [0, 6, 12, 18]) {
    const mark = document.createElement("span");
    mark.className = "hour";
    mark.textContent = twoDigits(h);
    mark.style.left = `${50 + (50 * 1.15 * Math.sin(clockAngle(h))) / DISC.view}%`;
    mark.style.top = `${50 - (50 * 1.125 * Math.cos(clockAngle(h))) / DISC.view}%`;
    box.append(mark);
  }

  let shown = 0;
  let style = null;
  let beads = [];
  let hours = [];
  let pick = -1;
  let pinned = false;
  function layOut() {
    const fit = daysThatFit(canvas.clientWidth, days);
    const look = dialStyle(canvas.clientWidth);
    if (fit === shown && look === style) return;
    shown = fit;
    style = look;
    pick = -1;
    pinned = false;
    const placed = placeBeads(plays, days, shown, style);
    beads = placed.beads;
    hours = hoursByOrigin(beads);
    painter.load(placed);
    $("record-days").textContent = shown === 1 ? "on the last day" : `in the last ${shown} days`;
    const count = (origin) => beads.filter((b) => b.track.origin === origin).length;
    $("record-legend").innerHTML = ORIGINS.map(([key, label]) => [key, label, count(key)])
      .filter(([key, , n]) => n || key !== "unknown")
      .map(([key, label, n]) => `<li><i class="${key}" aria-hidden="true"></i>${label} ${fmtInt.format(n)}</li>`)
      .join("");
    $("record-table").innerHTML = hours
      .map((h, i) => `<tr><td>${twoDigits(i)}:00</td><td>${h.total}</td><td>${h.local}</td><td>${h.abroad}</td><td>${h.unknown}</td></tr>`)
      .join("");
  }
  layOut();

  let mode = still ? "rest" : "open";
  let clock = 0;
  let light = 0;
  let speed = 0;
  let goal = 0;
  let sweep = 0;
  const home = clockAngle(plays.at(-1).hour); // the hour of the last play
  if (still) {
    light = goal = home;
    sweep = TURN * 2;
  }

  // What the light is on, in words
  let said = null;
  function say() {
    const h = hourAt(light);
    const n = hours[h];
    $("record-hour").textContent = `${twoDigits(h)}:00`;
    $("record-count").textContent = plural(n.total, "song");
    canvas.setAttribute("aria-valuenow", h);
    canvas.setAttribute("aria-valuetext", `${twoDigits(h)}:00, ${plural(n.total, "song")}`);
    let html;
    if (pick >= 0) {
      const { track, day, hour } = beads[pick];
      const date = new Date(Date.parse(record.first_day) + day * 864e5).toISOString().slice(0, 10);
      const at = `${twoDigits(Math.floor(hour))}:${twoDigits(Math.round((hour % 1) * 60))}`;
      html = `<b class="song">${spotifyLink("track", track.id, track.name)}</b><br>${artistLink(track.artist_id, track.artist, pages)} · ${fmtDay(date, { day: "numeric", month: "short" })}, ${at}`;
    } else if (mode === "open") {
      html = ""; // the lamp is still on its way
    } else if (n.total) {
      html = `Around <b>${twoDigits(h)}:00</b> I played ${plural(n.total, "song")}, ${n.local} of them Indonesian.`;
    } else {
      html = `Around <b>${twoDigits(h)}:00</b> the record is silent.`;
    }
    if (html === said) return;
    said = html;
    showCard(pick >= 0 ? html : null);
    $("record-said").setAttribute("aria-live", mode === "rest" ? "polite" : "off");
    $("record-said").innerHTML = html;
  }

  // A large record is taller than the screen, so the song is also named beside its dot.
  const card = $("record-card");
  function showCard(html) {
    card.hidden = html === null;
    if (html === null) return;
    card.innerHTML = html;
    const { angle, radius } = beads[pick];
    const x = 50 + (50 * radius * Math.sin(angle)) / DISC.view;
    const y = 50 - (50 * radius * Math.cos(angle)) / DISC.view;
    card.style.left = `${x}%`;
    card.style.top = `${y}%`;
    card.classList.toggle("left", x > 72);
  }

  let music = null;
  const ease = (x) => x * x * x * (x * (6 * x - 15) + 10);
  function aim(angle) {
    goal = light + (((((angle - light) % TURN) + TURN * 1.5) % TURN) - Math.PI);
    if (still) light = goal;
  }
  function endDay() {
    mode = "rest";
    $("record-play").textContent = PLAY;
    speed = 0;
    aim(home);
  }
  function step(dt) {
    clock += dt;
    if (mode === "day") {
      const before = light;
      light = (TURN * clock) / DAY_LENGTH;
      for (const b of beads) if (b.angle > before && b.angle <= light) music.pluck(b);
      if (clock >= DAY_LENGTH) endDay();
      return;
    }
    if (mode === "open") {
      const back = clock < 0.7 ? -0.16 * Math.sin((Math.PI * clock) / 0.7) : 0; // leans back, then goes
      goal = back + (TURN + home) * ease(Math.min(1, Math.max(0, (clock - 0.55) / OPENING)));
      if (clock > OPENING + 1.6) mode = "rest";
    }
    speed += ((goal - light) * 70 - speed * 11) * dt; // a little overshoot, then it settles
    light += speed * dt;
    sweep = Math.max(sweep, light);
  }

  let sharp = Math.min(devicePixelRatio || 1, 2);
  let running = false;
  let last = 0;
  let frames = 0;
  let since = 0;
  let slow = 0;
  function frame(now) {
    const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
    last = now;
    for (let left = dt; left > 0; left -= 1 / 120) step(Math.min(left, 1 / 120));
    say();
    painter?.draw({ light, sweep, pick, sharp });
    // A device that cannot keep up gets a less sharp record instead of a stuttering one
    frames += 1;
    if (now - since > 500) {
      slow = (frames * 1000) / (now - since) < 45 ? slow + 1 : 0;
      if (slow >= 2 && sharp > 1) {
        sharp = Math.max(1, sharp - 0.25);
        slow = 0;
      }
      frames = 0;
      since = now;
    }
    // Nothing moves: stop drawing, so a phone stays cool
    running = mode !== "rest" || Math.abs(goal - light) > 1e-3 || Math.abs(speed) > 1e-3;
    if (running) requestAnimationFrame(frame);
  }
  function wake() {
    if (running) return;
    running = true;
    last = since = performance.now();
    frames = 0;
    requestAnimationFrame(frame);
  }

  // The lamp follows the pointer and the nearest song answers. A click or tap keeps the song,
  // so its links can be reached.
  function release() {
    pick = -1;
    pinned = false;
    aim(home);
    wake();
  }
  function choose(i) {
    pick = i;
    pinned = true;
    aim(beads[i].angle);
    wake();
  }
  function point(event, reach) {
    const area = canvas.getBoundingClientRect();
    const x = (((event.clientX - area.left) / area.width) * 2 - 1) * DISC.view;
    const y = (1 - ((event.clientY - area.top) / area.height) * 2) * DISC.view;
    const r = Math.hypot(x, y);
    if (r < 0.06 || r > 1.12) return false;
    pick = nearestBead(beads, x, y, reach);
    aim((Math.atan2(x, y) + TURN) % TURN);
    wake();
    return true;
  }
  const reachOf = (event) => (event.pointerType === "touch" ? 0.12 : 0.035);
  canvas.addEventListener("pointermove", (e) => {
    if (mode !== "rest" || (pinned && e.pointerType !== "touch")) return;
    pinned = false;
    if (!point(e, reachOf(e))) release();
    else if (e.pointerType === "touch") pinned = pick >= 0;
  });
  canvas.addEventListener("click", (e) => {
    if (mode === "day") return;
    mode = "rest";
    sweep = TURN * 2;
    if (!point(e, reachOf(e))) release();
    pinned = pick >= 0;
  });
  canvas.addEventListener("pointerleave", (e) => {
    if (e.pointerType !== "touch" && mode === "rest" && !pinned) release();
  });
  canvas.addEventListener("keydown", (e) => {
    if (e.key === "Escape") return release();
    const by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
    if (!by || mode !== "rest") return;
    e.preventDefault();
    pick = -1;
    pinned = false;
    aim(clockAngle(((hourAt(goal) + by + 24) % 24) + 0.5));
    wake();
  });
  const walk = (by) => () => {
    if (mode === "day") endDay();
    mode = "rest";
    sweep = TURN * 2;
    choose(pick < 0 ? beads.length - 1 : (pick + by + beads.length) % beads.length);
  };
  $("record-prev").addEventListener("click", walk(-1));
  $("record-next").addEventListener("click", walk(1));
  $("record-play").addEventListener("click", () => {
    if (mode === "day") {
      endDay();
      return wake();
    }
    music ??= musicBox();
    music.resume();
    pick = -1;
    pinned = false;
    sweep = TURN * 2;
    light = clock = speed = 0;
    mode = "day";
    $("record-play").textContent = "Stop";
    wake();
  });
  new ResizeObserver(() => {
    layOut();
    wake();
  }).observe(canvas);
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    painter = null;
  });
  canvas.addEventListener("webglcontextrestored", () => {
    painter = recordPainter(canvas);
    painter?.load(placeBeads(plays, days, shown, style));
    wake();
  });
  wake();
  return true;
}

if (typeof module !== "undefined") module.exports = { readPlays, daysThatFit, dialStyle, placeBeads, nearestBead, hoursByOrigin, hourAt, DISC };
