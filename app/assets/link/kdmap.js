/* kdmap.js (Koudelka Dual 0.5, 0.6): the rooms' maps, made on the player's device from the disc's room files. Nothing from the game is
   here: only the files' layout and the room scripts' instruction lengths, worked out from Disc 1 by numbers only (RAM-MAP.md,
   "Room files"). What it makes stays in the app's own files (kit/map.json); the Link page draws its map from it.

   A room file, MDT/<area>/<area><room><camera><variant>.MDT (288 on every disc, the same bytes on all four), is "mdt0", u32 size - 12,
   u32, then eight (u32 offset, u32 size) pairs. Section 0 is that camera's background picture; sections 1-5 are the room's and the
   same in all its cameras' files; 6 and 7 are the same in every file.
   - Section 1, the floor: u16 at +14 the triangle count, s32 at +16, +20, +24 the room's x, y, z offset; from +64, 40-byte triangles,
     each three (s16 x, s16 y, s16 z, s16 0) at +12, +20, +28, the zone at +36 (0 plain floor; exits mostly 1-15, but any number a
     room's script handles as one; 16-19 the room's own camera steps; 96-111 and 192-194 item spots; 160 the save point), flag bits
     at +37 (0x01 on some exits) and +38. Zone triangles may lie over floor ones. The game's position (character transform +0x34,
     +0x3C) is in the same frame: x = vertex x + offset x, z = vertex z + offset z (checked against Koudelka Link 0.7's room pictures).
   - Section 2, the room's script: u32 size, "SACNOTH RURI0110", u32 code length; the code from +24; then u32 data length and the data
     (strings, NUL-ended), whose offsets the code pushes with the top bit set. A stack machine: 0x17 pushes a number, 0x24 a data
     address, 0x21-0x23 a frame address (0x13 reads it: +12 up are the arguments, the last pushed first), 0x08 calls the game
     (u16, u8 argument count; the routine's number is the last thing pushed), 0x09 calls the script's own code (u32 address from
     +24, u8 count), 0x04 / 0x05 / 0x06 jump always / if zero / if not, 0x0c starts a routine, 0x0d returns, 0x30 negates, the rest
     of 0x31-0x5f take two values (0x52 is "equal"). A switch is "dup; push n; equal; jump-if-zero to the next case"; "a && b" is
     "a; dup; jump-if-zero past b; pop; b" (jump-if-not-zero for "||"). An if's "else" starts where its jump-if-zero lands, just after
     the then-part's closing jump, which says where the else ends.
     The game's routines used here: 12, 13, 15 go to a room (the room's number 3 places before its file name; 14 is the same after
     a scene, and not a door); 52 reads a story flag, 53 sets one; 60 shows a message; 115 gives an item; 145 loads the room's battles.
     Messages: after a style code, two bytes a letter, the low four bits of each (low half first); code 8 is a new line, 9 a new page.
   The facts kept per room, checked against Koudelka Link 0.7's hand-made table by numbers (tests/kit/kdmap_test.js; that table
   doesn't ship and the app never reads it):
     exits: a routine that goes to another room, and the zone (or, with no floor spot, the event) of the case it's called under,
       through up to three callers. open: the flag tests the room changes sit under, joined (sets of [flag, value], any one whole
       set opens it); a lock when there's no way through without a flag. Its message: one the routine shows in a branch that
       doesn't go through.
     items: a call with (flag, event, the got message, the found message, item); its name, the quoted part of the got message; its
       spot, the call with (flag, event, z, y, x, item), else the zone's triangles. hid: its pickup routine sets the flag itself
       rather than through the helper the shown items use. Gifts: routine 115 with a 53 in the same case (or a helper given the flag
       and the item), unnamed without a got message after it.
     save: zone 160's triangles; its name, the short message the room's event 15 shows, else the caption.
     seen: the flag set by the starting routine (it sets that flag first thing, then calls the shared setup); cap: the caption it
       shows (style 0x60 0x60, to the game's frame 224).
   0.6, the map's version 2: each room's plan (plan), the picture Koudelka Dual 0.1 showed for it, drawn here from the floor in 0.1's
   own style (worked out from 0.1's 92 pictures by numbers: 92% of their pixels the same kind of colour, mean difference 11 of 255):
   the room's floor fitted to 240 with 8 to spare round it (long side 256); greys lighter the higher the floor (y grows downward; the
   range from the walkable triangles, leaving out exit zones and anything 5000 from the room's middle height), exits orange, the save
   point green, stairs (zones 64-95, 154-159) lilac, other event zones (10-63, 144) blue-green, triangles with byte 37 set tan, the
   blocked ones (u16 +38 bit 15) dark, a white line round the floor's edge. Drawn 4 x over and averaged. The room keeps the frame:
   picture x = (x - x0) * k, y = (z0 - z) * k.
   Section 0, the camera's picture (cam), 320 x 240: "\1\0MK", u32 size - 12, u8 sheets, u8 palettes, 2 bytes; the palettes, each
   "KMC" + its number + 256 colours (u16, 15 bits, 0 clear); the sheets, each u32 128, u32 256, 4 bytes, u32 32768 and 128 x 256
   pixels of 8 bits; then "\1\0MK", u16 320, u16 240 and the camera (176 bytes from that MK); u16 groups, u16 animations; each
   animation u16 id, u16 count, 4 bytes, then count x (u16 group, u16 time, 4 bytes); each group u32 id, u32 depth (8000 the
   background, less in front of the characters), its palette (a byte), 3 bytes (the second 1 on animated groups), u16 tiles, 2 bytes,
   then the tiles: u8 sheet, u8 u, u8 v, 1 byte, u16 x, u16 y, each 16 x 16. Drawn far to near, an animation's first frame only, no
   blending (all 288 files read to their section's end; against 0.1's 287 camera pictures, a median difference of 3.4 of 255). */
(function (G) {
'use strict';
const u16 = (b, p) => b[p] | b[p + 1] << 8, u32 = (b, p) => (b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24) >>> 0;
const s16 = (b, p) => u16(b, p) << 16 >> 16, s32 = (b, p) => u32(b, p) | 0;

/* ---- the file ---- */
function sections(b) {
  if (!b || b.length < 76 || u32(b, 0) !== 0x3074646d) return null;   /* "mdt0" */
  const s = [];
  for (let i = 0; i < 8; i++) s.push([u32(b, 12 + i * 8), u32(b, 16 + i * 8)]);
  return s;
}

/* ---- section 1: the floor. Triangles as [x0, z0, x1, z1, x2, z2, zone], in the game's frame */
function floor(b, o) {
  const n = u16(b, o + 14), ox = s32(b, o + 16), oz = s32(b, o + 24), t = [];
  for (let i = 0; i < n; i++) {
    const p = o + 64 + i * 40;
    t.push([s16(b, p + 12) + ox, s16(b, p + 16) + oz, s16(b, p + 20) + ox, s16(b, p + 24) + oz, s16(b, p + 28) + ox, s16(b, p + 32) + oz, b[p + 36]]);
  }
  return t;
}
/* the same with heights and flags, for the plan picture: [x0, y0, z0, x1, y1, z1, x2, y2, z2, zone, flags (u16 at +38), kind (+37)] */
function floor3(b, o) {
  const n = u16(b, o + 14), ox = s32(b, o + 16), oy = s32(b, o + 20), oz = s32(b, o + 24), t = [];
  for (let i = 0; i < n; i++) {
    const p = o + 64 + i * 40, v = [];
    for (let k = 0; k < 3; k++) v.push(s16(b, p + 12 + k * 8) + ox, s16(b, p + 14 + k * 8) + oy, s16(b, p + 16 + k * 8) + oz);
    t.push(v.concat(b[p + 36], u16(b, p + 38), b[p + 37]));
  }
  return t;
}

/* ---- the plan: a room's floor drawn as Koudelka Link 0.7's room pictures were (made then by a tool that didn't survive; these
   rules were read back from its pictures by numbers, tests/kit/kdmap_test.js). North up, the longer side 256 pixels. The floor
   blue-grey, lighter the higher it lies: t = (lowest walkable point - its height) / (that - the highest point of all), a
   triangle's height its corners' mean (y grows downward; stray triangles more than 5000 from the room's median are left out of
   the range). Zones over it: the room's exits orange, its save point green, stairs (zones 64-95, 154-159) lilac by height too,
   other event zones (10-63, 144) blue-green; triangles flagged 0x8000 (not walkable) dark and nearly opaque on top. Drawn at
   4 x 4 samples a pixel for soft edges. frame (optional, for tests): {x0, z0, k, w, h}. -> {w, h, x0, z0, k, rgba} */
const PLAN_MAX = 256, PLAN_PAD = 8, PLAN_SS = 4, PLAN_LINE = 3;
function plan(t3, exitZones, frame) {
  const ex = new Set(exitZones || []);
  const ys = []; for (const t of t3) ys.push(t[1], t[4], t[7]); ys.sort((a, b) => a - b);
  const med = ys.length ? ys[ys.length >> 1] : 0, ok = y => Math.abs(y - med) <= 5000;
  let lo = -Infinity, hi = Infinity, x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const t of t3) for (let k = 0; k < 9; k += 3) {
    const y = t[k + 1];
    if (ok(y) && !ex.has(t[9])) { if (!(t[10] & 0x8000)) lo = Math.max(lo, y); hi = Math.min(hi, y); }
    x0 = Math.min(x0, t[k]); x1 = Math.max(x1, t[k]); z0 = Math.min(z0, t[k + 2]); z1 = Math.max(z1, t[k + 2]);
  }
  if (lo === -Infinity) { lo = 0; hi = 0; }
  let k, w, h, fx, fz;
  if (frame) { k = frame.k; w = frame.w; h = frame.h; fx = frame.x0; fz = frame.z0; }
  else { k = (PLAN_MAX - 2 * PLAN_PAD) / Math.max(x1 - x0, z1 - z0, 1); w = Math.ceil((x1 - x0) * k - 1e-6) + 2 * PLAN_PAD; h = Math.ceil((z1 - z0) * k - 1e-6) + 2 * PLAN_PAD;
    fx = x0 - PLAN_PAD / k; fz = z1 + PLAN_PAD / k; }
  const S = PLAN_SS, W = w * S, H = h * S, buf = new Uint32Array(W * H);
  const grey = v => [v, v + 6, v + 18];
  const colour = t => {
    const y = (t[1] + t[4] + t[7]) / 3, f = lo === hi ? 0 : Math.max(0, Math.min(1, (lo - y) / (lo - hi))), z = t[9];
    if (t[10] & 0x8000) return t[11] ? [126, 84, 44, 235] : [40, 44, 52, 235];
    let c;
    if (t[11]) { const v = 148 + 40 * f; c = [v, v - 14, v - 51]; }
    else if (z === 0) c = grey(120 + 69 * f);
    else if (z === 160) c = [66, 199, 127];
    else if (ex.has(z)) c = [237, 131, 31];
    else if (z >= 64 && z <= 95 || z >= 154 && z <= 159) { const v = 141 + 25 * f; c = [v, v - 15, v + 55]; }
    else if (z >= 10 && z <= 63 || z === 144) { const v = 110 + 59 * f; c = [v, v + 26, v + 42]; }
    else c = grey(120 + 69 * f);
    return c.concat(255);
  };
  /* walkable first, zones (over the floor) next, the not-walkable last */
  const rank = t => t[10] & 0x8000 ? 2 : t[9] ? 1 : 0;
  const order = t3.map((t, i) => i).sort((a, b) => rank(t3[a]) - rank(t3[b]) || a - b);
  for (const i of order) {
    const t = t3[i], c = colour(t), px = [], pz = [];
    for (let j = 0; j < 9; j += 3) { px.push((t[j] - fx) * k * S); pz.push((fz - t[j + 2]) * k * S); }
    const a = Math.round(c[3]);
    const col = (Math.round(c[0]) & 255) | (Math.round(c[1]) & 255) << 8 | (Math.round(c[2]) & 255) << 16 | a << 24;
    const bx0 = Math.max(0, Math.floor(Math.min(...px))), bx1 = Math.min(W - 1, Math.ceil(Math.max(...px)));
    const by0 = Math.max(0, Math.floor(Math.min(...pz))), by1 = Math.min(H - 1, Math.ceil(Math.max(...pz)));
    const e = (ax, az, bx, bz, x, z) => (bx - ax) * (z - az) - (bz - az) * (x - ax);
    const ar = e(px[0], pz[0], px[1], pz[1], px[2], pz[2]);
    if (!ar) continue;
    for (let y = by0; y <= by1; y++) for (let x = bx0; x <= bx1; x++) {
      const sx = x + .5, sz = y + .5;
      const w0 = e(px[1], pz[1], px[2], pz[2], sx, sz), w1 = e(px[2], pz[2], px[0], pz[0], sx, sz), w2 = e(px[0], pz[0], px[1], pz[1], sx, sz);
      if (ar > 0 ? w0 < 0 || w1 < 0 || w2 < 0 : w0 > 0 || w1 > 0 || w2 > 0) continue;
      const q = y * W + x;
      if (a === 255) buf[q] = col >>> 0;
      else { const d = buf[q], da = d >>> 24, na = a + da * (255 - a) / 255, m = ch => na ? Math.round(((col >> ch & 255) * a + (d >> ch & 255) * da * (255 - a) / 255) / na) : 0;
        buf[q] = (m(0) | m(8) << 8 | m(16) << 16 | Math.round(na) << 24) >>> 0; }
    }
  }
  /* the outline: white where the floor's edge lies within PLAN_LINE samples (either side) */
  if (PLAN_LINE > 0) {
    const R = PLAN_LINE, inm = new Uint8Array(W * H);
    for (let q = 0; q < W * H; q++) inm[q] = buf[q] >>> 24 ? 1 : 0;
    const pass = (src, mx) => { const a = new Uint8Array(W * H), o = new Uint8Array(W * H);
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let v = mx ? 0 : 1; for (let i = Math.max(0, x - R); i <= Math.min(W - 1, x + R); i++) { const s = src[y * W + i]; if (mx ? s : !s) { v = mx ? 1 : 0; break; } } a[y * W + x] = v; }
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let v = mx ? 0 : 1; for (let j = Math.max(0, y - R); j <= Math.min(H - 1, y + R); j++) { const s = a[j * W + x]; if (mx ? s : !s) { v = mx ? 1 : 0; break; } } o[y * W + x] = v; }
      return o; };
    const dil = pass(inm, true), ero = pass(inm, false);
    for (let q = 0; q < W * H; q++) if (dil[q] && !ero[q]) buf[q] = 0xffffffff;
  }
  /* S x S samples to one pixel (colour weighted by alpha) */
  const rgba = new Uint32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let r = 0, g = 0, bl = 0, al = 0;
    for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const c = buf[(y * S + j) * W + x * S + i], ca = c >>> 24; al += ca; r += (c & 255) * ca; g += (c >> 8 & 255) * ca; bl += (c >> 16 & 255) * ca; }
    rgba[y * w + x] = al ? (Math.round(r / al) | Math.round(g / al) << 8 | Math.round(bl / al) << 16 | Math.round(al / (S * S)) << 24) >>> 0 : 0;
  }
  return {w, h, x0: fx, z0: fz, k, rgba};
}

/* ---- section 0: the camera's picture (the background the game draws behind the characters). "\1\0MK", u32 size - 12, u8 sheets,
   u8 palettes, two 0xAB; the palettes, each "KMC" + its number and 256 PlayStation colours; the sheets, each 128 x 256 at 8 bits
   (u32 128, u32 256, 8, three 0xAB, u32 32768, the pixels); then "\1\0MK" u16 width, u16 height (320 x 240) and the camera, 176 bytes
   in all; u16 groups, u16 animations; each animation (u16 number, u16 frames, four bytes, then per frame u16 group, u16 time, four
   bytes); each group (u32 number, u32 depth: 8000 behind everything, nearer ones drawn over the characters; four bytes, the first its
   palette; u16 tiles, two 0xAB) and its tiles (u8 sheet, u8 u, u8 v, 0xAB, u16 x, u16 y): 16 x 16 pixels from the sheet to the
   screen. Drawn far to near, each animation at its first frame, colour 0 see-through. Checked against Koudelka Dual 0.1's camera
   pictures by numbers (tests/kit/kdmap_test.js). b: the file's bytes from the section's start. -> {w, h, rgba} */
function cam(b) {
  if (b[2] !== 0x4d || b[3] !== 0x4b) throw new Error('Not a camera picture');
  const ns = b[8], np = b[9], pal = {};
  let p = 12;
  for (let i = 0; i < np; i++, p += 516) { if (b[p] !== 0x4b || b[p + 1] !== 0x4d || b[p + 2] !== 0x43) throw new Error('A camera picture\'s colours are missing'); pal[b[p + 3]] = p + 4; }
  const sheets = [];
  for (let i = 0; i < ns; i++) { if (u32(b, p) !== 128 || u32(b, p + 4) !== 256 || b[p + 8] !== 8) throw new Error('A camera picture\'s sheet is odd'); sheets.push(p + 16); p += 16 + u32(b, p + 12); }
  if (b[p + 2] !== 0x4d || b[p + 3] !== 0x4b) throw new Error('A camera picture has no screen');
  const w = u16(b, p + 4), h = u16(b, p + 6);
  let q = p + 176;
  const ng = u16(b, q), na = u16(b, q + 2), later = new Set();
  q += 4;
  for (let i = 0; i < na; i++) { const n = u16(b, q + 2); q += 8; for (let f = 0; f < n; f++, q += 8) if (f) later.add(u16(b, q)); }
  const groups = [];
  for (let g = 0; g < ng; g++) {
    if (b[q + 14] !== 0xab) throw new Error('A camera picture\'s tiles are odd');
    const id = u32(b, q), z = u32(b, q + 4), pl = b[q + 8], n = u16(b, q + 12);
    groups.push({id, z, pl, at: q + 16, n}); q += 16 + n * 8;
  }
  const rgba = new Uint32Array(w * h).fill(0xff000000), c8 = v => Math.round(v * 255 / 31);
  for (const g of groups.filter(g => !later.has(g.id)).sort((a, c) => c.z - a.z)) {
    const pp = pal[g.pl];
    if (pp === undefined) continue;
    for (let i = 0; i < g.n; i++) {
      const r = g.at + i * 8, sh = sheets[b[r]], u = b[r + 1], v = b[r + 2], x = u16(b, r + 4), y = u16(b, r + 6);
      if (sh === undefined) continue;
      for (let j = 0; j < 16; j++) for (let k = 0; k < 16; k++) {
        const X = x + k, Y = y + j; if (X >= w || Y >= h) continue;
        const c = u16(b, pp + b[sh + (v + j) * 128 + u + k] * 2);
        if (c) rgba[Y * w + X] = (c8(c & 31) | c8(c >> 5 & 31) << 8 | c8(c >> 10 & 31) << 16 | 0xff000000) >>> 0;
      }
    }
  }
  return {w, h, rgba};
}
/* every camera: [{name: 'cam/<the file's first sector>', file}] (the Link page finds the one on screen by the sector at P+0x168) */
function cams(d) {
  return Object.keys(d.files).filter(n => /^MDT\/[A-Z0-9]+\/[A-Z0-9]+\.MDT$/.test(n)).sort().map(n => ({name: 'cam/' + d.files[n].lba, file: n}));
}
/* one camera's picture: section 0 of its file */
async function camOf(d, file) {
  const h = await d.range(file, 0, 76), S = sections(h);
  if (!S) throw new Error(file + ' is not a room file');
  return cam(await d.range(file, S[0][0], S[0][1]));
}

/* ---- section 2: the script ---- */
const LEN = new Uint8Array(256);
[[1, 1], [4, 5], [5, 5], [6, 5], [7, 6], [8, 4], [9, 6], [0x0c, 3], [0x0d, 1], [0x13, 1], [0x14, 2], [0x17, 5], [0x1b, 1], [0x1c, 1],
 [0x21, 3], [0x22, 3], [0x23, 3], [0x24, 5], [0x25, 1]].forEach(([o, n]) => { LEN[o] = n; });
for (let o = 0x30; o < 0x60; o++) LEN[o] = 1;

/* a message's text: skips the style code; new lines and pages become spaces */
function text(s, p) {
  let t = '';
  for (let i = p + 2; s[i] && s[i + 1]; i += 2) {
    const c = (s[i] & 15) | (s[i + 1] & 15) << 4;
    t += c === 8 || c === 9 ? ' ' : c >= 32 && c < 127 ? String.fromCharCode(c) : '';
  }
  return t.replace(/\s+/g, ' ').trim();
}
function plain(s, p) { let t = ''; while (s[p] >= 32 && s[p] < 127) t += String.fromCharCode(s[p++]); return t; }

/* story-flag tests, kept as sets of [flag, value] (the test is true when every pair in any one set holds; see simplest) */
const dAnd = (a, b) => simplest(a.flatMap(x => b.map(y => x.concat(y))));
const dOr = (a, b) => simplest(a.concat(b));
const dNot = a => a.reduce((acc, t) => dAnd(acc, t.map(([f, v]) => [[f, !v]])), [[]]);
const always = d => d.some(k => !k.length);
const isE = v => !!(v && v.e);

/* the script read as routines, each a list of what it does in order: {k:'case', v, n, at, to} (a switch case on value v), {k:'if',
   e, at, to} (if flag test e holds; to = where its "else" starts), {k:'jmp', at, to}, {k:'b', id, a, at} (a game routine and its
   arguments), {k:'call', t, a, at}. Values: numbers, {s: data offset}, {p: frame offset}, {e: flag test}, or null. Flag tests: game
   routine 52 (a flag), compared with a number (0x52), and joined by "a && b" (dup; jump-if-zero past b; pop; b) or "a || b"
   (the same with jump-if-not-zero). Null when the code doesn't read. */
function script(s) {
  if (s.length < 28 || String.fromCharCode.apply(null, s.subarray(4, 20)) !== 'SACNOTH RURI0110') return null;
  const end = 24 + u32(s, 20), data = end + 4, fns = [], sh = [];
  let p = 24, fn = null, st = [];
  const top = () => st[st.length - 1];
  while (p < end) {
    const op = s[p], n = LEN[op];
    if (!n || p + n > end) return null;
    const at = p - 24;
    while (sh.length && sh[sh.length - 1].at === at) {
      const j = sh.pop(), b = st.pop();
      st.push(isE(j.a) && isE(b) ? {e: j.or ? dOr(j.a.e, b.e) : dAnd(j.a.e, b.e)} : null);
    }
    if (op === 0x0c) { fn = {at, items: []}; fns.push(fn); st = []; sh.length = 0; }
    else if (op === 0x17) st.push(s32(s, p + 1));
    else if (op === 0x24) { const a = u32(s, p + 1); st.push(a & 0x80000000 ? {s: data + (a & 0x7fffffff)} : null); }
    else if (op >= 0x21 && op <= 0x23) st.push({a: s16(s, p + 1)});
    else if (op === 0x13) { const v = st.pop(); st.push(v && v.a !== undefined ? {p: v.a} : null); }
    else if (op === 0x1c && (s[p + 1] === 0x05 || s[p + 1] === 0x06) && s[p + 6] === 0x25) {
      sh.push({at: u32(s, p + 2), a: st.pop(), or: s[p + 1] === 0x06}); p += 7; continue;
    }
    else if (op === 0x1c) st.push(top());
    else if (op === 0x25) st.pop();
    else if (op === 0x30) { const v = st.pop(); st.push(typeof v === 'number' ? -v : null); }
    else if (op === 0x52 && s[p + 1] === 0x05 && s[p - 5] === 0x17 && s[p - 6] === 0x1c && fn) {
      const k = st.pop(); st.pop(); fn.items.push({k: 'case', v: top(), n: k, at, to: u32(s, p + 2)}); p += 6; continue;
    }
    else if (op === 0x52) {
      const b = st.pop(), a = st.pop();
      st.push(isE(a) && typeof b === 'number' ? {e: b ? a.e : dNot(a.e)} : isE(b) && typeof a === 'number' ? {e: a ? b.e : dNot(b.e)} : null);
    }
    else if (op >= 0x31 && op < 0x60) { st.pop(); st.pop(); st.push(null); }
    else if (op === 0x1b) { const v = st.pop(); st.pop(); st.push(v); }
    else if (op === 0x08) {
      const a = st.splice(Math.max(0, st.length - s[p + 3]), s[p + 3]), id = a.pop();
      if (fn) fn.items.push({k: 'b', id, a, at});
      st.push(id === 52 && typeof a[0] === 'number' ? {e: [[[a[0], true]]]} : null);
    }
    else if (op === 0x09 || op === 0x07) { const a = st.splice(Math.max(0, st.length - s[p + 5]), s[p + 5]); if (fn) fn.items.push({k: 'call', t: u32(s, p + 1), a, at}); st.push(null); }
    else if (op === 0x05 || op === 0x06) { const v = st.pop(); if (fn) fn.items.push({k: 'if', e: isE(v) ? op === 0x05 ? v.e : dNot(v.e) : null, at, to: u32(s, p + 1)}); }
    else if (op === 0x01 || op === 0x04 || op === 0x0d) { if (op === 0x04 && fn) fn.items.push({k: 'jmp', at, to: u32(s, p + 1)}); st = []; }
    p += n;
  }
  for (let i = 0; i < fns.length; i++) fns[i].end = i + 1 < fns.length ? fns[i + 1].at : end - 24;
  return {fns, s, data};
}

/* the room file a "go to a room" call names, and the room's number (3 places before it) */
const GO = {12: 1, 13: 1, 14: 1, 15: 1};
function goes(sc, it) {
  if (it.k !== 'b' || !GO[it.id]) return null;
  for (let i = it.a.length - 1; i >= 3; i--) {
    const v = it.a[i];
    if (v && v.s !== undefined) {
      const f = plain(sc.s, v.s), m = /\\MDT\\[A-Z0-9]+\\([A-Z0-9]+)\.MDT/.exec(f);
      if (m && typeof it.a[i - 3] === 'number') return {room: it.a[i - 3], file: m[1], warp: it.id === 14};
    }
  }
  return null;
}
const str = (sc, v) => v && v.s !== undefined ? text(sc.s, v.s) : '';
const fnAt = (sc, t) => sc.fns.find(f => f.at === t);

/* the innermost switch case around an item in a routine */
function caseOf(fn, it) {
  let c = null;
  for (const x of fn.items) if (x.k === 'case' && x.at < it.at && it.at < x.to && (!c || x.at > c.at)) c = x;
  return c;
}

/* the flag test a place in a routine sits under (all its ifs and elses on flags together), and the innermost branch around it, of
   any test or switch case, [from, to) */
function branches(fn, X) {
  let c = [[]], lo = fn.at, hi = fn.end;
  for (const i of fn.items) {
    if (i.k !== 'if' && i.k !== 'case' || i.at >= X) continue;
    let a = -1, b = -1, e = i.e, then = true;
    if (X < i.to) { a = i.at; b = i.to; }
    else if (i.k === 'if') {
      const j = fn.items.find(y => y.k === 'jmp' && y.at === i.to - 5);
      if (j && j.to > i.to && X < j.to) { a = i.to; b = j.to; then = false; }
    }
    if (a < 0) continue;
    if (e) c = dAnd(c, then ? e : dNot(e));
    if (b - a < hi - lo) { lo = a; hi = b; }
  }
  return {c, lo, hi};
}

/* sets of [flag, value] (any one set opening the door), made as short as they go: a set that tests a flag both ways can't happen;
   two sets differing only in one flag's value are one set without it; a set holding all of another set adds nothing */
function simplest(open) {
  let o = [];
  for (const k of open) {
    const m = new Map();
    let bad = false;
    for (const [f, v] of k) { if (m.has(f) && m.get(f) !== v) bad = true; m.set(f, v); }
    if (!bad) o.push(m);
  }
  const has = (a, b) => [...b].every(([f, v]) => a.get(f) === v);   /* a holds all of b */
  for (let again = true; again;) {
    again = false;
    o = o.filter((a, i) => !o.some((b, j) => j !== i && has(a, b) && (a.size > b.size || j < i)));
    outer: for (let i = 0; i < o.length; i++) for (let j = i + 1; j < o.length; j++) {
      const a = o[i], b = o[j];
      if (a.size !== b.size) continue;
      const diff = [...a].filter(([f, v]) => b.get(f) !== v);
      if (diff.length === 1 && b.has(diff[0][0])) {
        const m = new Map(a); m.delete(diff[0][0]); o.splice(j, 1); o[i] = m; again = true; break outer;
      }
    }
  }
  return o.map(m => [...m].sort((x, y) => x[0] - y[0]));
}

/* the middle of a zone's triangles (area-weighted) */
function spot(tris, zone) {
  let sx = 0, sz = 0, sa = 0;
  for (const t of tris) {
    if (t[6] !== zone) continue;
    const a = Math.abs((t[2] - t[0]) * (t[5] - t[1]) - (t[4] - t[0]) * (t[3] - t[1])) / 2 + 1e-6;
    sx += a * (t[0] + t[2] + t[4]) / 3; sz += a * (t[1] + t[3] + t[5]) / 3; sa += a;
  }
  return sa ? [Math.round(sx / sa), Math.round(sz / sa)] : null;
}

/* one room from its file: {file, tris, exits, items, save, seen, cap, goes: {file: room} (every room its script names)} */
function room(b, name) {
  const S = sections(b);
  if (!S) throw new Error(name + ' is not a room file');
  const tris = floor(b, S[1][0]);
  const sc = script(b.subarray(S[2][0], S[2][0] + S[2][1]));
  const out = {file: name, tris, exits: [], items: [], save: null, seen: null, cap: '', goes: {}};
  if (!sc) return out;
  const zones = new Set(tris.map(t => t[6]));
  /* every room this script can go to, and which routines do it */
  const doors = new Map();
  for (const f of sc.fns) for (const it of f.items) { const g = goes(sc, it); if (g) { out.goes[g.file.slice(0, 5)] = g.room; if (!g.warp) (doors.get(f) || doors.set(f, []).get(f)).push([it, g]); } }
  /* who calls what, under which case; a routine's zone is the case it's called under, through up to three callers */
  const calls = [];
  for (const f of sc.fns) for (const it of f.items) if (it.k === 'call') { const c = caseOf(f, it); calls.push({f, it, c, to: fnAt(sc, it.t)}); }
  const zoneOf = (fn, depth, any) => {
    for (const x of calls) if (x.to === fn) {
      if (x.c && typeof x.c.n === 'number' && (zones.has(x.c.n) || any && x.c.n > 0 && x.c.n < 96)) return x.c.n;
      if (!x.c && depth < 3) { const z = zoneOf(x.f, depth + 1, any); if (z !== null) return z; }
    }
    return null;
  };
  /* exits */
  for (const [to, list] of doors) {
    /* a floor zone; else an event of the room's (something looked at or used: no spot on the floor) */
    const zone = zoneOf(to, 0, false) ?? zoneOf(to, 0, true);
    if (zone === null) continue;
    const c = {n: zone};
    const rooms = [...new Set(list.map(([, g]) => g.room))];
    const ex = {zone: c.n, to: rooms, at: spot(tris, c.n)};
    /* locked: the door only opens under flag tests. open = the sets of [flag, value] that each let it open; the message, one the
       routine shows in a branch with no way through */
    const open = simplest(list.flatMap(([it]) => branches(to, it.at).c));
    if (open.length && !always(open)) {
      ex.lock = {open, msg: ''};
      for (const x of to.items) {   /* not in a branch that sets a flag (using something on the door, not a closed door) */
        if (x.k !== 'b' || x.id !== 60 || !str(sc, x.a[2])) continue;
        const r = branches(to, x.at), inR = y => y.at >= r.lo && y.at < r.hi;
        if (!always(r.c) && !list.some(([it]) => inR(it)) && !to.items.some(y => y.k === 'b' && y.id === 53 && inR(y))) { ex.lock.msg = str(sc, x.a[2]); break; }
      }
    }
    if (!out.exits.some(e => e.zone === ex.zone && e.to.join() === ex.to.join())) out.exits.push(ex);
  }
  /* items: a call with (flag, event, the got message, the found message, item); the event is the floor zone, or (an item behind a
     puzzle) a number of its own. The name: the quoted part of the got message. Its spot: the call with (flag, event, z, y, x, item),
     else the zone's triangles, else none (a story gift) */
  /* hid: the pickup routine sets the flag itself rather than through the helper that also clears the item's marker (Koudelka Link
     0.7 drew these dashed) */
  for (const {it, to} of calls) {
    const a = it.a;
    if (a.length < 6 || typeof a[0] !== 'number' || typeof a[1] !== 'number' || typeof a[4] !== 'number' || !str(sc, a[3])) continue;
    const m = /"([^"]+)"/.exec(str(sc, a[2]));
    if (!m || out.items.some(x => x.f === a[0])) continue;
    const x = {zone: a[1], f: a[0], item: a[4], name: m[1], at: null};
    if (to && to.items.some(y => y.k === 'b' && y.id === 53)) x.hid = 1;
    out.items.push(x);
  }
  for (const {it} of calls) {
    const a = it.a, x = out.items.find(i => i.f === a[0] && i.zone === a[1]);
    if (x && !x.at && a.length >= 7 && [2, 3, 4, 5].every(k => typeof a[k] === 'number') && a[5] === x.item) x.at = [a[4], a[2]];
  }
  for (const x of out.items) if (!x.at && zones.has(x.zone)) x.at = spot(tris, x.zone);
  /* gifts: game routine 115 (give item) with a 53 (set flag) next to it in one switch case, and maybe a message with the item's name
     in quotes after it. Unnamed without one (the page names items by number from what it has seen in the inventory) */
  for (const f of sc.fns) for (const it of f.items) {
    if (it.k !== 'b' || it.id !== 115 || typeof it.a[0] !== 'number') continue;
    const c = caseOf(f, it), inC = x => !c || (x.at > c.at && x.at < c.to);
    const sets = f.items.filter(x => (x.k === 'b' && x.id === 53 || x.k === 'call' && x.a.length === 2 && x.a[1] === it.a[0]) && typeof x.a[0] === 'number' && inC(x));
    const set = sets.sort((x, y) => Math.abs(x.at - it.at) - Math.abs(y.at - it.at))[0];
    const msg = f.items.find(x => x.k === 'b' && x.id === 60 && x.at > it.at && inC(x) && /"[^"]+"/.test(str(sc, x.a[2])));
    const m = msg && /"([^"]+)"/.exec(str(sc, msg.a[2]));
    if (!set || out.items.some(x => x.f === set.a[0])) continue;
    const g = {zone: null, f: set.a[0], item: it.a[0], name: m ? m[1] : '', at: null};
    for (const {it: p} of calls) if (!g.at && p.a.length >= 6 && p.a[0] === g.f && p.a[5] === g.item && [2, 4].every(k => typeof p.a[k] === 'number')) g.at = [p.a[4], p.a[2]];
    out.items.push(g);
  }
  /* the starting routine: it sets the room's "seen" flag and calls the shared setup first thing (one that also loads the room's
     battles, if more than one) */
  const firsts = sc.fns.filter(f => f.items.length > 1 && f.items[0].k === 'b' && f.items[0].id === 53 && typeof f.items[0].a[0] === 'number' && f.items[1].k === 'call');
  const start = firsts.find(f => f.items.some(x => x.k === 'b' && x.id === 145)) || firsts[0] || sc.fns.find(f => f.items.some(x => x.k === 'b' && x.id === 145));
  if (start) {
    const seen = start.items.find(x => x.k === 'b' && x.id === 53 && typeof x.a[0] === 'number');
    if (seen) out.seen = seen.a[0];
    const cap = start.items.find(x => x.k === 'b' && x.id === 60 && x.a[0] === 224 && x.a[2] && x.a[2].s !== undefined && sc.s[x.a[2].s] === 0x60 && sc.s[x.a[2].s + 1] === 0x60 && str(sc, x.a[2]));
    if (cap) out.cap = str(sc, cap.a[2]);
  }
  /* the save point */
  if (zones.has(160)) {
    let name = '';
    for (const f of sc.fns) for (const it of f.items) {
      if (name || it.k !== 'b' || it.id !== 60) continue;
      const c = caseOf(f, it), t = str(sc, it.a[2]);
      if (c && c.n === 15 && t && t.length <= 40 && !/^\./.test(t) && !/[.?!]$/.test(t)) name = t;
    }
    if (!name) name = out.cap;
    out.save = {at: spot(tris, 160), name};
  }
  return out;
}

/* one file of each room: Map of area + room number (its first five letters) -> the file */
function firsts(d) {
  const first = new Map();
  for (const n of Object.keys(d.files).filter(n => /^MDT\/[A-Z0-9]+\/[A-Z0-9]+\.MDT$/.test(n)).sort()) { const k = n.split('/').pop().slice(0, 5); if (!first.has(k)) first.set(k, n); }
  return first;
}

/* ---- section 3: what lives in a room (0.14, worked out from Disc 1 by numbers; tests/kit/foes_test.js reads every set both ways).
   Entries of 8 bytes: u32 the sector (from the start of the disc) and u32 the length of a battle's set in MONSTER/BIM.AR, length 0 for
   none. Five entries (rooms 22 and 54 have two lots of five, one for each time you're there): the first is the room's scripted fight,
   the other four are the groups its random battles pick from; how often each comes isn't in here, so nobody should say so.
   In a set the enemies' records start at +40960, each on a 2048-byte boundary: 1164 bytes (byte 0 the kind: the enemy's type is 256 +
   the kind; byte 2 not 0 for a boss; +40 and +41 the first and last item it can leave, 0 none), then its model, "0112" with the size of
   all but its first 12 bytes at +8. The next record is on the next boundary after the model; no "0112" there ends the set. Two or
   three small reads a set, so the 43 MB archive isn't read through.
   rooms: build()'s. -> {v: 1, rooms: {n: {r: [the random groups, each a list of types], s: [the scripted fights' types]}},
   kinds: {type: [boss, first item, last item]}}; a room with neither has no entry */
async function foes(d, rooms, tick) {
  const BIM = 'MONSTER/BIM.AR', ar = d.files[BIM], first = firsts(d), sets = {}, out = {}, kinds = {}, ids = Object.keys(rooms);
  if (!ar) throw new Error('The monsters\' archive is missing');
  async function set(lba, len) {
    if (sets[lba]) return sets[lba];
    const o = (lba - ar.lba) * 2048, r = [];
    for (let q = 40960; q + 1184 <= len && r.length < 8;) {
      const b = await d.range(BIM, o + q, 1184), m = 1164;
      if (!b || b.length < 1184 || b[m] !== 0x30 || b[m + 1] !== 0x31 || b[m + 2] !== 0x31 || b[m + 3] !== 0x32) break;
      const t = 256 + b[0]; r.push(t); if (!kinds[t]) kinds[t] = [b[2] ? 1 : 0, b[40], b[41]];
      q = Math.ceil((q + m + 12 + u32(b, m + 8)) / 2048) * 2048;
    }
    return sets[lba] = r;
  }
  for (let i = 0; i < ids.length; i++) {
    const n = first.get(rooms[ids[i]].file), h = n && await d.range(n, 0, 76), S = h && sections(h);
    if (S && S[3][1] >= 40 && S[3][1] <= 800) {
      const b = await d.range(n, S[3][0], S[3][1]), r = [], s = [];
      for (let k = 0; k * 8 + 8 <= b.length; k++) {
        const lba = u32(b, k * 8), len = u32(b, k * 8 + 4);
        if (!len || lba < ar.lba || (lba - ar.lba) * 2048 + len > ar.size) continue;
        const g = (await set(lba, len)).slice().sort((x, y) => x - y);
        if (!g.length) continue;
        if (k % 5 === 0) { for (const t of g) if (!s.includes(t)) s.push(t); }
        else if (!r.some(x => x.join() === g.join())) r.push(g);
      }
      if (r.length || s.length) out[ids[i]] = {r, s};
    }
    if (tick) await tick(i + 1, ids.length);
  }
  return {v: 1, rooms: out, kinds};
}

/* every room: reads one file of each (sections 1 and 2 only), numbers them from the scripts' own "go to" calls. read is KDArt.iso's
   disc ({files, range}); tick(n, of) reports progress and may wait; pic(name, picture), if given, gets each room's plan as
   'room/<n>' (plan(), above; its frame is kept in the room as plan: {w, h, x0, z0, k}: picture x = (x - x0) * k, y = (z0 - z) * k).
   -> {v, rooms: {n: {...}}} */
async function build(d, tick, pic) {
  const first = firsts(d), rooms = [], ids = {};
  let i = 0;
  for (const [k, n] of first) {
    const h = await d.range(n, 0, 76), S = sections(h);
    if (!S) continue;
    const lo = S[1][0], hi = S[2][0] + S[2][1], part = await d.range(n, lo, hi - lo);
    const b = new Uint8Array(hi); b.set(h.subarray(0, 76), 0); b.set(part, lo);
    const r = room(b, k);
    r.t3 = floor3(b, S[1][0]);
    rooms.push(r);
    for (const f in r.goes) if (ids[f] === undefined) ids[f] = r.goes[f];
    if (tick) await tick(++i, first.size);
  }
  const out = {};
  for (const r of rooms) {
    const id = ids[r.file];
    if (id === undefined) continue;
    const ex = r.exits.map(e => Object.assign({}, e, {to: e.to.filter(t => t !== id)})).filter(e => e.to.length);
    const p = plan(r.t3, ex.map(e => e.zone));
    out[id] = {file: r.file, cap: r.cap, seen: r.seen, tris: r.tris, exits: ex, items: r.items, save: r.save,
      plan: {w: p.w, h: p.h, x0: p.x0, z0: p.z0, k: +p.k.toPrecision(6)}};
    if (pic) { await pic('room/' + id, p); if (tick) await tick(i, first.size); }
  }
  return {v: 2, rooms: out};
}

/* the map as base64 of UTF-8 JSON, for App.kitWrite */
function json64(o) {
  const u = new TextEncoder().encode(JSON.stringify(o));
  let t = '';
  for (let i = 0; i < u.length; i += 0x8000) t += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
  return typeof btoa === 'function' ? btoa(t) : Buffer.from(u).toString('base64');
}

const api = {sections, floor, floor3, plan, cam, cams, camOf, script, text, room, build, foes, json64};
if (typeof module !== 'undefined' && module.exports) module.exports = api;
G.KDMap = api;
})(typeof window !== 'undefined' ? window : globalThis);
