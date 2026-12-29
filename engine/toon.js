'use strict';
// "Detailed Animation" look, part 1: the drawing kit and the cast. Cel-vector: near-black outline on every shape, flat fill, exactly one
// shadow tone. Everything is drawn in code and is a pure function of time (like paint.js, whose helpers clamp/lerp/sg/h2/nz it uses).
const OL = '#1a1410';
const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const shade = (h, k = .72, tint = [18, 26, 46], a = .16) => 'rgb(' + hex(h).map((v, i) => Math.round((v * k) * (1 - a) + tint[i] * a)).join(',') + ')';
const lite = (h, k = .35) => 'rgb(' + hex(h).map(v => Math.round(v + (255 - v) * k)).join(',') + ')';

// ---- paths
function poly(pts) { const p = new Path2D(); pts.forEach(([x, y], i) => i ? p.lineTo(x, y) : p.moveTo(x, y)); p.closePath(); return p; }
function ell(x, y, rx, ry = rx, rot = 0) { const p = new Path2D(); p.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2); return p; }
function rr(x, y, w, h, r = 8) { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; }
function blob(pts, k = .5) {          // smooth closed curve through the points
  const p = new Path2D(), n = pts.length, at = i => pts[(i + n) % n];
  p.moveTo(...pts[0]);
  for (let i = 0; i < n; i++) {
    const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2);
    p.bezierCurveTo(b[0] + (c[0] - a[0]) * k / 3, b[1] + (c[1] - a[1]) * k / 3, c[0] - (d[0] - b[0]) * k / 3, c[1] - (d[1] - b[1]) * k / 3, c[0], c[1]);
  }
  p.closePath(); return p;
}
const SP = s => new Path2D(s);
// ---- the cel fill: outline, flat colour, one crescent of shadow on the side away from the light
function cel(c, p, fill, o = {}) {
  const w = o.w ?? 5;
  c.fillStyle = fill; c.fill(p);
  if (o.sh !== 0) {
    const [dx, dy] = o.sh || [-16, -10];
    c.save(); c.clip(p);
    const q = new Path2D(); q.rect(-6000, -6000, 12000, 12000); q.addPath(p, new DOMMatrix([1, 0, 0, 1, dx, dy]));
    c.fillStyle = o.shc || (fill[0] === '#' ? shade(fill, o.k) : 'rgba(10,8,20,.3)'); c.fill(q, 'evenodd');
    if (o.hl) { const r = new Path2D(); r.rect(-6000, -6000, 12000, 12000); r.addPath(p, new DOMMatrix([1, 0, 0, 1, -dx * .5, -dy * .5])); c.fillStyle = o.hl; c.fill(r, 'evenodd'); }
    c.restore();
  }
  if (w) { c.strokeStyle = o.ol || OL; c.lineWidth = w; c.lineJoin = 'round'; c.lineCap = 'round'; c.stroke(p); }
}
function ln(c, d, w = 4, col = OL) { c.strokeStyle = col; c.lineWidth = w; c.lineCap = 'round'; c.lineJoin = 'round'; c.stroke(typeof d === 'string' ? SP(d) : d); }
function limb(c, pts, w, col, lw = 4) {
  const p = new Path2D(); pts.forEach(([x, y], i) => i ? p.lineTo(x, y) : p.moveTo(x, y));
  c.lineCap = 'round'; c.lineJoin = 'round';
  c.strokeStyle = OL; c.lineWidth = w + lw * 2; c.stroke(p);
  c.strokeStyle = shade(col); c.lineWidth = w; c.stroke(p);
  c.save(); c.translate(-w * .13, -w * .06); c.strokeStyle = col; c.lineWidth = w * .72; c.stroke(p); c.restore();
}

// ---- the cast (original drawings; Nietzsche from the features everyone knows from his photographs)
const CAST = {
  nietzsche: { skin: '#e0b48a', hair: '#3b281a', hs: 'swept', fc: 'walrus', brow: 1.45, out: 'frock', col: '#39404f', col2: '#efe6d2', tie: '#7a2c28' },
  professor: { skin: '#e6bd95', hair: '#4a3220', hs: 'swept', fc: 'stache', brow: 1.2, out: 'frock', col: '#5a4636', col2: '#efe6d2', tie: '#2e4a52', spec: 1 },
  boy: { skin: '#f1c9a0', hair: '#5a3a22', hs: 'short', fc: '', brow: .8, out: 'sailor', col: '#4f7fb5', col2: '#efe6d2', young: 1 },
  you: { skin: '#d9a57c', hair: '#2a1d16', hs: 'messy', fc: '', brow: 1, out: 'hoodie', col: '#4d6f7a', col2: '#d8cdb8', young: 1 },
  you_woman: { skin: '#c98d62', hair: '#1f1512', hs: 'long', fc: '', brow: .8, out: 'hoodie', col: '#8a4a4f', col2: '#e2d6c0', fem: 1 },
  lou: { skin: '#f1cba6', hair: '#8a5a30', hs: 'updo', fc: '', brow: .8, out: 'dress', col: '#3f3a4d', col2: '#efe6d2', fem: 1 },
  sister: { skin: '#eac3a0', hair: '#2f221a', hs: 'updo', fc: '', brow: 1.1, out: 'dress', col: '#2f3f3a', col2: '#efe6d2', fem: 1 },
  mother: { skin: '#e6bd9a', hair: '#54402f', hs: 'updo', fc: '', brow: .8, out: 'dress', col: '#6b4a52', col2: '#efe6d2', fem: 1 },
  wagner: { skin: '#e2b592', hair: '#8f8578', hs: 'beret', fc: 'sideburns', brow: 1.2, out: 'frock', col: '#5c2f3a', col2: '#e8d7a8', tie: '#c79a3f' },
  schopenhauer: { skin: '#e4bd9c', hair: '#d9d4c8', hs: 'tufts', fc: 'sideburns', brow: 1.4, out: 'frock', col: '#2f2f33', col2: '#efe6d2', tie: '#efe6d2' },
  zarathustra: { skin: '#c08a5e', hair: '#6e6458', hs: 'long', fc: 'beard', brow: 1.4, out: 'robe', col: '#8a6a3f', col2: '#c9a86a' },
  priest: { skin: '#dfb491', hair: '#8b8378', hs: 'short', fc: '', brow: 1.2, out: 'priest', col: '#26242a', col2: '#f3ecdc' },
  soldier: { skin: '#d9a883', hair: '#4a3524', hs: 'pickel', fc: 'stache', brow: 1.1, out: 'uniform', col: '#3b4a66', col2: '#b3262e' },
  man: { skin: '#dcae88', hair: '#6b4a2c', hs: 'bowler', fc: 'stache', brow: 1.1, out: 'frock', col: '#6a5a48', col2: '#efe6d2', tie: '#35506b' },
  woman: { skin: '#ecc5a0', hair: '#5f3a24', hs: 'updo', fc: '', brow: .8, out: 'dress', col: '#7a5a38', col2: '#efe6d2', fem: 1 },
  friend: { skin: '#a8714a', hair: '#1c1512', hs: 'short', fc: '', brow: 1.1, out: 'hoodie', col: '#b0813c', col2: '#e2d6c0', young: 1 },
  shadow: { skin: '#17131c', hair: '#0d0a12', hs: 'hood', fc: '', brow: 1.2, out: 'robe', col: '#1b1622', col2: '#2a2233', dark: 1 },
};
//            eye open, inner brow dy, brow lift, mouth curve (+ smile), mouth open
const MOOD = {
  calm: [.8, 0, 0, 0, 0], sad: [.62, -15, 2, -13, 0], angry: [.6, 17, 6, -10, 0], afraid: [1.3, -17, -12, -6, 1], tired: [.42, -6, 6, -7, 0],
  wonder: [1.18, -5, -13, 5, .5], proud: [.62, 6, 0, 8, 0], smile: [.72, -3, -4, 15, 0], stern: [.66, 11, 4, -4, 0],
};

function hairFront(c, ch, lw) {
  const H = ch.hair, o = { w: lw, sh: [-20, -12] }, st = (d, w = lw * .55) => ln(c, d, w, shade(H, .5));
  switch (ch.hs) {
    case 'swept':
      cel(c, blob([[-150, 36], [-172, -60], [-160, -168], [-84, -246], [16, -262], [110, -240], [168, -160], [174, -56], [150, 36], [136, -34], [124, -104], [70, -150], [-10, -162], [-86, -138], [-126, -84], [-136, -20]]), H, o);
      st('M-126 -92C-130 -160 -90 -210 -40 -236M-84 -138C-80 -190 -30 -226 24 -246M-10 -160C10 -200 50 -226 92 -232M70 -148C100 -170 130 -180 150 -176M122 -100C146 -110 156 -100 166 -80'); break;
    case 'short': case 'pickel': case 'bowler': case 'beret':
      cel(c, blob([[-146, 24], [-160, -70], [-132, -172], [-40, -220], [60, -216], [138, -166], [160, -70], [146, 24], [132, -46], [118, -104], [40, -126], [-30, -150], [-96, -110], [-130, -50]]), H, o);
      st('M-30 -148C0 -180 60 -196 110 -176M-94 -112C-90 -160 -60 -188 -20 -204'); break;
    case 'messy':
      cel(c, poly([[-150, 30], [-168, -70], [-188, -120], [-140, -150], [-150, -216], [-88, -204], [-70, -264], [-14, -222], [40, -270], [70, -214], [138, -232], [136, -160], [190, -130], [162, -70], [150, 30], [134, -46], [110, -110], [84, -72], [44, -128], [6, -76], [-34, -132], [-66, -78], [-104, -118], [-130, -50]]), H, o);
      st('M-88 -200L-66 -130M-14 -218L10 -130M70 -212L74 -130M134 -160L116 -112'); break;
    case 'updo':
      cel(c, blob([[-146, 30], [-162, -80], [-120, -182], [0, -222], [120, -182], [162, -80], [146, 30], [130, -36], [96, -104], [20, -146], [-20, -146], [-96, -104], [-130, -36]]), H, o);
      st('M0 -146C-60 -140 -110 -100 -134 -40M0 -146C60 -140 110 -100 134 -40M0 -148L0 -218'); break;
    case 'long':
      cel(c, blob([[-150, 120], [-172, -60], [-128, -180], [0, -222], [128, -180], [172, -60], [150, 120], [130, 10], [104, -90], [12, -150], [-12, -150], [-104, -90], [-130, 10]]), H, o);
      st('M0 -150C-70 -130 -120 -70 -136 20M0 -150C70 -130 120 -70 136 20'); break;
    case 'tufts':
      for (const s of [-1, 1]) cel(c, poly([[s * 130, 40], [s * 210, 6], [s * 178, -26], [s * 226, -70], [s * 176, -90], [s * 196, -146], [s * 134, -128], [s * 124, -50]]), H, o); break;
    case 'hood':
      cel(c, SP('M-150 240C-230 60 -220 -170 0 -268C220 -170 230 60 150 240L116 180C150 40 130 -110 0 -150C-130 -110 -150 40 -116 180Z'), ch.col, o); break;
  }
  if (ch.hs === 'beret') { cel(c, blob([[-172, -112], [-196, -190], [-90, -262], [70, -278], [196, -222], [186, -142], [60, -152], [-60, -138]]), '#2b2430', o); }
  if (ch.hs === 'bowler') { cel(c, SP('M-128 -130C-140 -300 140 -300 128 -130Z'), '#2e2a2a', o); cel(c, blob([[-206, -128], [-120, -152], [120, -152], [206, -128], [120, -104], [-120, -104]]), '#2e2a2a', o); }
  if (ch.hs === 'pickel') {
    cel(c, SP('M-150 -96C-160 -270 160 -270 150 -96Z'), '#2a2d36', o); cel(c, poly([[-12, -222], [0, -330], [12, -222]]), '#d9a945', o);
    cel(c, SP('M-168 -84Q0 -140 168 -84Q0 -108 -168 -84Z'), '#2a2d36', o); cel(c, poly([[-44, -178], [0, -204], [44, -178], [30, -132], [0, -118], [-30, -132]]), '#d9a945', o);
  }
}
function hairBack(c, ch, lw) {
  if (ch.hs === 'long') cel(c, blob([[-168, -60], [-196, 120], [-176, 300], [-90, 330], [90, 330], [176, 300], [196, 120], [168, -60], [0, -200]]), ch.hair, { w: lw });
  if (ch.hs === 'updo') cel(c, ell(0, -232, 76, 62), ch.hair, { w: lw });
}

// Head in its own units: 400 tall, centre at 0,0. o: turn -1..1, tilt rad, mood, blink 0..1, look [x,y], lw line width, simple
function head(c, ch, o = {}) {
  const lw = o.lw ?? 5, m = MOOD[o.mood] || MOOD.calm, tx = (o.turn || 0) * 30, j = ch.fem ? .86 : ch.young ? .93 : 1, ink = ch.dark ? '#000' : OL;
  c.save(); c.rotate(o.tilt || 0);
  if (o.back) {
    hairBack(c, ch, lw);
    for (const s of [-1, 1]) cel(c, ell(s * 146, 22, 22, 38), ch.skin, { w: lw });
    cel(c, blob([[-150, 70], [-172, -60], [-140, -190], [0, -246], [140, -190], [172, -60], [150, 70], [90, 150], [0, 168], [-90, 150]]), ch.hs === 'hood' || ch.hs === 'tufts' ? ch.col : ch.hair, { w: lw, sh: [-34, -18] });
    ln(c, 'M-90 130C-120 20 -100 -110 -20 -200M0 150C-10 20 10 -100 40 -200M90 130C110 30 100 -90 80 -170', lw * .5, shade(ch.hair, .5));
    c.restore(); return;
  }
  if (!o.nohb) hairBack(c, ch, lw);
  for (const s of [-1, 1]) { const e = s * 144 - tx * .5; cel(c, ell(e, 22, 24, 42, s * .12), ch.skin, { w: lw }); if (!o.simple) ln(c, `M${e + s * 6} 4Q${e + s * 14} 22 ${e - s * 2} 40`, lw * .5, shade(ch.skin, .5)); }
  const face = SP(`M-140 -70C-152 10 -142 72 ${-120 * j} 126Q${-100 * j} 174 ${-46 * j} 202Q0 216 ${46 * j} 202Q${100 * j} 174 ${120 * j} 126C142 72 152 10 140 -70C138 -196 -138 -196 -140 -70Z`);
  c.fillStyle = ch.skin; c.fill(face);
  c.save(); c.clip(face);                                 // the shaded side of the face, cut along brow, cheekbone and jaw
  c.fillStyle = shade(ch.skin, .74); c.beginPath();
  (ch.fem || ch.young ? [[170, -220], [170, 230], [40, 230], [92, 150], [112, 70], [104, -10], [122, -80], [100, -200]]
    : [[170, -220], [170, 230], [-6, 230], [30, 186], [64, 132], [58, 84], [104, 44], [84, 14], [100, -34], [116, -80], [84, -200]]).forEach(([x, y], i) => i ? c.lineTo(x + tx, y) : c.moveTo(x + tx, y));
  c.fill();
  c.fillRect(-150, -150, 300, 26);                        // shadow under the hairline
  c.restore();
  c.strokeStyle = ink; c.lineWidth = lw; c.lineJoin = 'round'; c.stroke(face);
  if (!ch.dark) {
    for (const s of [-1, 1]) {                            // eyes
      const ex = s * 62 + tx, ey = -6, open = m[0] * (1 - (o.blink || 0)) * (ch.young || ch.fem ? 1.15 : 1), [lx, ly] = o.look || [0, 0];
      if (open > .16) {
        const al = SP(`M${ex - 34} ${ey + 5}Q${ex - 4 * s} ${ey - 30 * open} ${ex + 34} ${ey + 3}Q${ex} ${ey + 22 * open} ${ex - 34} ${ey + 5}Z`);
        c.fillStyle = '#f4ebd9'; c.fill(al); c.save(); c.clip(al);
        c.fillStyle = 'rgba(40,24,30,.28)'; c.fillRect(ex - 40, ey - 34, 80, 24 * open + 8);
        c.fillStyle = o.eye || '#3a2a20'; c.beginPath(); c.arc(ex + lx * 13, ey - 2 + ly * 7, 15, 0, 7); c.fill();
        c.fillStyle = '#0c0807'; c.beginPath(); c.arc(ex + lx * 13, ey - 2 + ly * 7, 7.5, 0, 7); c.fill();
        c.fillStyle = '#fff'; c.beginPath(); c.arc(ex + lx * 13 - 5, ey - 8 + ly * 7, 4.6, 0, 7); c.fill(); c.restore();
        ln(c, `M${ex - 36} ${ey + 6}Q${ex - 4 * s} ${ey - 31 * open} ${ex + 36} ${ey + 3}`, lw * 1.35);
        if (!o.simple) { ln(c, `M${ex - 20} ${ey + 20 * open}Q${ex} ${ey + 25 * open} ${ex + 20} ${ey + 18 * open}`, lw * .45, shade(ch.skin, .45)); ln(c, `M${ex - 28} ${ey - 22 * open - 8}Q${ex} ${ey - 40 * open - 6} ${ex + 28} ${ey - 22 * open - 8}`, lw * .45, shade(ch.skin, .5)); }
      } else ln(c, `M${ex - 34} ${ey + 4}Q${ex} ${ey + 16} ${ex + 34} ${ey + 4}`, lw * 1.3);
      if (!o.simple && !ch.young && !ch.fem) ln(c, `M${ex - 24} ${ey + 34}Q${ex + 2} ${ey + 44} ${ex + 24} ${ey + 32}`, lw * .5, shade(ch.skin, .5));
      if (ch.fem) ln(c, `M${ex + s * 34} ${ey + 2}l${s * 13} -9`, lw);
      const b = 10 * ch.brow, by = ey - 44 + m[2];        // brows carry most of the feeling
      cel(c, poly([[ex - s * 34, by + m[1] - b * .6], [ex + s * 8, by - 9 - b * .7], [ex + s * 46, by + 6], [ex + s * 8, by - 9 + b * .8], [ex - s * 32, by + m[1] + b]]), shade(ch.hair, .9), { w: lw * .5, sh: 0 });
    }
    if (m[1] > 8 && !o.simple) ln(c, `M${tx - 9} -58l4 24M${tx + 9} -58l-4 24`, lw * .5, shade(ch.skin, .45));
    const nx = tx * 1.5;                                  // nose: one line and one shadow
    c.fillStyle = shade(ch.skin, .74); c.fill(SP(`M${nx + 6} -20L${nx + (ch.fem || ch.young ? 20 : 30)} 64L${nx - 4} 70Z`));
    ln(c, ch.fem || ch.young ? `M${nx + 8} 34Q${nx + 24} 62 ${nx + 2} 66` : `M${nx + 10} -26L${nx + 14} 18Q${nx + 40} 60 ${nx + 22} 72Q${nx + 6} 78 ${nx - 18} 68`, lw * .85);
    if (ch.fc !== 'walrus') {                             // mouth
      const my = 124, cv = m[3], w = 40 - Math.abs(tx) * .2;
      if (m[4]) { const mo = ell(tx, my + 4, 22, 10 + 14 * m[4]); c.fillStyle = '#3a1512'; c.fill(mo); ln(c, mo, lw * .8); }
      else ln(c, `M${tx - w} ${my - cv * .7}Q${tx} ${my + cv} ${tx + w} ${my - cv * .7}`, lw * 1.05);
      if (!o.simple) ln(c, `M${tx - 16} ${my + 24}Q${tx} ${my + 30} ${tx + 16} ${my + 24}`, lw * .5, shade(ch.skin, .5));
      if (ch.fem) { c.fillStyle = 'rgba(150,50,50,.35)'; c.fill(ell(tx, my + 3, w * .7, 8)); }
    }
  } else { const g = .7 + .3 * Math.sin((o.t || 0) * 5); for (const s of [-1, 1]) { c.save(); c.shadowColor = '#ff7a1f'; c.shadowBlur = 40; c.fillStyle = `rgba(255,170,70,${g})`; c.fill(SP(`M${s * 28} 6L${s * 92} -18L${s * 74} 14Z`)); c.restore(); } }
  if (ch.fc === 'walrus') {                               // the moustache
    const s = Math.sin((o.t || 0) * 1.6) * 2;
    cel(c, blob([[tx, 70], [tx + 50, 74], [tx + 104, 108], [tx + 118 + s, 158], [tx + 92, 172 + s], [tx + 54, 156], [tx + 16, 160], [tx, 152], [tx - 16, 160], [tx - 54, 156], [tx - 92, 172 + s], [tx - 118 - s, 158], [tx - 104, 108], [tx - 50, 74]], .7), ch.hair, { w: lw, sh: [-10, -14], hl: lite(ch.hair, .16) });
    ln(c, `M${tx} 78L${tx} 146M${tx + 26} 84Q${tx + 40} 120 ${tx + 34} 150M${tx - 26} 84Q${tx - 40} 120 ${tx - 34} 150M${tx + 56} 90Q${tx + 84} 124 ${tx + 80} 156M${tx - 56} 90Q${tx - 84} 124 ${tx - 80} 156`, lw * .5, shade(ch.hair, .5));
  }
  if (ch.fc === 'stache') cel(c, blob([[tx, 84], [tx + 44, 94], [tx + 78, 116], [tx + 40, 118], [tx, 108], [tx - 40, 118], [tx - 78, 116], [tx - 44, 94]]), ch.hair, { w: lw * .8, sh: [-6, -8] });
  if (ch.fc === 'sideburns') for (const s of [-1, 1]) cel(c, blob([[s * 144, -40], [s * 116, 20], [s * 96, 110], [s * 78, 176], [s * 116, 176], [s * 146, 110], [s * 158, 20]]), ch.hair, { w: lw });
  if (ch.fc === 'beard') { cel(c, blob([[-140, 10], [-116, 90], [-60, 106], [tx, 96], [60, 106], [116, 90], [140, 10], [150, 130], [104, 280], [20, 400], [-60, 330], [-140, 210]]), ch.hair, { w: lw, sh: [-30, -14] }); ln(c, `M${tx - 30} 136Q${tx} 128 ${tx + 30} 136`, lw); ln(c, 'M-80 170Q-60 260 -20 340M0 170Q10 260 10 360M80 160Q70 250 40 330', lw * .5, shade(ch.hair, .5)); }
  if (ch.spec) for (const s of [-1, 1]) { ln(c, ell(s * 62 + tx, -4, 44, 36), lw * .8, '#c9a24a'); ln(c, `M${tx - 18} -8Q${tx} -18 ${tx + 18} -8`, lw * .8, '#c9a24a'); }
  hairFront(c, ch, lw);
  c.restore();
}

// Chest-up, head at 0,0 (same units as head). Breathes, blinks, looks around.
function bust(c, name, o = {}) {
  const ch = CAST[name] || CAST.you, t = o.t || 0, sd = o.seed || 1, br = Math.sin(t * 1.7 + sd) * 5, f = { sh: [-34, -16] };
  const per = 3.4 + h2(sd, 5) * 1.4, ph = (t + sd * 1.3) % per, blink = ph < .16 ? Math.sin(ph / .16 * Math.PI) : 0;
  const glance = nz(t * .55 + sd * 3, 4), turn = clamp((o.turn || 0) + nz(t * .4 + sd, 7) * .22, -1, 1);
  c.save(); c.translate(0, br); hairBack(c, ch, o.lw ?? 5);
  if (ch.out === 'hoodie') cel(c, blob([[-176, 150], [-236, 240], [-190, 330], [190, 330], [236, 240], [176, 150], [0, 110]]), ch.col, f);
  const body = ch.fem ? SP('M-70 236C-150 262 -262 280 -292 360C-330 480 -340 760 -344 1300V2400H344V1300C340 760 330 480 292 360C262 280 150 262 70 236Z')
    : SP('M-80 232C-170 270 -320 288 -372 376C-420 500 -436 780 -440 1300V2400H440V1300C436 780 420 500 372 376C320 288 170 270 80 232Z');
  if (ch.out === 'dress' && ch.fem) for (const s of [-1, 1]) cel(c, blob([[s * 190, 280], [s * 340, 300], [s * 400, 440], [s * 350, 560], [s * 240, 500]]), ch.col, f);
  cel(c, body, ch.col, f);
  const neck = SP(ch.fem ? 'M-52 110L-54 256Q0 300 54 256L52 110Z' : 'M-72 110L-78 256Q0 306 78 256L72 110Z');
  cel(c, neck, ch.skin, { sh: 0 }); c.save(); c.clip(neck); c.fillStyle = shade(ch.skin, .66); c.fill(SP('M-90 100L-90 200Q0 268 90 206L90 100Z')); c.restore();
  switch (ch.out) {
    case 'frock':
      cel(c, SP('M-80 236L0 320L80 236L108 300L60 620L-60 620L-108 300Z'), ch.col2, { sh: [-24, -6] });
      cel(c, SP('M-84 224L-104 300L-22 330L-4 286Z'), ch.col2, f); cel(c, SP('M84 224L104 300L22 330L4 286Z'), ch.col2, f);
      cel(c, blob([[-46, 292], [0, 306], [46, 292], [62, 336], [22, 344], [44, 470], [0, 520], [-44, 470], [-22, 344], [-62, 336]]), ch.tie, f);
      cel(c, SP('M-60 620L-52 520L52 520L60 620L92 1300V2400H-92V1300Z'), shade(ch.col, .8), { sh: 0 });
      cel(c, SP('M-100 250L-214 330L-176 430L-222 470L-40 900L-34 700Z'), ch.col, { sh: [-18, -10], hl: lite(ch.col, .16) }); cel(c, SP('M100 250L214 330L176 430L222 470L40 900L34 700Z'), ch.col, { sh: [-18, -10] });
      break;
    case 'hoodie':
      cel(c, SP('M-86 226Q0 330 86 226L128 268Q60 410 0 414Q-60 410 -128 268Z'), ch.col, f);
      ln(c, `M-44 372Q-52 470 ${-46 + Math.sin(t * 1.3) * 5} 560M44 372Q54 470 ${50 + Math.sin(t * 1.3 + 1) * 5} 540`, 9); ln(c, `M-44 372Q-52 470 ${-46 + Math.sin(t * 1.3) * 5} 560M44 372Q54 470 ${50 + Math.sin(t * 1.3 + 1) * 5} 540`, 4, ch.col2); break;
    case 'dress':
      cel(c, SP('M-62 190Q0 236 62 190L74 276Q0 330 -74 276Z'), ch.col2, f); ln(c, 'M-60 216Q0 262 60 216', 3, shade(ch.col2, .6));
      cel(c, ell(0, 306, 20, 24), '#b3262e', { sh: [-6, -6] }); ln(c, 'M0 340L0 900M-120 330Q-70 520 -60 900M120 330Q70 520 60 900', 4, shade(ch.col, .55)); break;
    case 'robe':
      cel(c, SP('M-96 210Q-30 420 -10 700L-190 900L-250 330Z'), ch.col2, f); cel(c, SP('M96 210Q30 420 -10 700L190 900L250 330Z'), ch.col2, f);
      ln(c, 'M-300 420Q-240 700 -260 1000M300 420Q250 700 270 1000', 5, shade(ch.col, .5)); break;
    case 'sailor':
      cel(c, SP('M-84 226L-210 330L-120 470L0 390L120 470L210 330L84 226L0 330Z'), ch.col2, f); ln(c, 'M-180 336L-114 436L0 366L114 436L180 336', 5, '#2c4c74'); cel(c, SP('M-40 384L40 384L22 520L0 500L-22 520Z'), '#b3262e', f); break;
    case 'uniform':
      cel(c, SP('M-88 206Q0 256 88 206L100 286Q0 338 -100 286Z'), ch.col2, f); for (let i = 0; i < 6; i++) cel(c, ell(0, 380 + i * 90, 16), '#d9a945', { sh: [-5, -5], w: 4 });
      for (const s of [-1, 1]) cel(c, blob([[s * 220, 300], [s * 372, 350], [s * 360, 400], [s * 214, 350]]), '#d9a945', f); break;
    case 'priest': cel(c, SP('M-86 206Q0 260 86 206L94 284Q0 336 -94 284Z'), ch.col, f); cel(c, SP('M-30 238L30 238L34 306L-34 306Z'), ch.col2, f); break;
  }
  c.save(); c.translate(0, Math.sin(t * 1.7 + sd + .5) * 2.5);
  head(c, ch, { t, turn, tilt: (o.tilt || 0) + nz(t * .33 + sd, 9) * .035, mood: o.mood, blink, look: [clamp((o.look || 0) + glance * .5, -1, 1), (o.lookY || 0)], lw: o.lw, nohb: 1 });
  c.restore(); c.restore();
}

// Whole figure. x,y = feet, h = height. pose: arms [upper, fore] in degrees from hanging down, outwards; legs likewise.
const POSE = {
  stand: { L: [9, 5], R: [9, 5], l: [4, 2], r: [4, 2] }, walk: { walk: 1, L: [6, 4], R: [6, 4], l: [3, 2], r: [3, 2] },
  think: { L: [14, -62], R: [-12, -172], l: [4, 2], r: [4, 2], hd: .06 }, arms_up: { L: [146, 168], R: [146, 168], l: [10, 6], r: [10, 6], hd: -.04 },
  reach: { L: [12, 6], R: [96, 108], l: [6, 3], r: [8, 4] }, hold: { L: [10, 6], R: [30, 112], l: [5, 2], r: [5, 2] },
  slump: { L: [4, -4], R: [4, -4], l: [3, 2], r: [3, 2], hd: .12, drop: .016 }, despair: { L: [100, -112], R: [100, -112], l: [5, 2], r: [5, 2], hd: .08, drop: .012 },
  kneel: { L: [10, -40], R: [10, -40], sit: 1, hd: .1 }, sit: { L: [14, -30], R: [14, -30], sit: 1 }, write: { L: [26, -48], R: [30, -60], sit: 1, hd: .1 },
  balance: { L: [84, 96], R: [92, 84], l: [2, -3], r: [2, -3], bal: 1 }, strike: { L: [120, 160], R: [128, 176], l: [14, 8], r: [14, 8], strike: 1 },
};
function fig(c, name, o) {
  const ch = CAST[name] || CAST.you, P = POSE[o.pose] || POSE.stand, H = o.h, t = o.t || 0, sd = o.seed || 1, R = Math.PI / 180, lw = o.lw ?? clamp(H * .0062, 3, 6);
  c.save(); c.translate(o.x, o.y); if (o.flip) c.scale(-1, 1);
  if (!o.noshadow) { c.fillStyle = 'rgba(8,6,12,.38)'; c.fill(ell(H * .02, 2, H * .17, H * .022)); }
  const stp = P.walk ? t * 5.2 + sd : 0, bob = P.walk ? -Math.abs(Math.sin(stp)) * H * .012 : Math.sin(t * 1.8 + sd) * H * .0035;
  const sway = P.bal ? Math.sin(t * 1.9) * .06 + nz(t * 1.1, 3) * .04 : nz(t * .4 + sd, 5) * .008;
  c.rotate(sway); c.translate(0, bob + (P.drop || 0) * H);
  const long = ch.out === 'dress' || ch.out === 'robe', legc = ch.out === 'hoodie' ? '#33384a' : ch.out === 'sailor' ? '#33507a' : shade2(ch.col), hipY = P.sit ? -.27 * H : -.47 * H, sho = hipY - .335 * H, hw = .05 * H, X_ = v => v * H;
  const at = (x, y, s, a, L) => [x + s * Math.sin(a * R) * L, y + Math.cos(a * R) * L];
  const arm = s => {
    const a = s < 0 ? P.L : P.R, k = P.walk ? Math.sin(stp) * 20 * s : 0, w = nz(t * .7 + s * 3 + sd, 6) * 2.5, st = P.strike ? sioPulse(t) * -70 : 0;
    const p0 = [s * .098 * H, sho + .022 * H], p1 = at(p0[0], p0[1], s, a[0] + k + w + st, .17 * H), p2 = at(p1[0], p1[1], s, a[1] + k * 1.2 + w * 1.6 + st, .15 * H);
    return [p0, p1, p2];
  };
  const drawArm = s => { const a = arm(s); limb(c, a, .056 * H, long || ch.out === 'frock' || ch.out === 'hoodie' || ch.out === 'priest' || ch.out === 'uniform' || ch.out === 'sailor' ? ch.col : ch.skin, lw); cel(c, ell(a[2][0], a[2][1] + .008 * H, .025 * H), ch.skin, { w: lw, sh: [-H * .008, -H * .006] }); return a[2]; };
  const front = o.back ? [] : [-1, 1].filter(s => Math.abs((s < 0 ? P.L : P.R)[1]) > 25), rear = [-1, 1].filter(s => !front.includes(s));
  if (P.sit && !long) for (const s of [-1, 1]) { limb(c, [[s * hw, hipY], [s * .085 * H, hipY + .06 * H], [s * .075 * H, -.03 * H]], .078 * H, legc, lw); cel(c, ell(s * .08 * H, -.014 * H, .042 * H, .022 * H), '#241c1a', { w: lw }); }
  else if (!long) for (const s of [-1, 1]) {
    const k = P.walk ? Math.sin(stp) * s : 0, a = s < 0 ? P.l : P.r, kn = [s * hw + s * Math.sin(a[0] * R) * .23 * H, hipY + .225 * H - Math.max(0, k) * .05 * H], ft = [kn[0] + s * Math.sin(a[1] * R) * .2 * H, -.03 * H - Math.max(0, k) * .055 * H];
    limb(c, [[s * hw, hipY], kn, ft], .07 * H, legc, lw); cel(c, ell(ft[0] + s * .008 * H, ft[1] + .016 * H, .042 * H, .02 * H), '#241c1a', { w: lw });
  }
  const s = .184 * H / 400, headAt = () => c.translate(0, sho - X_(.104) + (P.hd || 0) * X_(.18));
  if (!o.back && ch.hs === 'long') { c.save(); headAt(); c.scale(s * 1.04, s * 1.04); hairBack(c, ch, lw / s * .8); c.restore(); }
  rear.forEach(drawArm);
  const sw = Math.sin(t * 1.4 + sd) * .008 * H + (P.walk ? Math.sin(stp) * .014 * H : 0), base = P.sit ? -.03 : 0;
  const co = { w: lw, sh: [-H * .03, -H * .012] };
  if (long) cel(c, blob([[X_(-.1), sho], [X_(-.075), sho + X_(.2)], [X_(-.13), hipY + X_(.12)], [X_(-.18) + sw, X_(base - .012)], [sw, X_(base)], [X_(.18) + sw, X_(base - .012)], [X_(.13), hipY + X_(.12)], [X_(.075), sho + X_(.2)], [X_(.1), sho], [0, sho - X_(.02)]], .7), ch.col, co);
  else if (ch.out === 'frock' || ch.out === 'priest' || ch.out === 'uniform') cel(c, blob([[X_(-.108), sho], [X_(-.092), sho + X_(.2)], [X_(-.13) + sw, hipY + X_(P.sit ? .06 : .17)], [sw, hipY + X_(P.sit ? .07 : .18)], [X_(.13) + sw, hipY + X_(P.sit ? .06 : .17)], [X_(.092), sho + X_(.2)], [X_(.108), sho], [0, sho - X_(.02)]], .55), ch.col, co);
  else cel(c, blob([[X_(-.108), sho], [X_(-.105), sho + X_(.2)], [X_(-.098), hipY + X_(.03)], [0, hipY + X_(.04)], [X_(.098), hipY + X_(.03)], [X_(.105), sho + X_(.2)], [X_(.108), sho], [0, sho - X_(.02)]], .5), ch.col, co);
  if (!o.back) {
    if (ch.out === 'frock') { cel(c, poly([[X_(-.034), sho - X_(.004)], [X_(.034), sho - X_(.004)], [0, sho + X_(.17)]]), ch.col2, { w: lw * .7, sh: 0 }); cel(c, poly([[X_(-.014), sho + X_(.006)], [X_(.014), sho + X_(.006)], [X_(.008), sho + X_(.09)], [X_(-.008), sho + X_(.09)]]), ch.tie, { w: lw * .6, sh: 0 }); ln(c, `M0 ${sho + X_(.17)}L${sw * .5} ${hipY + X_(.1)}`, lw * .7); }
    if (ch.out === 'hoodie') { cel(c, blob([[X_(-.06), sho - X_(.008)], [0, sho + X_(.034)], [X_(.06), sho - X_(.008)], [0, sho + X_(.06)]]), ch.col, { w: lw * .8, sh: 0 }); ln(c, `M${X_(-.05)} ${hipY - X_(.02)}L${X_(-.036)} ${hipY - X_(.085)}L${X_(.036)} ${hipY - X_(.085)}L${X_(.05)} ${hipY - X_(.02)}`, lw * .7, shade(ch.col, .5)); }
    if (ch.out === 'uniform') for (let i = 0; i < 4; i++) cel(c, ell(0, sho + X_(.04 + i * .05), X_(.009)), '#d9a945', { w: lw * .5, sh: 0 });
    if (ch.out === 'sailor') cel(c, poly([[X_(-.06), sho], [X_(.06), sho], [0, sho + X_(.09)]]), ch.col2, { w: lw * .7, sh: 0 });
    if (ch.out === 'robe') ln(c, `M${X_(-.03)} ${sho}Q0 ${sho + X_(.2)} ${X_(-.02)} ${X_(-.05)}M${X_(.05)} ${sho + X_(.12)}Q${X_(.06)} ${hipY} ${X_(.08)} ${X_(-.05)}`, lw * .7, shade(ch.col, .5));
  } else ln(c, `M0 ${sho + X_(.16)}L${sw} ${hipY + X_(long ? .4 : .15)}`, lw * .7, shade(ch.col, .5));
  c.save(); headAt(); limb(c, [[0, X_(.05)], [0, X_(.09)]], X_(.042), ch.skin, lw); c.scale(s * 1.04, s * 1.04);
  head(c, ch, { t, back: o.back, mood: o.mood, turn: clamp((o.turn || 0) + nz(t * .5 + sd, 2) * .3, -1, 1), tilt: (P.hd || 0) * .6 + nz(t * .4 + sd, 8) * .04, lw: lw / s * .8, simple: 1, nohb: ch.hs === 'long', blink: (t + sd) % 3.7 < .12 ? 1 : 0, look: [nz(t * .6, sd), 0] }); c.restore();
  let hand = null; front.forEach(q => { hand = drawArm(q); }); if (!hand) hand = arm(1)[2];
  if (o.prop && !o.back && PROPMINI[o.prop]) { c.save(); c.translate(...(P.R && Math.abs(P.R[1]) > 25 ? arm(1)[2] : hand)); c.scale(H / 900, H / 900); if (o.flip) c.scale(-1, 1); PROPMINI[o.prop](c, t); c.restore(); }
  c.restore();
}
const shade2 = h => '#' + hex(h).map(v => Math.round(v * .7).toString(16).padStart(2, '0')).join('');
const sioPulse = t => { const u = (t % 1.6) / 1.6; return u < .55 ? 0 : u < .68 ? (u - .55) / .13 : 1 - (u - .68) / .32; };
const PROPMINI = {
  lantern: (c, t) => { ln(c, 'M0 0L0 26', 6); glow(c, 0, 66, 260, 'rgba(255,176,70,.55)', t); cel(c, rr(-24, 26, 48, 74, 8), '#ffd34a', { sh: [-10, -4] }); cel(c, rr(-30, 18, 60, 14, 5), '#5a4326'); cel(c, rr(-30, 96, 60, 14, 5), '#5a4326'); },
  hammer: c => { c.save(); c.rotate(.2); limb(c, [[0, 40], [0, -120]], 16, '#8a5e34', 4); cel(c, rr(-62, -160, 124, 58, 8), '#7d8590', { hl: '#c4ccd4' }); c.restore(); },
  book: c => { cel(c, poly([[-46, -40], [40, -52], [48, 20], [-40, 34]]), '#8a2f2a'); ln(c, 'M-30 -24L30 -32', 4, '#e0ac4f'); },
  phone: (c, t) => { glow(c, 0, -20, 200, 'rgba(120,180,255,.4)', t); cel(c, rr(-20, -52, 40, 74, 8), '#1c2230', { sh: 0 }); c.fillStyle = '#9fd0ff'; c.fill(rr(-14, -44, 28, 58, 4)); },
  candle: (c, t) => { glow(c, 0, -70, 240, 'rgba(255,176,70,.5)', t); cel(c, rr(-10, -50, 20, 60, 4), '#efe6d2'); flame(c, 0, -52, 34, t); },
  letter: c => cel(c, poly([[-44, -34], [40, -44], [46, 16], [-38, 26]]), '#efe3c4'),
  staff: c => limb(c, [[0, 170], [6, -260]], 14, '#6e4a2a', 4),
  mask: c => { cel(c, ell(0, -20, 40, 52), '#efe6d2'); c.fillStyle = OL; c.fill(ell(-15, -28, 9, 6)); c.fill(ell(15, -28, 9, 6)); ln(c, 'M-16 4Q0 16 16 4', 4); },
};
function glow(c, x, y, r, col, t = 0) { c.save(); c.globalCompositeOperation = 'screen'; const k = 1 + .06 * nz(t * 7, 3), g = c.createRadialGradient(x, y, 0, x, y, r * k); g.addColorStop(0, col); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(x - r * 1.1, y - r * 1.1, r * 2.2, r * 2.2); c.restore(); }
function flame(c, x, y, h, t, sd = 0) {
  const k = 1 + .16 * nz(t * 9 + sd, 1), l = nz(t * 6 + sd, 2) * h * .16, f = (s, col) => { c.fillStyle = col; const H = h * k * s, w = h * .34 * s; c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x - w * 1.5, y - H * .1, x - w, y - H * .55, x + l * s, y - H); c.bezierCurveTo(x + w, y - H * .55, x + w * 1.5, y - H * .1, x, y); c.fill(); };
  f(1, '#ff8a1f'); f(.62, '#ffd34a'); f(.3, '#fff3c4');
}

// Childhood and comic beats: head 40% of the body, dot eyes.
function chibi(c, name, o) {
  const ch = CAST[name] || CAST.boy, H = o.h, t = o.t || 0, sd = o.seed || 1, lw = clamp(H * .009, 3, 6), st = o.pose === 'walk' ? Math.sin(t * 7) : 0, bob = o.pose === 'walk' ? -Math.abs(Math.sin(t * 7)) * H * .02 : Math.sin(t * Math.PI + sd) * H * .006;
  c.save(); c.translate(o.x, o.y); if (o.flip) c.scale(-1, 1); c.fillStyle = 'rgba(8,6,12,.35)'; c.fill(ell(0, 2, H * .2, H * .025)); c.translate(0, bob);
  const f = { w: lw, sh: [-H * .03, -H * .015] };
  for (const s of [-1, 1]) { const u = Math.max(0, st * s) * H * .05; cel(c, rr(s * H * .075 - H * .055, -H * .19 - u, H * .11, H * .17, H * .03), shade2(ch.col), f); cel(c, ell(s * H * .085, -H * .02 - u, H * .07, H * .035), '#2a1d14', f); }
  const up = o.pose === 'arms_up' ? -1 : 1;
  for (const s of [-1, 1]) { const q = [s * H * (.2 + .012 * Math.sin(t * 2 + s)), -H * .43 + up * H * .15 + st * s * H * .03]; limb(c, [[s * H * .1, -H * .43], q], H * .075, ch.col, lw); cel(c, ell(q[0], q[1] + up * H * .02, H * .035), ch.skin, f); }
  cel(c, blob([[-H * .12, -H * .48], [-H * .145, -H * .18], [0, -H * .15], [H * .145, -H * .18], [H * .12, -H * .48]], .6), ch.col, f);
  if (ch.out === 'sailor') cel(c, poly([[-H * .1, -H * .48], [H * .1, -H * .48], [0, -H * .36]]), ch.col2, { ...f, sh: 0 });
  c.translate(0, -H * .7); c.rotate(nz(t * .7 + sd, 3) * .06 + (o.mood === 'sad' ? .07 : 0)); const r = H * .235;
  cel(c, blob([[-r, 0], [-r * .72, r * .74], [0, r * .92], [r * .72, r * .74], [r, 0], [r * .72, -r * .8], [0, -r], [-r * .72, -r * .8]], 1), ch.skin, { ...f, sh: [-H * .05, -H * .02] });
  const bl = (t + sd) % 3.6 < .1, ty = r * .16;
  for (const s of [-1, 1]) { const ex = s * r * .38 + nz(t * .6, sd) * r * .06; if (bl) ln(c, `M${ex - r * .12} ${ty}L${ex + r * .12} ${ty}`, lw); else { c.fillStyle = OL; c.fill(ell(ex, ty, r * .115, r * .17)); c.fillStyle = '#fff'; c.fill(ell(ex - r * .035, ty - r * .06, r * .045)); }
    const b = o.mood === 'sad' || o.mood === 'afraid' ? -1 : o.mood === 'angry' ? 1 : 0; ln(c, `M${ex - s * r * .16} ${ty - r * .33 + b * r * .09}L${ex + s * r * .14} ${ty - r * .33 - b * r * .05}`, lw * .9, shade(ch.hair, .8)); c.fillStyle = 'rgba(214,90,70,.28)'; c.fill(ell(s * r * .62, r * .42, r * .15, r * .09)); }
  const mc = o.mood === 'sad' ? -.1 : o.mood === 'smile' ? .13 : .04; ln(c, `M${-r * .14} ${r * .52 - mc * r}Q0 ${r * .52 + mc * r} ${r * .14} ${r * .52 - mc * r}`, lw * .8);
  c.save(); c.scale(r / 178, r / 190); hairFront(c, ch, lw / (r / 184)); c.restore();
  if (ch.fc === 'walrus') cel(c, blob([[0, r * .34], [r * .5, r * .5], [r * .54, r * .74], [0, r * .6], [-r * .54, r * .74], [-r * .5, r * .5]]), ch.hair, f);
  c.restore();
}
