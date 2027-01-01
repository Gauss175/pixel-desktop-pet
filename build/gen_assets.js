// Part of Pixel Desktop Pet. Copyright (C) 2026 Pixel Desktop Pet contributors.
// Licensed GPL-3.0-only. Derived from Pixel Companion / Obsidian Prism; see NOTICE.
// Modified: 2026-12-22.
// Generates PNG sprite frames from the Pixel Companion rig (Node, no deps).
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
require('./rig-extract.js');
const rig = globalThis.__rig;
const OUT = path.join(__dirname, '..', 'assets');
fs.mkdirSync(OUT, { recursive: true });
fs.mkdirSync(path.join(OUT, 'fx'), { recursive: true });

function parseColor(css) {
  if (!css) return null;
  css = String(css).trim();
  if (css[0] === '#') {
    if (css.length === 4) return [parseInt(css[1], 16) * 17, parseInt(css[2], 16) * 17, parseInt(css[3], 16) * 17, 1];
    return [parseInt(css.slice(1, 3), 16), parseInt(css.slice(3, 5), 16), parseInt(css.slice(5, 7), 16), 1];
  }
  const m = css.match(/rgba?\(([^)]+)\)/);
  if (m) {
    const p = m[1].split(',').map((s) => parseFloat(s));
    return [p[0] | 0, p[1] | 0, p[2] | 0, p.length > 3 ? p[3] : 1];
  }
  return null;
}

function makeCanvas(w, h) {
  const buf = new Uint8Array(w * h * 4);
  let fill = [0, 0, 0, 1];
  const ctx = {
    get fillStyle() { return null; },
    set fillStyle(v) { const c = parseColor(v); if (c) fill = c; },
    fillRect(x, y, rw, rh) {
      x = Math.round(x); y = Math.round(y); rw = Math.round(rw); rh = Math.round(rh);
      const [r, g, b, a] = fill;
      for (let yy = Math.max(0, y); yy < Math.min(h, y + rh); yy++) {
        for (let xx = Math.max(0, x); xx < Math.min(w, x + rw); xx++) {
          const i = (yy * w + xx) * 4;
          if (a >= 1) { buf[i] = r; buf[i + 1] = g; buf[i + 2] = b; buf[i + 3] = 255; }
          else {
            const da = buf[i + 3] / 255;
            const oa = a + da * (1 - a);
            if (oa <= 0) continue;
            buf[i] = Math.round((r * a + buf[i] * da * (1 - a)) / oa);
            buf[i + 1] = Math.round((g * a + buf[i + 1] * da * (1 - a)) / oa);
            buf[i + 2] = Math.round((b * a + buf[i + 2] * da * (1 - a)) / oa);
            buf[i + 3] = Math.round(oa * 255);
          }
        }
      }
    },
    setTransform() {}, clearRect() {}, save() {}, restore() {}, translate() {}, scale() {}, beginPath() {}, clip() {},
    moveTo() {}, lineTo() {}, closePath() {}, rect() {},
  };
  return { w, h, buf, ctx };
}

// --- tiny PNG encoder ---
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length, 0);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(td), 0);
  return Buffer.concat([len, td, crc]);
}
function encodePNG(w, h, rgba) {
  const sig = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (w * 4 + 1)] = 0;
    Buffer.from(rgba.buffer, rgba.byteOffset + y * w * 4, w * 4).copy(raw, y * (w * 4 + 1) + 1);
  }
  return Buffer.concat([sig, chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}
function save(name, cv) {
  const file = path.join(OUT, name + '.png');
  fs.writeFileSync(file, encodePNG(cv.w, cv.h, cv.buf));
  return file;
}

const meta = { main: {}, mini: {}, fx: {}, props: {}, anchor: { main: { x: 48, y: 81 }, mini: { x: 20, y: 22 } } };
const MAIN = ['clawd', 'cat', 'dragon', 'whale'];
const POSES = {
  idle: { frames: 8, opts: () => ({}) },
  walk: { frames: 8, opts: () => ({ dir: 'right' }) },
  happy: { frames: 4, opts: () => ({}) },
  pet: { frames: 2, opts: () => ({}) },
  sleep: { frames: 4, opts: () => ({}) },
  dangle: { frames: 4, opts: () => ({}) },
  spinHop: { frames: 4, opts: () => ({}) },
  squash: { frames: 1, opts: () => ({}) },
  flat: { frames: 2, opts: () => ({}) },
  // --- extra "show" poses for random desktop actions (from the plugin rig) ---
  wave: { frames: 15, opts: () => ({}) },
  yawn: { frames: 13, opts: () => ({}) },
  stretch: { frames: 2, opts: () => ({}) },
  cheerSticks: { frames: 4, opts: () => ({}) },
  rickroll: { frames: 36, opts: () => ({}) },
  angry: { frames: 2, opts: () => ({}) },
  sulk: { frames: 2, opts: () => ({}) },
  jiggle: { frames: 3, opts: () => ({}) },
  salute: { frames: 2, opts: () => ({}) },
  groom: { frames: 2, opts: () => ({}) },
  nightSip: { frames: 2, opts: () => ({}) },
  feedCoffee: { frames: 2, opts: () => ({}) },
  feedDonut: { frames: 12, opts: () => ({}) },
  peek: { frames: 4, opts: () => ({}) },
  worry: { frames: 2, opts: () => ({}) },
  tilt: { frames: 2, opts: () => ({}) },
  wow: { frames: 2, opts: () => ({}) },
  balance: { frames: 2, opts: () => ({}) },
  carry: { frames: 2, opts: () => ({}) },
  eat: { frames: 24, opts: () => ({}) },
  eatFish: { frames: 22, opts: () => ({}) },
  catStretch: { frames: 20, opts: () => ({}) },
  // --- remaining plugin roam / egg poses ---
  dragonFlame: { frames: 24, opts: () => ({}) },
  whaleSpout: { frames: 24, opts: () => ({}) },
  chaseDot: { frames: 36, opts: () => ({}) },
  yawnStretch: { frames: 22, opts: () => ({}) },
  polish: { frames: 36, opts: () => ({}) },
  letter: { frames: 36, opts: () => ({}) },
  plant: { frames: 36, opts: () => ({}) },
  butterfly: { frames: 36, opts: () => ({}) },
  write: { frames: 36, opts: () => ({}) },
  onFire: { frames: 30, opts: () => ({}) },
  siren: { frames: 30, opts: () => ({}) },
  slashPlan: { frames: 20, opts: () => ({}) },
  slashGoal: { frames: 20, opts: () => ({}) },
  slashBoost: { frames: 20, opts: () => ({}) },
  slashTeam: { frames: 20, opts: () => ({}) },
  slashBrowser: { frames: 20, opts: () => ({}) },
  slashCompact: { frames: 20, opts: () => ({}) },
  slashSchedule: { frames: 20, opts: () => ({}) },
  slashGrill: { frames: 20, opts: () => ({}) },
  slashLearnBook: { frames: 20, opts: () => ({}) },
  slashLearnBulb: { frames: 20, opts: () => ({}) },
  // --- duet / group-routine poses (from the plugin rig) ---
  readAlong: { frames: 16, opts: () => ({}) },
  chatGreet: { frames: 24, opts: (kind) => ({ sym: kind === 'cat' ? 'note' : 'heart' }) },
};
for (const kind of MAIN) {
  meta.main[kind] = {};
  for (const [pose, cfg] of Object.entries(POSES)) {
    const files = [];
    for (let t = 0; t < cfg.frames; t++) {
      const cv = makeCanvas(96, 84);
      rig.mascotArt.drawMainActor(cv.ctx, kind, pose, t, 8, 17, 3, cfg.opts(kind));
      const name = `main_${kind}_${pose}_${t}`;
      files.push(name + '.png');
      save(name, cv);
    }
    meta.main[kind][pose] = files;
  }
  // lookNod: the rig's recipe takes dir + clipParam.  The duet passes
  // param 5 for one partner and 9 for the other; render all four variants.
  const blinkables = [
    { key: 'idle', pose: 'idle', frames: POSES.idle.frames, opts: POSES.idle.opts(kind) },
    { key: 'walk', pose: 'walk', frames: POSES.walk.frames, opts: POSES.walk.opts(kind) },
    { key: 'readAlong', pose: 'readAlong', frames: POSES.readAlong.frames, opts: {} },
  ];
  for (const dir of ['left', 'right']) {
    for (const param of [5, 9]) {
      const key = `lookNod_${dir === 'left' ? 'L' : 'R'}_${param}`;
      const files = [];
      for (let t = 0; t < 20; t++) {
        const cv = makeCanvas(96, 84);
        rig.mascotArt.drawMainActor(cv.ctx, kind, 'lookNod', t, 8, 17, 3, { dir, clipParam: param });
        const name = `main_${kind}_${key}_${t}`;
        files.push(name + '.png');
        save(name, cv);
      }
      meta.main[kind][key] = files;
      blinkables.push({ key, pose: 'lookNod', frames: 20, opts: { dir, clipParam: param } });
    }
  }
  // Blink variants for the plugin's blinkable poses: the rig swaps only the
  // eyes layer to 'half' or 'closed', matching BLINK_SINGLE / BLINK_DOUBLE.
  for (const b of blinkables) {
    for (const stage of ['half', 'closed']) {
      const files = [];
      for (let t = 0; t < b.frames; t++) {
        const cv = makeCanvas(96, 84);
        rig.mascotArt.drawMainActor(cv.ctx, kind, b.pose, t, 8, 17, 3, { ...b.opts, blinkStage: stage });
        const name = `main_${kind}_${b.key}_blink_${stage}_${t}`;
        files.push(name + '.png');
        save(name, cv);
      }
      meta.main[kind][`${b.key}_blink_${stage}`] = files;
    }
  }
}
for (const id of ['cowboy', 'shades', 'wizard']) {
  meta.mini[id] = {};
  const variants = { base: undefined, walkA: 'walkB', trick: 'trick' };
  // Mini crabs blink like the plugin's miniBlinkFrame: every 'o' palette pixel
  // (eyes) is recoloured to the 's' palette colour for two ticks.
  const pal = { ...rig.PALETTES.clawd, ...rig.PALETTES[id] };
  const eyeC = parseColor(pal.o), blinkC = parseColor(pal.s);
  const recolorEyes = (cv) => {
    if (!eyeC || !blinkC) return;
    const b = cv.buf;
    for (let i = 0; i < b.length; i += 4) {
      if (b[i + 3] && Math.abs(b[i] - eyeC[0]) < 2 && Math.abs(b[i + 1] - eyeC[1]) < 2 && Math.abs(b[i + 2] - eyeC[2]) < 2) {
        b[i] = blinkC[0] | 0; b[i + 1] = blinkC[1] | 0; b[i + 2] = blinkC[2] | 0;
      }
    }
  };
  for (const [key, fk] of Object.entries(variants)) {
    // Mini sprites are 40x22: the bottom 10 rows of the old 40x32 canvas were
    // always empty, and anchoring at y=22 (bottom row) keeps the crab's feet
    // exactly on the ground instead of hovering above it.
    const cv = makeCanvas(40, 22);
    rig.mascotArt.drawMiniCrab(cv.ctx, id, fk, 2, 5, 2);
    const name = `mini_${id}_${key}`;
    save(name, cv);
    meta.mini[id][key] = name + '.png';
    if (key !== 'trick') {
      recolorEyes(cv);
      const bname = `mini_${id}_${key}_blink`;
      save(bname, cv);
      meta.mini[id][key + '_blink'] = bname + '.png';
    }
  }
}
for (const name of ['heart', 'spark', 'note', 'bang', 'sweat', 'tilde', 'q', 'vein', 'z1', 'z2']) {
  if (!rig.SYMS[name]) continue;
  const cv = makeCanvas(84, 84);
  const layer = rig.SYMS[name];
  rig.drawLayerSet(cv.ctx, 14, 16, 3, rig.PALETTES.clawd, [layer]);
  save('fx_' + name, cv);
  meta.fx[name] = 'fx_' + name + '.png';
}
// snack props for mini crabs (hotCup / donut frames from the plugin rig)
for (const [name, keys] of Object.entries({ hotCup: ['hotCup0', 'hotCup1'], donut: ['donut0', 'donut1'] })) {
  meta.props[name] = [];
  keys.forEach((key, idx) => {
    const spr = rig.PROPS[key];
    if (!spr) return;
    const rows = spr.rows.length;
    const cv = makeCanvas(24, 24);
    const oy = Math.max(0, Math.floor(24 / 3) - rows);
    // draw the prop rows at their own origin (spr.ox/oy is the plugin's
    // placement inside the mini canvas; we position the prop in paintEvent)
    rig.drawLayerSet(cv.ctx, 0, oy, 3, rig.PALETTES.clawd, [{ ...spr, ox: 0, oy: 0 }]);
    save('prop_' + key, cv);
    meta.props[name].push('prop_' + key + '.png');
  });
}
// habitat anchor props (same 24x30 css-px sprites as the companion plugin)
for (const [name, key] of Object.entries({ cactus: 'habCactus', lamp: 'habLamp', hourglass: 'habHourglass' })) {
  const spr = rig.PROPS[key];
  if (!spr) continue;
  const cv = makeCanvas(24, 30);
  const oy = Math.max(0, Math.floor(30 / 3) - spr.rows.length);
  rig.drawLayerSet(cv.ctx, 0, oy, 3, rig.PALETTES.clawd, [spr]);
  save('prop_' + key, cv);
  meta.props[name] = 'prop_' + key + '.png';
}
fs.writeFileSync(path.join(OUT, 'meta.json'), JSON.stringify(meta, null, 1));
console.log('done', Object.keys(meta.main), Object.keys(meta.fx));
