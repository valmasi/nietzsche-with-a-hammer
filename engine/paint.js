'use strict';
// "Moving oil paintings" engine. Every frame is a pure function of time t, so frames can be rendered in any order, in parallel.
// Layers: WebGL painting (2.5D depth parallax, depth fog, grade, grain, vignette) -> particles -> text -> hammer cracks -> flash.
const W = 1080, H = 1920;
const cv = document.getElementById('c');
const X = cv.getContext('2d');
const GC = document.createElement('canvas'); GC.width = W; GC.height = H;
const gl = GC.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false, premultipliedAlpha: false });
let S = null, IMG = [], T = 0;

const C = { ivory: '#efe6d2', gold: '#e0ac4f', goldHi: '#ffd98a', ink: '#0b0907', dim: 'rgba(8,7,6,', blood: '#a8322a' };
const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
const lerp = (a, b, t) => a + (b - a) * t;
const inv = (a, b, x) => clamp((x - a) / (b - a));
const io = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const sio = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
const out3 = t => 1 - Math.pow(1 - t, 3);
const sg = (t, a, b, e = io) => e(inv(a, b, t));
function h1(n) { n = Math.imul((n | 0) ^ 0x9e3779b9, 0x85ebca6b); n ^= n >>> 13; n = Math.imul(n, 0xc2b2ae35); n ^= n >>> 16; return (n >>> 0) / 4294967296; }
const h2 = (a, b) => h1(Math.imul(a | 0, 73856093) ^ Math.imul(b | 0, 19349663));
function nz(x, s = 0) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(h2(i, s), h2(i + 1, s), u) * 2 - 1; }

// ---------------------------------------------------------------- WebGL painting
const VS = `#version 300 es
in vec2 p; out vec2 v; void main(){ v = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
const FS = `#version 300 es
precision highp float;
in vec2 v; out vec4 o;
uniform sampler2D I, D;
uniform vec2 CEN, PAR, RES;
uniform float ZM, FOC, TM, FOG, GRN, VIG, FLK, EXPO, CON, SAT, WARM, SEED;
uniform vec3 FOGC;
float hash(vec2 q){ return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 q){ vec2 i = floor(q), f = fract(q); f = f*f*(3.-2.*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 q){ float a = .5, s = 0.; for (int i = 0; i < 4; i++){ s += a * noise(q); q = q * 2.03 + 17.1; a *= .5; } return s; }
void main(){
  vec2 sc = vec2(v.x, 1. - v.y);
  vec2 base = CEN + (sc - .5) / ZM;
  vec2 uv = base; float d = 0.;
  for (int i = 0; i < 4; i++){ d = texture(D, clamp(uv, 0., 1.)).r; uv = base + PAR * (d - FOC); }
  uv = clamp(uv, .001, .999);
  vec3 c = texture(I, uv).rgb;
  // depth fog: thicker far away, drifting
  float f = fbm(uv * vec2(3., 5.) + vec2(TM * .035, -TM * .012) + SEED);
  float fd = FOG * pow(1. - d, 1.4) * (.45 + .75 * f);
  c = mix(c, FOGC, clamp(fd, 0., .85));
  // grade: exposure, contrast, saturation, split tone (cold shadows, amber highlights)
  c *= EXPO * (1. + FLK * (noise(vec2(TM * 7., SEED)) - .5) * .12);
  c = (c - .5) * CON + .5;
  float l = dot(c, vec3(.299, .587, .114));
  c = mix(vec3(l), c, SAT);
  vec3 sh = vec3(.86, .93, 1.08), hi = mix(vec3(1.06, 1.0, .9), vec3(1.12, .98, .82), WARM);
  c *= mix(sh, hi, smoothstep(.15, .75, l));
  // vignette + grain
  vec2 q = sc - .5; q.x *= RES.x / RES.y;
  c *= 1. - VIG * smoothstep(.25, .95, length(q * vec2(1.15, .95)));
  c += (hash(sc * RES + fract(TM * 13.7) * 91.) - .5) * GRN;
  o = vec4(clamp(c, 0., 1.), 1.);
}`;
let PROG = null, UNI = {};
function glInit() {
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x);
    if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
  PROG = gl.createProgram();
  gl.attachShader(PROG, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(PROG, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(PROG);
  if (!gl.getProgramParameter(PROG, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(PROG));
  gl.useProgram(PROG);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(PROG, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  for (const n of ['I', 'D', 'CEN', 'PAR', 'RES', 'ZM', 'FOC', 'TM', 'FOG', 'GRN', 'VIG', 'FLK', 'EXPO', 'CON', 'SAT', 'WARM', 'SEED', 'FOGC'])
    UNI[n] = gl.getUniformLocation(PROG, n);
  gl.uniform1i(UNI.I, 0); gl.uniform1i(UNI.D, 1); gl.uniform2f(UNI.RES, W, H);
  gl.viewport(0, 0, W, H);
}
function tex(img) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
const loadImg = src => new Promise((ok, bad) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => bad(new Error('image failed')); i.src = src; });

const GRADES = {   // exposure, contrast, saturation, warmth, fog colour
  cold: [1.0, 1.10, .78, 0., [.42, .47, .55]], warm: [1.04, 1.08, .9, 1., [.50, .43, .36]], neutral: [1.0, 1.08, .85, .4, [.45, .45, .47]],
  night: [.95, 1.12, .72, .2, [.25, .29, .36]], ember: [.98, 1.12, .92, 1., [.38, .25, .18]], mono: [1.02, 1.18, .0, .3, [.4, .4, .4]],
};
function hammerPunch(t) {
  const hm = S.hammer; if (!hm || t < hm.t) return 0;
  return Math.exp(-(t - hm.t) / .14) * .07;
}
function paintShot(k, t) {
  const sh = S.shots[k], m = sh.move, g = GRADES[sh.grade] || GRADES.neutral;
  const u = sio(inv(sh.s - .4, sh.e + .4, t));             // the move runs a little past the cut, so fades stay alive
  const z = lerp(m.z0, m.z1, u) * (1 + hammerPunch(t));
  const cx = lerp(m.x0, m.x1, u), cy = lerp(m.y0, m.y1, u);
  const pu = (u - .5) * 2;
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, IMG[k].i);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, IMG[k].d);
  gl.uniform2f(UNI.CEN, cx, cy);
  gl.uniform1f(UNI.ZM, z);
  gl.uniform2f(UNI.PAR, m.px * pu, m.py * pu);
  gl.uniform1f(UNI.FOC, m.f ?? .5);
  gl.uniform1f(UNI.TM, t); gl.uniform1f(UNI.SEED, k * 7.31);
  gl.uniform1f(UNI.FOG, sh.fog ?? .35); gl.uniform3f(UNI.FOGC, ...g[4]);
  gl.uniform1f(UNI.GRN, .05); gl.uniform1f(UNI.VIG, .62); gl.uniform1f(UNI.FLK, sh.flicker ?? 0);
  gl.uniform1f(UNI.EXPO, g[0] * (sh.exposure ?? 1)); gl.uniform1f(UNI.CON, g[1]); gl.uniform1f(UNI.SAT, g[2]); gl.uniform1f(UNI.WARM, g[3]);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
function shotAt(t) { let k = 0; for (let i = 0; i < S.shots.length; i++) if (t >= S.shots[i].s) k = i; return k; }

// ---------------------------------------------------------------- particles (deterministic in t)
function particles(kind, t, seed, amt = 1) {
  if (!kind || kind === 'none') return;
  X.save();
  const n = Math.round({ embers: 46, dust: 70, snow: 110, ash: 60, rain: 160 }[kind] * amt);
  for (let i = 0; i < n; i++) {
    const r = h2(i, seed), r2 = h2(i, seed + 1), r3 = h2(i, seed + 2), r4 = h2(i, seed + 3);
    if (kind === 'embers') {
      const sp = 60 + 120 * r2, life = H / sp, ph = (t / life + r3) % 1;
      const y = H + 40 - ph * (H + 120), x = r * W + Math.sin(t * (1 + r4) + i) * 30 + ph * 60 * (r4 - .5);
      const a = Math.sin(ph * Math.PI) * (.5 + .5 * Math.sin(t * 9 * (1 + r) + i)) * .9, s = 1.5 + 3 * r4;
      X.globalCompositeOperation = 'lighter';
      const gr = X.createRadialGradient(x, y, 0, x, y, s * 4);
      gr.addColorStop(0, `rgba(255,190,90,${a})`); gr.addColorStop(.35, `rgba(255,110,30,${a * .5})`); gr.addColorStop(1, 'rgba(255,80,20,0)');
      X.fillStyle = gr; X.fillRect(x - s * 4, y - s * 4, s * 8, s * 8);
    } else if (kind === 'dust') {
      const x = (r * W + t * (8 + 14 * r2) + nz(t * .3 + i, 3) * 40) % W, y = (r3 * H + t * (4 - 8 * r4) + nz(t * .25 + i, 9) * 50 + H) % H;
      const a = (.18 + .3 * r2) * (.6 + .4 * Math.sin(t * 2 + i)), s = .8 + 2.2 * r4;
      X.fillStyle = `rgba(255,236,200,${a})`; X.beginPath(); X.arc(x, y, s, 0, 7); X.fill();
    } else if (kind === 'snow' || kind === 'ash') {
      const sp = (kind === 'snow' ? 70 : 45) + 90 * r2, life = H / sp, ph = (t / life + r3) % 1;
      const y = -30 + ph * (H + 60), x = r * W + Math.sin(t * (.6 + r4) + i) * 40;
      const s = (kind === 'snow' ? 1.6 : 1.2) + 3 * r4 * r4, a = (kind === 'snow' ? .55 : .4) * (.4 + .6 * r2);
      X.fillStyle = kind === 'snow' ? `rgba(240,245,255,${a})` : `rgba(150,140,130,${a})`;
      X.beginPath(); X.arc(x, y, s, 0, 7); X.fill();
    } else if (kind === 'rain') {
      const sp = 1600 + 900 * r2, life = (H + 200) / sp, ph = (t / life + r3) % 1;
      const y = -100 + ph * (H + 200), x = r * (W + 200) - 100 - ph * 120;
      X.strokeStyle = `rgba(200,215,235,${.12 + .18 * r4})`; X.lineWidth = 1.2 + r4;
      X.beginPath(); X.moveTo(x, y); X.lineTo(x - 9, y + 46); X.stroke();
    }
  }
  X.restore();
}

// ---------------------------------------------------------------- text
function fontPx(fam, wt, px) { return `${wt} ${px}px ${fam}`; }
function wrap(words, maxW, font) {
  X.font = font; const sp = X.measureText(' ').width; const lines = [[]]; let w = 0;
  for (const wd of words) {
    const ww = X.measureText(wd.w).width;
    if (lines[lines.length - 1].length && w + sp + ww > maxW) { lines.push([]); w = 0; }
    const L = lines[lines.length - 1]; if (L.length) w += sp; L.push({ ...wd, ww }); w += ww;
  }
  return { lines, sp };
}
function textShadow(blur = 22, a = .85) { X.shadowColor = `rgba(0,0,0,${a})`; X.shadowBlur = blur; X.shadowOffsetY = 3; }
function noShadow() { X.shadowColor = 'transparent'; X.shadowBlur = 0; X.shadowOffsetY = 0; }

function drawHook(t) {
  const hk = S.hook; if (!hk || t > hk.e + .4) return;
  const a = t < hk.e ? 1 : 1 - sg(t, hk.e, hk.e + .35);
  // darken the top so the headline always reads
  const g = X.createLinearGradient(0, 0, 0, 1100); g.addColorStop(0, `rgba(0,0,0,${.62 * a})`); g.addColorStop(1, 'rgba(0,0,0,0)');
  X.fillStyle = g; X.fillRect(0, 0, W, 1100);
  let px = hk.size || 88;
  let L;
  for (; px >= 56; px -= 4) { L = wrap(hk.words, 900, fontPx('Cinzel', 800, px)); if (L.lines.length <= 3) break; }
  const lh = px * 1.16, y0 = (hk.y || 560) - (L.lines.length - 1) * lh / 2;
  X.textBaseline = 'middle';
  L.lines.forEach((line, li) => {
    const tw = line.reduce((s, w) => s + w.ww, 0) + L.sp * (line.length - 1);
    let x = W / 2 - tw / 2;
    line.forEach((w, wi) => {
      const k = li * 10 + wi, appear = hk.reveal ? sg(t, w.s - .12, w.s + .12) : 1;
      const lift = (1 - sg(t, -.01, .28, out3)) * 18 * (li + 1) * .5;
      X.globalAlpha = a * appear;
      textShadow(26, .9);
      X.fillStyle = w.em ? C.gold : C.ivory;
      if (w.em) { X.shadowColor = `rgba(224,172,79,${.55 + .25 * Math.sin(t * 3)})`; X.shadowBlur = 30; X.shadowOffsetY = 0; }
      X.fillText(w.w, x, y0 + li * lh + lift);
      x += w.ww + L.sp;
    });
  });
  noShadow(); X.globalAlpha = 1;
}

function drawCaptions(t) {
  // only one caption at a time: the newest that has started (otherwise the old one lingers for a frame under the new one)
  let cur = null;
  for (const c of S.caps) if (t >= c.s - .02) cur = c;
  for (const c of cur && t <= cur.e ? [cur] : []) {
    const pop = sg(t, c.s - .02, c.s + .09, out3);
    const px = 84, font = fontPx('Cinzel', 800, px);
    const L = wrap(c.words, 820, font);
    const lh = px * 1.15, y0 = (S.capY || 1290) - (L.lines.length - 1) * lh / 2;
    X.save(); X.translate(W / 2, y0); X.scale(.9 + .1 * pop, .9 + .1 * pop); X.translate(-W / 2, -y0);
    X.textBaseline = 'middle'; X.globalAlpha = clamp(pop * 1.6);
    L.lines.forEach((line, li) => {
      const tw = line.reduce((s, w) => s + w.ww, 0) + L.sp * (line.length - 1);
      let x = W / 2 - tw / 2;
      for (const w of line) {
        const on = t >= w.s - .03;
        X.lineJoin = 'round'; X.lineWidth = 12; X.strokeStyle = 'rgba(6,5,4,.92)';
        textShadow(18, .7); X.strokeText(w.w, x, y0 + li * lh); noShadow();
        const hit = S.hammer && w.hammer && t >= S.hammer.t;
        X.fillStyle = (w.em && on) || hit ? C.gold : on ? C.ivory : 'rgba(239,230,210,.55)';
        if (hit) { X.shadowColor = 'rgba(255,190,90,.9)'; X.shadowBlur = 40 * Math.exp(-(t - S.hammer.t) / .6) + 8; }
        X.fillText(w.w, x, y0 + li * lh); noShadow();
        x += w.ww + L.sp;
      }
    });
    X.restore();
  }
  X.globalAlpha = 1;
}

function quoteAt(t) { for (const q of S.quotes || []) if (t >= q.s - .5 && t <= q.e + .6) return q; return null; }
function drawQuoteDim(t) {
  const q = quoteAt(t); if (!q) return;
  const a = sg(t, q.s - .5, q.s - .05) * (1 - sg(t, q.e + .1, q.e + .6));
  X.fillStyle = `rgba(6,5,4,${.42 * a})`; X.fillRect(0, 0, W, H);
}
function drawQuote(t) {
  const q = quoteAt(t); if (!q) return;
  const a = sg(t, q.s - .5, q.s - .05) * (1 - sg(t, q.e + .1, q.e + .6));
  // English in Cormorant italic, revealed as it is spoken; German original above in faint Fraktur; the citation below
  let px = q.words.length <= 9 ? 96 : 84, L;
  for (; px >= 54; px -= 3) { L = wrap(q.words, 860, fontPx('CormI', 600, px)); if (L.lines.length * px * 1.2 <= 640) break; }
  const lh = px * 1.2, cy = q.y || 900, y0 = cy - (L.lines.length - 1) * lh / 2;
  let dpx = 40, D;
  for (; dpx >= 28; dpx -= 2) { D = wrap((q.de || '').split(/\s+/).filter(Boolean).map(w => ({ w })), 860, fontPx('Frak', 400, dpx)); if (D.lines.length <= 4) break; }
  const dlh = dpx * 1.3, dy1 = y0 - lh * .75 - 40, dy0 = dy1 - (D.lines.length - 1) * dlh;
  X.textBaseline = 'middle';
  X.globalAlpha = a * .5; X.fillStyle = C.ivory; textShadow(14, .8);
  D.lines.forEach((line, li) => { const s = line.map(w => w.w).join(' '); X.font = fontPx('Frak', 400, dpx); X.fillText(s, W / 2 - X.measureText(s).width / 2, dy0 + li * dlh); });
  // gold rule
  X.globalAlpha = a * .8; X.fillStyle = C.gold; const rw = 120 * sg(t, q.s - .3, q.s + .4);
  X.fillRect(W / 2 - rw / 2, dy1 + dlh * .5 + 18, rw, 3);
  X.font = fontPx('CormI', 600, px);
  L.lines.forEach((line, li) => {
    const tw = line.reduce((s, w) => s + w.ww, 0) + L.sp * (line.length - 1);
    let x = W / 2 - tw / 2;
    for (const w of line) {
      const r = sg(t, w.s - .18, w.s + .12);
      X.globalAlpha = a * (.13 + .87 * r);
      const hit = S.hammer && w.hammer && t >= S.hammer.t;
      X.fillStyle = w.em || hit ? C.gold : C.ivory;
      textShadow(20, .9);
      if (hit) { X.shadowColor = 'rgba(255,190,90,.95)'; X.shadowBlur = 46 * Math.exp(-(t - S.hammer.t) / .6) + 10; X.shadowOffsetY = 0; }
      X.fillText(w.w, x, y0 + li * lh + (1 - r) * 10);
      x += w.ww + L.sp;
    }
  });
  noShadow();
  if (q.fake) {   // strike it out once it has been read
    const st = sg(t, q.e + .3, q.e + .75, out3);
    X.globalAlpha = a; X.strokeStyle = '#c8402f'; X.lineWidth = 7; X.lineCap = 'round';
    L.lines.forEach((line, li) => {
      const tw = line.reduce((s, w) => s + w.ww, 0) + L.sp * (line.length - 1), x0 = W / 2 - tw / 2 - 10;
      const p = clamp(st * L.lines.length - li);
      if (p > 0) { X.beginPath(); X.moveTo(x0, y0 + li * lh + 4); X.lineTo(x0 + (tw + 20) * p, y0 + li * lh - 2); X.stroke(); }
    });
  }
  X.globalAlpha = a * .92 * sg(t, q.s + .2, q.s + .8); X.fillStyle = q.fake ? '#e0705f' : C.gold;
  X.font = fontPx('Cinzel', 600, 30);
  const cite = '— ' + q.cite;
  const cl = wrap(cite.split(' ').map(w => ({ w })), 860, X.font).lines;
  cl.forEach((line, li) => { const s = line.map(w => w.w).join(' '); X.fillText(s, W / 2 - X.measureText(s).width / 2, y0 + (L.lines.length - 1) * lh + lh * .9 + 30 + li * 40); });
  X.globalAlpha = 1;
}

// ---------------------------------------------------------------- the hammer: cracks through the painting
let CRACKS = null;
function buildCracks(hx, hy, seed) {
  const segs = [];
  function branch(x, y, ang, len, w, depth, id) {
    let px = x, py = y, dist = 0;
    const steps = Math.max(3, Math.round(len / 24));
    for (let i = 0; i < steps; i++) {
      ang += (h2(id * 31 + i, seed) - .5) * 1.05;
      const l = len / steps * (.7 + .6 * h2(id * 17 + i, seed + 5));
      const nx = px + Math.cos(ang) * l, ny = py + Math.sin(ang) * l;
      segs.push({ x1: px, y1: py, x2: nx, y2: ny, w: w * (1 - i / steps * .7), d: (Math.hypot(px - hx, py - hy) + dist * .2) });
      if (depth < 2 && h2(id * 7 + i, seed + 9) < .18) branch(nx, ny, ang + (h2(id + i, seed + 3) - .5) * 1.8, len * .45, w * .55, depth + 1, id * 13 + i + 1);
      px = nx; py = ny; dist += l;
    }
  }
  const n = 8;
  for (let k = 0; k < n; k++) branch(hx, hy, k / n * Math.PI * 2 + h2(k, seed) * .5, 330 + 620 * h2(k, seed + 1), 5.5, 0, k + 1);
  return segs;
}
function drawHammer(t) {
  const hm = S.hammer; if (!hm || t < hm.t) return;
  const dt = t - hm.t;
  if (!CRACKS) CRACKS = buildCracks(hm.x, hm.y, 7);
  const grow = 1300 * out3(clamp(dt / .16)), fade = 1 - sg(t, hm.t + 1.1, hm.t + 2.0);
  if (fade > 0) {
    X.save(); X.lineCap = 'round'; X.lineJoin = 'round';
    const vis = CRACKS.filter(c => c.d <= grow);
    for (const [lo, hi] of [[0, 2.5], [2.5, 4.5], [4.5, 99]]) {          // dark fissures, three widths
      const p = new Path2D();
      for (const c of vis) if (c.w > lo && c.w <= hi) { p.moveTo(c.x1, c.y1); p.lineTo(c.x2, c.y2); }
      X.globalAlpha = fade * .92; X.strokeStyle = 'rgb(6,4,3)'; X.lineWidth = (lo + Math.min(hi, 7)) * .75 + 1.5; X.stroke(p);
    }
    const core = new Path2D();                                            // molten light inside them
    for (const c of vis) { core.moveTo(c.x1, c.y1); core.lineTo(c.x2, c.y2); }
    const heat = .12 + .88 * Math.exp(-dt / .45);
    X.globalAlpha = fade * heat; X.strokeStyle = 'rgb(255,196,110)'; X.lineWidth = 1.8;
    X.shadowColor = 'rgba(255,150,50,1)'; X.shadowBlur = 14; X.stroke(core); X.stroke(core);
    X.shadowBlur = 0; X.shadowColor = 'transparent';
    // glow from inside the cracks right after the blow
    const gl2 = Math.exp(-dt / .35);
    X.globalCompositeOperation = 'lighter'; X.globalAlpha = .55 * gl2;
    const rg = X.createRadialGradient(hm.x, hm.y, 0, hm.x, hm.y, 520);
    rg.addColorStop(0, 'rgba(255,200,120,1)'); rg.addColorStop(.3, 'rgba(255,140,60,.35)'); rg.addColorStop(1, 'rgba(255,100,40,0)');
    X.fillStyle = rg; X.fillRect(0, 0, W, H);
    X.restore();
  }
  // dust burst
  X.save();
  for (let i = 0; i < 90; i++) {
    const a = h2(i, 41) * 7, sp = 300 + 900 * h2(i, 42), dd = sp * (1 - Math.exp(-dt / .45)) * .9;
    const x = hm.x + Math.cos(a) * dd, y = hm.y + Math.sin(a) * dd + 260 * dt * dt;
    const al = (1 - clamp(dt / 1.4)) * (.35 + .4 * h2(i, 43));
    if (al <= 0) continue;
    X.fillStyle = `rgba(225,205,175,${al})`; X.beginPath(); X.arc(x, y, 1.5 + 3 * h2(i, 44), 0, 7); X.fill();
  }
  X.restore();
  // flash
  const fl = Math.exp(-dt / .06) * .55;
  if (fl > .01) { X.fillStyle = `rgba(255,244,225,${fl})`; X.fillRect(0, 0, W, H); }
}

function drawBrand(t) {
  const a = sg(t, S.duration - 1.5, S.duration - .9);
  if (a <= 0) return;
  X.globalAlpha = a * .85; X.fillStyle = C.gold; X.textBaseline = 'middle';
  X.font = fontPx('Cinzel', 700, 30);
  const s = S.brand.toUpperCase().split('').join(String.fromCharCode(8202));
  X.fillText(s, W / 2 - X.measureText(s).width / 2, 1450);
  X.fillRect(W / 2 - 40, 1490, 80, 2);
  X.globalAlpha = 1;
}

// ---------------------------------------------------------------- frame
function shake(t) {
  const hm = S.hammer; if (!hm || t < hm.t) return [0, 0];
  const k = Math.exp(-(t - hm.t) / .16) * 26;
  return [nz(t * 40, 1) * k, nz(t * 40, 2) * k];
}
// one shot's picture: a painting (WebGL) or a drawn scene (toon.js, toon_sets.js). Text, hammer and particles on top are the same.
function layer(k, t) { if (S.shots[k].type) return toonShot(k, t); paintShot(k, t); return GC; }
function draw(t) {
  T = t;
  const k = shotAt(t), sh = S.shots[k];
  X.setTransform(1, 0, 0, 1, 0, 0);
  X.fillStyle = '#000'; X.fillRect(0, 0, W, H);
  const [sx, sy] = shake(t);
  X.setTransform(1, 0, 0, 1, sx, sy);
  const tr = sh.tr || 'fade', fd = tr === 'black' ? .5 : .38;
  if (k > 0 && tr !== 'cut' && t < sh.s + fd) {
    const u = sg(t, sh.s, sh.s + fd);
    if (tr === 'black') {
      if (u < .5) { X.drawImage(layer(k - 1, t), -10, -10, W + 20, H + 20); X.fillStyle = `rgba(0,0,0,${u * 2})`; X.fillRect(0, 0, W, H); }
      else { X.drawImage(layer(k, t), -10, -10, W + 20, H + 20); X.fillStyle = `rgba(0,0,0,${(1 - u) * 2})`; X.fillRect(0, 0, W, H); }
    } else {
      X.drawImage(layer(k - 1, t), -10, -10, W + 20, H + 20);
      const top = layer(k, t); X.globalAlpha = u; X.drawImage(top, -10, -10, W + 20, H + 20); X.globalAlpha = 1;
    }
  } else { X.drawImage(layer(k, t), -10, -10, W + 20, H + 20); }
  const fadeIn = k > 0 && t < sh.s + .5 ? sg(t, sh.s, sh.s + .5) : 1;
  if (k > 0 && t < sh.s + .5) particles(S.shots[k - 1].fx, t, k - 1 + 11, 1 - fadeIn);
  particles(sh.fx, t, k + 11, fadeIn);
  drawQuoteDim(t);
  drawHammer(t);
  drawQuote(t);
  if (!quoteAt(t)) drawCaptions(t);
  drawHook(t);
  drawBrand(t);
  X.setTransform(1, 0, 0, 1, 0, 0);
}

// ---------------------------------------------------------------- API used by pipeline/stage.py
async function boot(spec) {
  S = spec; CRACKS = null;
  for (const sh of S.shots) if (sh.type && !sh.fx) { const q = SETS[sh.set] || SETS.void; sh.fx = /map|slam/.test(sh.type) ? 'none' : /insert|hands/.test(sh.type) ? 'dust' : q.fx || (q.dust ? 'dust' : 'none'); }
  if (S.shots.every(sh => sh.type)) { draw(0); return true; }      // drawn scenes need no WebGL and no picture files
  if (!PROG) glInit();
  IMG = await Promise.all(S.shots.map(async sh => {
    const [i, d] = await Promise.all([loadImg(sh.img), loadImg(sh.dep)]);
    return { i: tex(i), d: tex(d) };
  }));
  draw(0);
  return true;
}
function seek(t) {
  if (PROG && gl.isContextLost()) throw new Error('WebGL context lost (out of memory?)');
  draw(t);
  if (PROG && gl.isContextLost()) throw new Error('WebGL context lost (out of memory?)');
  return true;
}
function sfxList() { return []; }
function audit() { return []; }
