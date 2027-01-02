// Made-up listening and the cassette, shared by the three versions in this folder.
// Samples only, not part of the site (docs/specs/listening-sessions.md).
"use strict";
// ---- Made-up listening: songs with a start and a length in minutes, then sessions ----
let seed = 41;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0), seed / 2 ** 32);
const DAYS = 19, FIRST = Date.UTC(2026, 11, 15), GAP = 30;
const plays = [];
for (let d = 0; d < DAYS; d++) {
  const week = new Date(FIRST + d * 864e5).getUTCDay() % 6 !== 0;
  for (const [hour, usual] of week ? [[7.2, 30], [12.4, 18], [16.8, 42], [20.6, 70]] : [[9.8, 55], [15, 75], [21, 95]]) {
    if (rnd() < 0.32) continue;
    let t = d * 1440 + (hour + (rnd() - 0.5) * 1.6) * 60;
    const end = t + usual * Math.exp((rnd() + rnd() + rnd() - 1.5) * 1.5);
    while (t < end) {
      const r = rnd(), long = 2.5 + rnd() * 2.6, n = Math.floor(rnd() * 260);
      plays.push({ at: t, long, name: `Sample song ${n + 1}`, artist: `Sample artist ${(n % 40) + 1}`, origin: r < 0.05 ? 2 : r < 0.42 ? 0 : 1 });
      t += long + (rnd() < 0.05 ? 3 + rnd() * 9 : 0);
    }
  }
}
// The model in one line: a new session starts when nothing was played for 30 minutes.
const sessions = [];
for (const p of plays) {
  const s = sessions.at(-1);
  if (s && p.at - (s.at(-1).at + s.at(-1).long) < GAP) s.push(p);
  else sessions.push([p]);
}
let wound = 0;
const all = sessions.map((songs, id) => {
  const from = songs[0].at, mins = songs.at(-1).at + songs.at(-1).long - from;
  const s = { id, songs, from, mins, before: wound };
  wound += mins;
  return s;
});
const total = wound;
const byLength = [...all].sort((a, b) => b.mins - a.mins);
const longest = byLength[0].mins;
const half = byLength[Math.floor(all.length / 2)].mins;

const two = (n) => String(n).padStart(2, "0");
const clock = (m) => `${two(Math.floor(m / 60) % 24)}:${two(Math.floor(m % 60))}`;
const day = (m) => new Date(FIRST + Math.floor(m / 1440) * 864e5).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" }).replace(",", "");
const spell = (m) => (m < 59.5 ? `${Math.round(m)} min` : `${Math.floor(Math.round(m) / 60)} h ${two(Math.round(m) % 60)}`);
const $ = (id) => document.getElementById(id);

const HUB = 10.6, FULL = 27, REEL = 21.25, REEL_Y = -0.6;
const COMMON = `#version 300 es
  precision highp float;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.), f.x), f.y); }
  vec3 paint(float o) { return o < .5 ? vec3(1., .70, .12) : o < 1.5 ? vec3(.62, .80, 1.) : vec3(.66, .62, .58); }`;
const CASE_V = `#version 300 es
  in vec2 a; uniform vec2 uRes, uAt; uniform float uMm, uRot; out vec2 p;
  void main() { p = a * vec2(66., 50.); vec2 q = mat2(cos(uRot), sin(uRot), -sin(uRot), cos(uRot)) * p; vec2 s = (uAt + q * vec2(1, -1) * uMm) / uRes * 2. - 1.; gl_Position = vec4(s.x, -s.y, 0, 1); }`;
const CASE_F = `${COMMON}
  in vec2 p; out vec4 col;
  uniform float uPx, uTotal; uniform vec2 uTurn, uPack; uniform vec3 uPaper; uniform sampler2D uSongs;
  float box(vec2 q, vec2 b, float r) { q = abs(q) - b + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
  float foot(vec2 q) { float w = mix(38.5, 35.5, clamp((q.y + 32.) / 13., 0., 1.)); return max(abs(q.x) - w, max(q.y + 19.5, -33. - q.y)); }
  float win(vec2 q) { return box(q - vec2(0., ${REEL_Y}), vec2(33.5, 9.6), 9.6); }
  float lab(vec2 q) { return box(q - vec2(0., 5.4), vec2(45.5, 22.4), 2.4); }
  float in01(float d, float w) { return smoothstep(0., w, -d); }
  float screw(vec2 q) { q = abs(q - vec2(0., .2)) - vec2(46.4, 28.2); return length(q) - 1.9; }
  float height(vec2 q) {
    float h = 2.2 * in01(box(q, vec2(50., 32.), 3.4), 1.9) + 1.3 * in01(foot(q), 1.1);
    h -= .35 * in01(lab(q), .3) + .9 * in01(win(q), .8) + .8 * in01(screw(q), .35);
    return h;
  }
  void main() {
    float d = box(p, vec2(50., 32.), 3.4), aa = uPx;
    float on = 1. - smoothstep(-aa * .5, aa * .5, d);
    // Two holes in the foot, for the machine's pins
    vec2 f = vec2(abs(p.x), p.y);
    float pins = min(length(f - vec2(11., -27.6)) - 1.9, box(f - vec2(23.5, -28.), vec2(1.5), .4));
    // Light: one lamp from the upper left
    vec3 L = normalize(vec3(-.62, .66, .60)), H = normalize(L + vec3(0, 0, 1));
    vec2 e = vec2(.12, 0.);
    float h0 = height(p);
    vec3 n = normalize(vec3(h0 - height(p + e.xy), h0 - height(p + e.yx), .12 * 1.15));
    float near = 1.25 - .55 * smoothstep(0., 105., distance(p, vec2(-44., 34.)));
    float grain = noise(p * 5.5) * .6 + noise(p * 13.) * .4;
    vec3 c = vec3(.058, .044, .041) * (.9 + .25 * grain);
    c += vec3(1., .88, .74) * near * (.050 * max(dot(n, L), 0.) + .30 * pow(max(dot(n, H), 0.), 30.) * (1. - step(.995, n.z)) + .030 * (.6 + .8 * grain) * smoothstep(70., 0., distance(p, vec2(-34., 24.))));
    float sc = screw(p);
    if (sc < 0.) {
      vec2 q = p - sign(p - vec2(0., .2)) * vec2(46.4, 28.2) - vec2(0., .2);
      float slot = min(box(q, vec2(1.3, .28), .1), box(q, vec2(.28, 1.3), .1));
      c = mix(vec3(.42, .38, .34) * (.55 + .5 * dot(normalize(q + 1e-3), vec2(-.7, .7))), vec3(.03), 1. - smoothstep(0., aa, slot));
    }

    // Paper label with two printed lines
    float la = lab(p), l01 = 1. - smoothstep(-aa * .5, aa * .5, la);
    float fib = noise(vec2(p.x * 6. + noise(p * 3.) * 3., p.y * 7.));
    vec3 paper = uPaper * (.90 + .10 * fib) * (.72 + .26 * near);
    float lines = min(abs(p.y + 12.9), abs(p.y + 14.7)) - .36;
    paper = mix(paper, vec3(.12, .085, .07), (1. - smoothstep(0., aa, lines)) * step(abs(p.x), 42.) * .88);
    c = mix(c, paper, l01);

    // Window: the two packs of tape, lit across their windings like the record
    float wi = win(p), w01 = 1. - smoothstep(-aa * .5, aa * .5, wi), through = 0., shade = 0.;
    if (wi < aa) {
      vec3 w = vec3(.030, .023, .021);
      float side = p.x < 0. ? 0. : 1.;
      vec2 q = p - vec2(p.x < 0. ? -${REEL} : ${REEL}, ${REEL_Y});
      float r = length(q), pack = side < .5 ? uPack.x : uPack.y;
      float deep = 1. - smoothstep(pack - aa, pack + aa, r);
      float wound = (r * r - ${HUB} * ${HUB}) / (${FULL}. * ${FULL}. - ${HUB} * ${HUB});
      float where = side < .5 ? 1. - wound : wound;
      vec2 song = texture(uSongs, vec2(where, .5)).rg;
      vec3 tape = mix(vec3(.115, .078, .060), paint(song.r * 255.), song.r * 255. > 1.5 ? .05 : .20);
      tape *= .62 + .55 * noise(vec2(r * 9., side * 7.)) + .25 * noise(vec2(r * 31., 2.));
      vec2 t = vec2(-q.y, q.x) / max(r, .01);
      float k = dot(normalize(vec2(-.70, .60)), t);
      tape *= .55 + 2.1 * exp(-k * k / .045) + .5 * exp(-k * k / .4);
      tape += vec3(1., .86, .68) * .15 * exp(-k * k / .012) * (.4 + .8 * noise(vec2(r * 22., 5.)));
      w = mix(w, tape, deep);
      w *= 1. - .6 * (1. - smoothstep(0., 2.2, r - pack)) * (1. - deep);
      // Hub: six teeth around a hole through which the page is seen
      float hub = 1. - smoothstep(${HUB} - aa, ${HUB} + aa, r);
      float turn = side < .5 ? uTurn.x : uTurn.y;
      vec2 u = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * q;
      float sector = 1.0471976, an = mod(atan(u.y, u.x) + sector * .5, sector) - sector * .5;
      vec2 g = vec2(cos(an), sin(an)) * r;
      float hole = max(r - 5.6, -box(g - vec2(5., 0.), vec2(1.7, .62), .25));
      float bump = smoothstep(${HUB}, ${HUB} - 1.2, r) * smoothstep(5.6, 6.6, r);
      vec3 white = vec3(.90, .86, .80) * (.60 + .28 * near) * (.80 + .20 * bump);
      white *= 1. + .26 * dot(q / max(r, .01), vec2(-.7, .7)) * (1. - bump) * step(5.6, r);
      white *= 1. - .30 * (1. - smoothstep(0., .5, abs(length(u - vec2(8.1, 0.)) - .9))); // a clip, so the turning shows
      w = mix(w, white, hub);
      through = (1. - smoothstep(-aa * .5, aa * .5, hole)) * hub;
      shade = .30 + .45 * smoothstep(-2., 5., dot(q, vec2(-.7, .7)));
      // Glass
      w *= .62 + .38 * smoothstep(0., 2.6, -wi + dot(p, vec2(.02, -.05)));
      float glare = smoothstep(.0, 1., 1. - abs(p.x * .82 - p.y * 1.25 + 21.) / 5.5) + .5 * smoothstep(.0, 1., 1. - abs(p.x * .82 - p.y * 1.25 + 11.5) / 1.8);
      w += vec3(.9, .95, 1.) * .055 * glare * (1. - through);
      c = mix(c, w, w01);
    }
    float pin01 = 1. - smoothstep(-aa * .5, aa * .5, pins);
    through = max(through * w01, pin01);
    shade = mix(shade, .55, pin01);

    // Its shadow on the page
    float sh = .46 * pow(1. - smoothstep(-5., 13., box(p - vec2(3.2, -5.), vec2(49., 31.), 6.)), 1.6);
    sh = max(sh, .5 * (1. - smoothstep(-.5, 1.8, box(p - vec2(.5, -.9), vec2(50., 32.), 3.4))));
    vec4 page = vec4(vec3(.10, .055, .02) * sh, sh);
    vec4 body = vec4(pow(c, vec3(.86)), 1.);
    body = mix(body, vec4(vec3(.10, .055, .02) * shade, shade), through);
    col = mix(page, body, on);
  }`;

// ---- WebGL helpers and the cassette, shared by the three versions ----
const SPAN = FULL * FULL - HUB * HUB;
const packRadius = (share) => Math.sqrt(HUB * HUB + SPAN * Math.max(0, Math.min(1, share)));
const ASK = new URLSearchParams(location.search);
const still = matchMedia("(prefers-reduced-motion: reduce)").matches || ASK.has("still");
const INK = ["#ffbe2e", "#a8cdf7", "#b7ada4"];

function glOn(canvas) {
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: true });
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  return gl;
}
function program(gl, vs, fs, names = ["a", "b"]) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src); gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    gl.attachShader(p, sh);
  }
  names.forEach((n, i) => gl.bindAttribLocation(p, i, n));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {};
  for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name.replace("[0]", ""); u[n] = gl.getUniformLocation(p, n); }
  return { p, u };
}
function texture(gl, unit) {
  const t = gl.createTexture();
  gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  return t;
}
function quadOn(gl) {
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  return vao;
}
// Draws the cassette: x, y of its middle and mm (pixels per millimetre) in CSS pixels
function cassetteOn(gl) {
  const { p, u } = program(gl, CASE_V, CASE_F), quad = quadOn(gl), WIDE = 2048, every = new Uint8Array(WIDE * 4);
  texture(gl, 0);
  for (let i = 0; i < WIDE; i++) {
    const m = (i / WIDE) * total, s = all.findLast((x) => x.before <= m);
    every[i * 4] = s.songs.findLast((q) => q.at - s.from <= m - s.before)?.origin ?? 2;
  }
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, WIDE, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, every);
  return ({ W, H, x, y, mm, rot = 0, packs, turns, sharp, paper = [0.6, 0.765, 0.955] }) => {
    gl.useProgram(p); gl.bindVertexArray(quad);
    gl.uniform2f(u.uRes, W, H); gl.uniform2f(u.uAt, x, y); gl.uniform1f(u.uMm, mm); gl.uniform1f(u.uRot, -rot); gl.uniform1f(u.uPx, 1 / (mm * sharp));
    gl.uniform2f(u.uPack, ...packs); gl.uniform2f(u.uTurn, ...turns); gl.uniform1i(u.uSongs, 0); gl.uniform3f(u.uPaper, ...paper);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  };
}
function sized(gl, W, H, sharp) {
  const c = gl.canvas, w = Math.round(W * sharp), h = Math.round(H * sharp);
  if (c.width !== w || c.height !== h) [c.width, c.height] = [w, h];
  gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
}
// Writing on the cassette's label, kept on it while it moves
function labelAt(el, s, { x, y, mm, rot = 0 }) {
  el.innerHTML = `<b style="font-size:${7.9 * mm}px">${day(s.from)}</b><span style="font-size:${Math.max(12, 3.7 * mm)}px;margin-top:${0.2 * mm}px">${clock(s.from)} to ${clock(s.from + s.mins)}, ${s.songs.length} ${s.songs.length === 1 ? "song" : "songs"}</span>`;
  labelMove(el, { x, y, mm, rot });
}
function labelMove(el, { x, y, mm, rot = 0 }) { el.style.transform = `translate(${x}px, ${y}px) rotate(${rot}rad) translate(-50%, 0) translateY(${-26 * mm}px)`; }
// One session as an SVG strip; height h
function strip(s, scale, h) {
  const bars = s.songs.map((p) => {
    const x = (p.at - s.from) * scale, w = Math.max(0.8, p.long * scale - (scale > 1.5 ? 1.2 : 0.5));
    return p.origin === 2 && w > 4 ? `<rect x="${(x + 0.7).toFixed(1)}" y=".7" width="${(w - 1.4).toFixed(1)}" height="${h - 1.4}" fill="none" stroke="${INK[2]}" stroke-width="1.4"/>` : `<rect x="${x.toFixed(1)}" width="${w.toFixed(1)}" height="${h}" fill="${INK[p.origin]}"/>`;
  });
  return `<svg width="${Math.max(1, Math.ceil(s.mins * scale))}" height="${h}" aria-hidden="true">${bars.join("")}</svg>`;
}
const songAt = (s, minute) => s.songs.findLast((p) => p.at - s.from <= minute) ?? s.songs[0];

// Header and the switch between versions: the switch is for comparing, not part of the design
document.body.insertAdjacentHTML("afterbegin", `<header class="wrap top">
  <p><a href="#">vvizh.</a> / listening</p>
  <nav aria-label="Sections"><a href="#">Overview</a><a href="#" aria-current="page">Sessions</a><a href="#">Charts</a><a href="#">Artists</a><a href="#">Years</a></nav>
  <div class="from">Listening data from<img src="../../site/spotify-logo-black.svg" alt="Spotify" /></div></header>`);
if (!ASK.has("clean")) document.body.insertAdjacentHTML("beforeend", `<div class="versions" role="navigation" aria-label="Versions">${["a", "b", "c"].map((v) => `<a href="${v}.html"${location.pathname.endsWith(`${v}.html`) ? ' aria-current="page"' : ""}>${v.toUpperCase()}</a>`).join("")}</div>`);
document.querySelectorAll(".legend").forEach((l) => { l.innerHTML = '<li><i style="background:#ffbe2e"></i>Indonesian</li><li><i style="background:#a8cdf7"></i>Abroad</li><li><i style="box-shadow:inset 0 0 0 2px #b7ada4"></i>Not yet known</li>'; });
