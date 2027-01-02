// The sessions page: every listening session of the last 30 days on one long tape that a roll
// lays down the page (spec listening-sessions). Newest first, starting at the cassette.
// WebGL2 without a library; where it is missing, the table of sessions stands alone.
"use strict";

// ---- Sessions and where they lie on the tape ----
const HOUR = 60;
const DAY = 864e5;
const BARE = 3; // tape without a song
const LEADER = 4; // the white piece between two sessions
const ORIGIN_KIND = { local: 0, abroad: 1, unknown: 2 };

// "start length track" per play, minutes from the start of its session. Oldest session first.
function readSessions(file) {
  return (file?.sessions ?? []).map((s, id) => ({
    id,
    at: Date.parse(`${s.start}Z`), // local time, read as UTC so that no time zone shifts it
    minutes: s.minutes,
    songs: s.plays.map((play) => {
      const [start, length, track] = play.split(" ").map(Number);
      return { start, length, track: file.tracks[track] };
    }),
  }));
}

function median(values) {
  const v = [...values].sort((a, b) => a - b);
  if (!v.length) return 0;
  return (v[(v.length - 1) >> 1] + v[v.length >> 1]) / 2;
}

const sessionLength = (minutes) => {
  const m = Math.round(minutes);
  return m < HOUR ? `${m} min` : `${Math.floor(m / HOUR)} h ${String(m % HOUR).padStart(2, "0")}`;
};

// The tape from the cassette outwards: the newest session first, and in it the last song first.
// Parts are [from, to, kind, session id, song], in pixels along the tape.
function cutTape(sessions, { scale, leader, start }) {
  const parts = [[0, start, BARE, -1, null]];
  const places = [];
  let d = start;
  for (const s of [...sessions].reverse()) {
    const from = d;
    let t = s.minutes;
    const add = (minutes, kind, song) => {
      parts.push([d, d + minutes * scale, kind, s.id, song]);
      d += minutes * scale;
    };
    for (const song of [...s.songs].reverse()) {
      const end = Math.min(t, song.start + song.length);
      if (t - end > 0.05) add(t - end, BARE, null);
      add(Math.max(0, end - song.start), ORIGIN_KIND[song.track.origin] ?? 2, song);
      t = song.start;
    }
    places.push({ session: s, from, to: d });
    parts.push([d, d + leader, LEADER, -1, null]);
    d += leader;
  }
  return { parts, places, length: d };
}

// The way of the tape down the page: a bend out of the cassette, then to and fro between left and
// right. Points are [x, y, width], the width 1 where the tape lies flat and less where it turns.
function windPath({ out, row0, bend, left, right, gap, length, spare = 160 }) {
  const points = [];
  const r = gap / 2;
  const curve = [out, [out[0] - 2, out[1] + (row0 - out[1]) * 0.75], [out[0] - bend * 0.2, row0], [out[0] - bend, row0]];
  for (let i = 0; i <= 80; i++) {
    const t = i / 80;
    const u = 1 - t;
    const [x, y] = [0, 1].map((k) => u * u * u * curve[0][k] + 3 * u * u * t * curve[1][k] + 3 * u * t * t * curve[2][k] + t * t * t * curve[3][k]);
    points.push([x, y, Math.max(0.06, Math.sin((Math.PI / 2) * Math.min(1, t * 1.12)) ** 2)]);
  }
  let run = 0;
  const far = () => {
    const [a, b] = [points.at(-2), points.at(-1)];
    run += Math.hypot(b[0] - a[0], b[1] - a[1]);
  };
  for (let i = 1; i < points.length; i++) run += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
  const rows = [];
  let toLeft = true;
  let y = row0;
  let x = curve[3][0];
  while (run < length + spare) {
    const to = toLeft ? left : right;
    const dir = toLeft ? -1 : 1;
    const from = run;
    while ((to - x) * dir > 4) {
      x += dir * 4;
      points.push([x, y, 1]);
      far();
    }
    rows.push({ y, from, to: run });
    for (let i = 1; i <= 40; i++) {
      const g = (Math.PI * i) / 40;
      points.push([to + dir * Math.sin(g) * r, y + r - Math.cos(g) * r, 1 - 0.5 * Math.sin(g) ** 2]);
      far();
    }
    x = to;
    y += gap;
    toLeft = !toLeft;
  }
  return { points, rows, length: run };
}

// The path again in even steps, as x, y, width, 0: a distance then finds its place directly.
function evenPath({ points, length }, count) {
  const step = Math.max(3, length / (count - 96));
  const path = new Float32Array(count * 4);
  const far = (k) => Math.hypot(points[k][0] - points[k - 1][0], points[k][1] - points[k - 1][1]);
  let k = 1;
  let passed = 0;
  let long = far(1);
  for (let i = 0; i < count; i++) {
    while (k < points.length - 1 && passed + long < i * step) {
      passed += long;
      k++;
      long = far(k);
    }
    const t = Math.min(1, (i * step - passed) / (long || 1));
    for (let c = 0; c < 3; c++) path[i * 4 + c] = points[k - 1][c] + (points[k][c] - points[k - 1][c]) * t;
  }
  return { step, path };
}

// ---- Drawing ----
const REELS = { hub: 10.6, full: 27, apart: 21.25, y: -0.6 }; // the cassette, in millimetres
const PATH_POINTS = 4096;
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
  uniform float uPx, uTotal; uniform vec2 uTurn, uPack; uniform sampler2D uSongs;
  float box(vec2 q, vec2 b, float r) { q = abs(q) - b + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
  float foot(vec2 q) { float w = mix(38.5, 35.5, clamp((q.y + 32.) / 13., 0., 1.)); return max(abs(q.x) - w, max(q.y + 19.5, -33. - q.y)); }
  float win(vec2 q) { return box(q - vec2(0., ${REELS.y.toFixed(1)}), vec2(33.5, 9.6), 9.6); }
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
    vec3 paper = vec3(.60, .765, .955) * (.90 + .10 * fib) * (.72 + .26 * near);
    float lines = min(abs(p.y + 12.9), abs(p.y + 14.7)) - .36;
    paper = mix(paper, vec3(.12, .085, .07), (1. - smoothstep(0., aa, lines)) * step(abs(p.x), 42.) * .88);
    c = mix(c, paper, l01);

    // Window: the two packs of tape, lit across their windings like the record
    float wi = win(p), w01 = 1. - smoothstep(-aa * .5, aa * .5, wi), through = 0., shade = 0.;
    if (wi < aa) {
      vec3 w = vec3(.030, .023, .021);
      float side = p.x < 0. ? 0. : 1.;
      vec2 q = p - vec2(p.x < 0. ? -${REELS.apart} : ${REELS.apart}, ${REELS.y.toFixed(1)});
      float r = length(q), pack = side < .5 ? uPack.x : uPack.y;
      float deep = 1. - smoothstep(pack - aa, pack + aa, r);
      float wound = (r * r - ${REELS.hub} * ${REELS.hub}) / (${REELS.full}. * ${REELS.full}. - ${REELS.hub} * ${REELS.hub});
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
      float hub = 1. - smoothstep(${REELS.hub} - aa, ${REELS.hub} + aa, r);
      float turn = side < .5 ? uTurn.x : uTurn.y;
      vec2 u = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * q;
      float sector = 1.0471976, an = mod(atan(u.y, u.x) + sector * .5, sector) - sector * .5;
      vec2 g = vec2(cos(an), sin(an)) * r;
      float hole = max(r - 5.6, -box(g - vec2(5., 0.), vec2(1.7, .62), .25));
      float bump = smoothstep(${REELS.hub}, ${REELS.hub} - 1.2, r) * smoothstep(5.6, 6.6, r);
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
// A distance along the tape becomes a place on the page through a texture that holds the path
const ON_PATH = `uniform sampler2D uPath; uniform float uStep;
  vec3 at(float s) { float i = max(s, 0.) / uStep; int k = int(i); return mix(texelFetch(uPath, ivec2(k, 0), 0).xyz, texelFetch(uPath, ivec2(k + 1, 0), 0).xyz, fract(i)); }
  vec2 along(float s) { return normalize(at(s + 3.).xy - at(max(s - 3., 0.)).xy); }`;
const TAPE_V = `#version 300 es
  precision highp float;
  in vec4 a; in float b; uniform vec2 uRes; uniform float uHalf, uShadow; ${ON_PATH}
  out float s, v, kind, near; out vec3 q; flat out float ses;
  void main() {
    s = a.x; v = a.y; kind = a.z; near = a.w; ses = b;
    vec3 p = at(s); vec2 t = along(s), n = vec2(-t.y, t.x);
    vec2 w = p.xy + n * v * uHalf * p.z * (uShadow > .5 ? 1.5 : 1.) + (uShadow > .5 ? vec2(5., 9.) * p.z : vec2(0.));
    q = p; w = w / uRes * 2. - 1.; gl_Position = vec4(w.x, -w.y, 0, 1);
  }`;
const TAPE_F = `${COMMON}
  in float s, v, kind, near; in vec3 q; flat in float ses; out vec4 col;
  uniform float uEnd, uShadow, uHalf, uPick;
  void main() {
    if (s > uEnd) discard;
    if (uShadow > .5) { float a = .34 * (1. - smoothstep(.3, 1., abs(v))); col = vec4(vec3(.10, .055, .02) * a, a); return; }
    vec3 c = vec3(.085, .060, .050); float pv = fwidth(v), ps = max(fwidth(near), .01), inside = 0.;
    if (kind > 3.5) c = vec3(.93, .88, .80);              // leader tape between two sessions
    else if (kind < 2.5) {
      float over = .76 - abs(v), edge = near - .9;
      inside = smoothstep(-pv * .5, pv * .5, over) * smoothstep(-ps * .5, ps * .5, edge);
      if (kind > 1.5) inside *= 1. - smoothstep(0., pv, over - 2.2 / uHalf) * smoothstep(0., ps, edge - 2.2);
      c = mix(c, paint(kind), inside);
    }
    // The tape is never quite flat, so the lamp lies on it in bands
    float slope = .46 * sin(q.x / 128. + q.y * .0105 + .4) + .26 * sin(q.x / 51. - q.y * .02) + (1. - q.z) * .9;
    float bright = exp(-pow((slope - .5) / .17, 2.)), dark = exp(-pow((slope + .55) / .36, 2.));
    c *= (1. - (kind > 3.5 ? .08 : .24) * dark - .13 * v * v) * mix(.55, 1., q.z);
    c += vec3(1., .94, .84) * bright * (.13 + .10 * (1. - inside)) * (1. - .5 * v * v);
    if (uPick >= 0.) c *= abs(ses - uPick) < .5 ? 1.1 : .42;
    float al = 1. - smoothstep(1. - pv, 1., abs(v));
    col = vec4(pow(c, vec3(.92)), 1.) * al;
  }`;
// The roll that lays the tape down, seen from above: a drum that turns as it goes
const ROLL_V = `#version 300 es
  precision highp float;
  in vec2 a; uniform vec2 uRes; uniform float uHalf, uEnd, uR, uShadow; ${ON_PATH} out vec2 p;
  void main() {
    vec3 c = at(uEnd); vec2 t = along(uEnd), n = vec2(-t.y, t.x);
    p = a * vec2(uShadow > .5 ? 1.5 : 1., uShadow > .5 ? 1.5 : 1.12);
    vec2 w = c.xy + t * p.x * uR + n * p.y * uHalf + (uShadow > .5 ? vec2(.28, .42) * uR : vec2(0.));
    w = w / uRes * 2. - 1.; gl_Position = vec4(w.x, -w.y, 0, 1);
  }`;
const ROLL_F = `${COMMON}
  in vec2 p; out vec4 col; uniform float uEnd, uR, uLong, uShadow, uCore, uLamp; uniform sampler2D uAll;
  void main() {
    if (uShadow > .5) { float a = .5 * (1. - smoothstep(.55, 1.5, max(abs(p.x), abs(p.y) * .95))); col = vec4(vec3(.10, .055, .02) * a, a); return; }
    float an = asin(clamp(p.x, -1., 1.)), up = cos(an), s = uEnd + uR * (3.14159 - an);
    float o = texture(uAll, vec2(s / uLong, .5)).r * 255.;
    vec3 c = vec3(.085, .060, .050);
    if (abs(p.y) < .76 && s < uLong) c = o < 2.5 ? mix(paint(o), vec3(.085, .06, .05), o > 1.5 ? .75 : 0.) : o > 3.5 ? vec3(.93, .88, .80) : c;
    if (uCore > .5) c = vec3(.90, .86, .80);              // all tape is out: the bare core
    if (abs(p.y) > 1.) c = vec3(.80, .76, .70) * (uCore > .5 ? 1. : .55);
    float l = max(dot(vec3(p.x, 0., up), normalize(vec3(uLamp, 0., 1.1))), 0.);
    c = c * (.20 + .85 * l) + vec3(1., .94, .84) * pow(l, 26.) * .34;
    float aa = fwidth(p.x), ab = fwidth(p.y);
    float al = (1. - smoothstep(1. - aa, 1., abs(p.x))) * (1. - smoothstep(1.12 - ab, 1.12, abs(p.y)));
    col = vec4(pow(c, vec3(.92)), 1.) * al;
  }`;

// The WebGL side: takes a cut tape and its path, draws one frame. Null without WebGL2.
function tapePainter(canvas) {
  // The shaders smooth their own edges, so a tall canvas is spared the memory of antialiasing.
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
    ["a", "b"].forEach((name, i) => gl.bindAttribLocation(p, i, name));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || "shader did not link");
    const u = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
      const { name } = gl.getActiveUniform(p, i);
      u[name] = gl.getUniformLocation(p, name);
    }
    return { p, u };
  };
  let casing;
  let tape;
  let roll;
  try {
    casing = program(CASE_V, CASE_F);
    tape = program(TAPE_V, TAPE_F);
    roll = program(ROLL_V, ROLL_F);
  } catch (error) {
    console.warn("tape:", error.message);
    return null;
  }
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  const quad = gl.createVertexArray();
  gl.bindVertexArray(quad);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const strip = gl.createVertexArray();
  const buffer = gl.createBuffer();
  gl.bindVertexArray(strip);
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 20, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 20, 16);
  const texture = (unit) => {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    for (const side of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, side, gl.NEAREST);
    for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
  };
  texture(1); // the path
  texture(2); // the kind of tape at each distance, for the roll and the reels
  const tallest = Math.min(gl.getParameter(gl.MAX_RENDERBUFFER_SIZE), ...gl.getParameter(gl.MAX_VIEWPORT_DIMS));
  const span = REELS.full ** 2 - REELS.hub ** 2;
  const pack = (share) => Math.sqrt(REELS.hub ** 2 + span * Math.max(0, Math.min(1, share)));
  let count = 0;
  let box = null;
  return {
    load(next) {
      box = next;
      gl.activeTexture(gl.TEXTURE1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, PATH_POINTS, 1, 0, gl.RGBA, gl.FLOAT, box.path);
      const kinds = new Uint8Array(PATH_POINTS * 4);
      for (let i = 0, k = 0; i < PATH_POINTS; i++) {
        const s = ((i + 0.5) / PATH_POINTS) * box.long;
        while (k < box.parts.length - 1 && box.parts[k][1] < s) k++;
        kinds[i * 4] = box.parts[k][2];
      }
      gl.activeTexture(gl.TEXTURE2);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, PATH_POINTS, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, kinds);
      const data = [];
      for (const [from, to, kind, session] of box.parts) {
        const n = Math.max(2, 2 * Math.ceil((to - from) / 10)); // even, so a point lies in the middle
        const corner = (i, v) => {
          const s = from + ((to - from) * i) / n;
          data.push(s, v, kind, Math.min(s - from, to - s), session);
        };
        for (let i = 0; i < n; i++) for (const [j, v] of [[i, -1], [i, 1], [i + 1, -1], [i + 1, -1], [i, 1], [i + 1, 1]]) corner(j, v);
      }
      count = data.length / 5;
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    },
    draw({ end, pick, sharp }) {
      const { W, H, half, long, mm, x, y } = box;
      const k = Math.min(sharp, Math.sqrt(MAX_AREA / (W * H)), tallest / H, tallest / W);
      const [w, h] = [Math.floor(W * k), Math.floor(H * k)];
      if (canvas.width !== w || canvas.height !== h) [canvas.width, canvas.height] = [w, h];
      gl.viewport(0, 0, w, h);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      const use = ({ p, u }) => {
        gl.useProgram(p);
        gl.uniform2f(u.uRes, W, H);
        gl.uniform1i(u.uPath, 1);
        gl.uniform1f(u.uStep, box.step);
        gl.uniform1f(u.uHalf, half);
        gl.uniform1f(u.uEnd, end);
        return u;
      };
      let u = use(tape);
      gl.bindVertexArray(strip);
      gl.uniform1f(u.uPick, pick);
      for (const shadow of [1, 0]) {
        gl.uniform1f(u.uShadow, shadow);
        gl.drawArrays(gl.TRIANGLES, 0, count);
      }
      u = use(roll);
      gl.bindVertexArray(quad);
      const [a, b] = [placeOn(box, end - 3), placeOn(box, end + 3)];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      gl.uniform1i(u.uAll, 2);
      gl.uniform1f(u.uR, Math.sqrt(box.core ** 2 + (box.fat ** 2 - box.core ** 2) * Math.max(0, 1 - end / long)));
      gl.uniform1f(u.uLong, long);
      gl.uniform1f(u.uCore, end >= long - 1 ? 1 : 0);
      gl.uniform1f(u.uLamp, ((b[0] - a[0]) / l) * -0.5 + ((b[1] - a[1]) / l) * -0.6);
      for (const shadow of [1, 0]) {
        gl.uniform1f(u.uShadow, shadow);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
      gl.useProgram(casing.p);
      u = casing.u;
      gl.uniform2f(u.uRes, W, H);
      gl.uniform2f(u.uAt, x, y);
      gl.uniform1f(u.uMm, mm);
      gl.uniform1f(u.uRot, -LEAN);
      gl.uniform1f(u.uPx, 1 / (mm * k));
      gl.uniform2f(u.uPack, pack(1 - end / long), REELS.hub + 0.6);
      gl.uniform2f(u.uTurn, end / mm / 42, 1);
      gl.uniform1i(u.uSongs, 2);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    },
  };
}
const MAX_AREA = 10e6; // pixels
const LEAN = -0.055; // the cassette lies a little askew

// Where a distance along the tape lies on the page
function placeOn({ path, step }, s) {
  const at = Math.max(0, s) / step;
  const i = Math.min(path.length / 4 - 2, Math.floor(at));
  return [0, 1].map((c) => path[i * 4 + c] + (path[i * 4 + 4 + c] - path[i * 4 + c]) * (at - i));
}

// ---- The page ----
const utcDay = (ms, opts) => new Date(ms).toLocaleDateString("en-GB", { timeZone: "UTC", ...opts }).replace(",", "");
const shortDay = (ms) => utcDay(ms, { day: "numeric", month: "short" });
const weekDay = (ms) => utcDay(ms, { weekday: "short", day: "numeric", month: "short" });
const clockAt = (ms) => new Date(ms).toISOString().slice(11, 16);

function renderWords(sessions) {
  const songs = sessions.flatMap((s) => s.songs);
  const first = Math.floor(sessions[0].at / DAY);
  const days = Math.floor(sessions.at(-1).at / DAY) - first + 1;
  const total = sessions.reduce((sum, s) => sum + s.minutes, 0);
  if (days > 1) $("title").textContent = `${days} days of music on one tape`;
  const half = `half of them longer than ${sessionLength(median(sessions.map((s) => s.minutes)))}`;
  $("session-count").textContent = sessions.length > 2 ? `I had ${fmtInt.format(sessions.length)}, ${half}.` : "";
  $("case-name").textContent = total < 90 ? sessionLength(total) : `${Math.round(total / HOUR)} hours`;
  $("case-info").textContent = `${days > 1 ? `${shortDay(sessions[0].at)} to ` : ""}${shortDay(sessions.at(-1).at)}, ${plural(songs.length, "song")}`;
  $("tape-key").innerHTML = ORIGINS.filter(([key]) => key !== "unknown" || songs.some((s) => s.track.origin === key))
    .map(([key, label]) => `<li><i class="${key}" aria-hidden="true"></i>${label}</li>`)
    .join("");
  $("session-table").innerHTML = [...sessions]
    .reverse()
    .map((s) => {
      const local = s.songs.filter((p) => p.track.origin === "local").length;
      return `<tr><td>${weekDay(s.at)}</td><td>${clockAt(s.at)}</td><td>${clockAt(s.at + s.minutes * 6e4)}</td><td>${sessionLength(s.minutes)}</td><td>${s.songs.length}</td><td>${local}</td></tr>`;
    })
    .join("");
}

// Draws the tape. Returns false when it cannot, so that the caller can open the table.
function renderTape(sessions, pages) {
  const stage = $("stage");
  const canvas = $("tape");
  let painter = tapePainter(canvas);
  if (!painter) return false;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const longest = sessions.reduce((a, b) => (b.minutes > a.minutes ? b : a));
  let box;
  let end = 0; // how far the tape is out
  let speed = 0;
  let sharp = Math.min(devicePixelRatio || 1, 2);

  function layOut() {
    const W = stage.clientWidth;
    const narrow = W < 900;
    const pad = narrow ? 20 : Math.max(40, (W - 1480) / 2 + 40);
    const wide = narrow ? Math.min(W - 84, 330) : Math.min(560, W * 0.4);
    const mm = wide / 100;
    const words = $("words");
    const x = W - pad - wide / 2 - (narrow ? 2 : 6);
    const y = (narrow ? words.offsetTop + words.offsetHeight + 18 : 26) + mm * 34;
    const half = narrow ? 13 : 22; // half the width of the tape
    const gap = narrow ? 76 : 116; // from one row to the next
    const cut = cutTape(sessions, { scale: narrow ? 2.9 : 4.9, leader: narrow ? 6 : 12, start: narrow ? 34 : 60 });
    const left = pad + gap / 2 + half;
    const right = W - left;
    const out = [x + (narrow ? 31 : -30) * mm, y + 27 * mm];
    const wordsEnd = narrow ? 0 : words.offsetTop + words.offsetHeight + 64;
    const row0 = Math.max(y + 34 * mm + (narrow ? 70 : 96), wordsEnd + half);
    const way = windPath({ out, row0, bend: Math.min(out[0] - left, narrow ? 90 : 190), left, right, gap, length: cut.length });
    const last = way.rows.findLast((row) => row.from < cut.length);
    const H = Math.ceil((last?.y ?? row0) + gap * (narrow ? 1.4 : 1.2));
    stage.style.height = `${H}px`;
    box = {
      W, H, narrow, pad, mm, x, y, half, gap, row0, rows: way.rows, parts: cut.parts, places: cut.places, long: cut.length,
      core: narrow ? 9 : 14, fat: narrow ? 30 : 52, each: right - left + (Math.PI * gap) / 2, ...evenPath(way, PATH_POINTS),
    };
    painter.load(box);
    const label = $("case");
    label.style.transform = `translate(${x}px, ${y}px) rotate(${LEAN}rad) translate(-50%, 0) translateY(${-26 * mm}px)`;
    $("case-name").style.fontSize = `${7.9 * mm}px`;
    $("case-info").style.fontSize = `${Math.max(12, 3.7 * mm)}px`;
    nameSessions();
  }

  // Dates above the tape, the longest sessions first, as far as there is room
  function nameSessions() {
    const taken = [];
    const out = [];
    for (const { session, from, to } of [...box.places].sort((a, b) => b.session.minutes - a.session.minutes)) {
      const most = session === longest;
      let best = null;
      for (const row of box.rows) {
        const [a, b] = [Math.max(from, row.from), Math.min(to, row.to)];
        if (b - a > (best?.long ?? 0)) best = { long: b - a, x: Math.min(placeOn(box, a)[0], placeOn(box, b)[0]), y: row.y, at: b - 1 };
      }
      if (!best || best.long < (box.narrow ? 40 : 84)) continue;
      const room = box.narrow ? (most ? 205 : 138) : most ? 330 : 190;
      const x = Math.min(best.x, box.W - box.pad - room);
      if (taken.some(([y, a, b]) => y === best.y && x < b + 12 && a < x + room + 12)) continue;
      taken.push([best.y, x, x + room]);
      out.push(`<span class="tag${most ? " most" : ""}" data-at="${best.at}" style="left:${x}px;top:${best.y - box.half - (box.narrow ? 18 : 23)}px">${weekDay(session.at)}, <b>${sessionLength(session.minutes)}</b>${most ? ", the longest" : ""}</span>`);
    }
    $("tags").innerHTML = out.join("");
    showNames();
  }
  function showNames() {
    for (const tag of $("tags").children) tag.classList.toggle("out", end >= Number(tag.dataset.at));
  }

  // The roll follows the reader down the page and never rolls back
  function goal() {
    if (still) return box.long;
    const seen = innerHeight - stage.getBoundingClientRect().top - (box.narrow ? 90 : 120);
    const rows = Math.max(0, (seen - box.row0) / box.gap + 0.35);
    return Math.max(end, Math.min(box.long, box.rows[0].from + rows * box.each));
  }
  const draw = () => painter?.draw({ end, pick: pick ? pick.session.id : -1, sharp });
  let running = false;
  let last = 0;
  let frames = 0;
  let since = 0;
  let slow = 0;
  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const to = goal();
    for (let i = 0; i < 4; i++) {
      speed = Math.max(0, Math.min(5200, speed + ((to - end) * 14 - speed * 7.5) * (dt / 4)));
      end = Math.min(box.long, end + speed * (dt / 4));
    }
    if (Math.abs(to - end) < 0.5 && speed < 4) [end, speed] = [to, 0];
    showNames();
    draw();
    // Less sharp when the device cannot keep up
    frames++;
    if (now - since > 500) {
      slow = (frames * 1000) / (now - since) < 45 ? slow + 1 : 0;
      if (slow > 1 && sharp > 1) [sharp, slow] = [Math.max(1, sharp - 0.25), 0];
      [frames, since] = [0, now];
    }
    running = end !== goal();
    if (running) requestAnimationFrame(frame);
  }
  function wake() {
    if (running || !painter) return;
    running = true;
    last = since = performance.now();
    frames = 0;
    requestAnimationFrame(frame);
  }

  // ---- A song answers, and its session stands out. A press keeps the card, for its links ----
  let pick = null;
  let kept = false;
  const card = $("tape-card");
  function songAt(event) {
    const r = canvas.getBoundingClientRect();
    const [x, y] = [event.clientX - r.left, event.clientY - r.top];
    let near = box.half + 8;
    let found = null;
    for (const [from, to, , id, song] of box.parts) {
      if (!song || from > end) continue;
      const at = placeOn(box, (from + to) / 2);
      const gap = Math.hypot(Math.max(0, Math.abs(at[0] - x) - (to - from) / 2), Math.max(0, Math.abs(at[1] - y) - box.half * 0.6));
      if (gap < near) [near, found] = [gap, { song, session: sessions[id], at }];
    }
    return found;
  }
  function say(next, keep = false) {
    kept = keep && next !== null;
    card.classList.toggle("kept", kept);
    if (next?.song === pick?.song) return;
    pick = next;
    card.hidden = !pick;
    if (pick) {
      const { song, session, at } = pick;
      const time = session.at + song.start * 6e4;
      card.innerHTML = `<b>${spotifyLink("track", song.track.id, song.track.name)}</b>${artistLink(song.track.artist_id, song.track.artist, pages)}<br>${weekDay(time)}, ${clockAt(time)}. This session: ${plural(session.songs.length, "song")}, ${sessionLength(session.minutes)}`;
      card.style.left = `${Math.max(12, Math.min(box.W - card.offsetWidth - 12, at[0] - card.offsetWidth / 2))}px`;
      card.style.top = `${at[1] - box.half - card.offsetHeight - 10}px`;
    }
    if (!running) draw();
  }
  stage.addEventListener("pointermove", (e) => e.pointerType === "mouse" && !kept && say(songAt(e)));
  stage.addEventListener("pointerleave", (e) => e.pointerType === "mouse" && !kept && say(null));
  stage.addEventListener("click", (e) => !card.contains(e.target) && say(songAt(e), true));
  document.addEventListener("keydown", (e) => e.key === "Escape" && say(null));

  function start() {
    layOut();
    if (!still) return wake();
    end = box.long;
    showNames();
    draw();
  }
  start();
  addEventListener("scroll", wake, { passive: true });
  let width = innerWidth;
  addEventListener("resize", () => {
    if (innerWidth === width || !painter) return;
    width = innerWidth;
    say(null);
    const share = end / box.long;
    layOut();
    end = share * box.long;
    showNames();
    draw();
    wake();
  });
  // The words decide where the cassette goes, and the font decides how tall the words are
  document.fonts?.ready.then(() => {
    if (!painter) return;
    const share = end / box.long;
    layOut();
    end = share * box.long;
    draw();
  });
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    painter = null;
  });
  canvas.addEventListener("webglcontextrestored", () => {
    painter = tapePainter(canvas);
    if (!painter) return;
    painter.load(box);
    draw();
    wake();
  });
  return true;
}

async function sessionsPage() {
  // Exports from before sessions.json have no such file: that is an empty page, not an error
  const load = getJSON("/data/sessions.json").catch((error) => {
    if (error.message.endsWith("HTTP 404")) return null;
    throw error;
  });
  const [file, { pages }] = await Promise.all([load, artistPages()]);
  const sessions = readSessions(file);
  if (!sessions.length) {
    $("stage").hidden = $("as-table").hidden = true;
    $("empty").hidden = false;
    return;
  }
  renderWords(sessions);
  if (renderTape(sessions, pages)) return;
  document.body.classList.add("no-tape");
  $("how").textContent = "A session is music with breaks of less than half an hour.";
  $("as-table").open = true;
}

if (typeof module !== "undefined") module.exports = { readSessions, median, sessionLength, cutTape, windPath, evenPath, placeOn };
else sessionsPage().catch((error) => showError($("main"), error));
