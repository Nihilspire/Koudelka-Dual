/* kdart.js (Koudelka Dual 0.3, 0.4): the game's own pictures, read from the player's disc on the device. Nothing from the game ships in
   the app (Dual Playbook rule 3); this file holds only how the disc is laid out and how its pictures are stored.

   The disc: ISO 9660 (KDArt.iso(sec) lists every file; sec(n) gives a sector's 2048 bytes of user data, from rahash.js's RH.open,
   which reads a .chd through chd.js + zstd.js, a .bin or an .iso).
   Koudelka's picture files (established 2026-12-09 from the four USA discs; every DATA file is the same on all four):
   - .TEX: u32 0xFFFFFFFF, u32 id, u32 file size, u16 1, u16 width, u16 height, u8 1, u8 bits per pixel (8), u32 0; then the
     palette (256 PlayStation colours) and the pixels, one byte each.
     DATA/BACK1.TEX and BACK2.TEX are the title screen's picture, 320 x 240 in two 160-wide halves (the title screen's video memory
     holds exactly these, driver state 2026-12-09; LOGOL/LOGOR.TEX are byte-for-byte the same two files). DATA/LOGO8.TEX is a
     160 x 32 wordmark on a see-through ground.
   - TX4 / TX8 ("TX4 ", "TX8 ", "TX41", "TX81"): entries back to back, each u32 magic, u32 entry size, u16 width, u16 height,
     u8 bits per pixel (4 or 8), three bytes 0xAB, the palettes (16 or 256 colours each; as many as the entry size leaves room for:
     one in most, four in MENU/TAROT.KD8 and MENU/MEMFONT.TX4, 2026-12-09), the pixels.
     MENU/TAROT.KD8 (a TX81, 128 x 256): the party's four tarot cards, 52 x 96 each in a 2 x 2 grid of 64 x 128 cells; card k is in
     cell k under palette k. MENU/MEMFONT.TX4 (a TX41, 256 x 256, the in-game menu's sheet): the party's 32 x 40 faces at (32k, 0)
     under palette k, k = 0 to 2 (cell 3 is empty). Cards and faces 0, 1, 2 match Koudelka Dual 0.1's card0-2 and face0-2 pixel for
     pixel; k is taken to be the character id (0 Koudelka, 1 Edward, 2 James), the order both files and the game's ids use.
   A PlayStation colour of 0x0000 is see-through. */
(function (G) {
'use strict';
const u16 = (b, p) => b[p] | b[p + 1] << 8, u32 = (b, p) => (b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24) >>> 0;

/* a PlayStation colour (5 bits a channel) to RGBA packed little-end (R in the low byte, as an ImageData's Uint32 view on Android);
   0x0000 is see-through */
function col(v) { if (!v) return 0; const r = v & 31, g = v >> 5 & 31, b = v >> 10 & 31;
  return ((r << 3 | r >> 2) | (g << 3 | g >> 2) << 8 | (b << 3 | b >> 2) << 16 | 255 << 24) >>> 0; }
function pic(b, clutOff, ncol, pixOff, w, h, bpp) {
  const clut = new Uint32Array(ncol); for (let i = 0; i < ncol; i++) clut[i] = col(u16(b, clutOff + i * 2));
  const rgba = new Uint32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const v = bpp === 4 ? (b[pixOff + ((y * w + x) >> 1)] >> ((x & 1) * 4)) & 15 : b[pixOff + y * w + x];
    rgba[y * w + x] = clut[v]; }
  return { w, h, rgba };
}
/* a .TEX file, or null */
function tex(b) { if (!b || b.length < 24 || u32(b, 0) !== 0xFFFFFFFF) return null;
  const w = u16(b, 14), h = u16(b, 16), bpp = b[19]; if ((bpp !== 8 && bpp !== 4) || !w || !h) return null;
  const n = bpp === 8 ? 256 : 16; if (24 + n * 2 + w * h * bpp / 8 > b.length) return null;
  return pic(b, 24, n, 24 + n * 2, w, h, bpp); }
/* a TX4 / TX8 file's entries, each under its palette k (0 if it has no palette k) */
function tx(b, k) { const out = []; let p = 0;
  while (p + 16 <= b.length && b[p] === 0x54 && b[p + 1] === 0x58) {
    const size = u32(b, p + 4), w = u16(b, p + 8), h = u16(b, p + 10), bpp = b[p + 12];
    if (!size || (bpp !== 4 && bpp !== 8) || p + size > b.length) break; const n = bpp === 8 ? 256 : 16;
    const pals = Math.max(1, Math.floor((size - 16 - w * h * bpp / 8) / (n * 2))), q = k > 0 && k < pals ? k : 0;
    out.push(pic(b, p + 16 + q * n * 2, n, p + 16 + pals * n * 2, w, h, bpp)); p += size; }
  return out; }
/* side by side: pictures of the same height into one */
function join(list) { const h = list[0].h, w = list.reduce((s, p) => s + p.w, 0), rgba = new Uint32Array(w * h); let x0 = 0;
  for (const p of list) { for (let y = 0; y < h; y++) rgba.set(p.rgba.subarray(y * p.w, (y + 1) * p.w), y * w + x0); x0 += p.w; }
  return { w, h, rgba }; }
const lum = c => (c & 255) * 0.3 + (c >> 8 & 255) * 0.59 + (c >> 16 & 255) * 0.11;
/* the box around a picture's ink: pixels that aren't see-through and (with dark > 0) brighter than that */
function inkBox(p, dark) { let x0 = p.w, y0 = p.h, x1 = -1, y1 = -1;
  for (let y = 0; y < p.h; y++) for (let x = 0; x < p.w; x++) { const c = p.rgba[y * p.w + x];
    if (c && (!dark || lum(c) > dark)) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } }
  return x1 < 0 ? null : { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 }; }
function crop(p, r) { const rgba = new Uint32Array(r.w * r.h);
  for (let y = 0; y < r.h; y++) rgba.set(p.rgba.subarray((r.y + y) * p.w + r.x, (r.y + y) * p.w + r.x + r.w), y * r.w);
  return { w: r.w, h: r.h, rgba }; }
function pad(r, n, p) { const x = Math.max(0, r.x - n), y = Math.max(0, r.y - n);
  return { x, y, w: Math.min(p.w, r.x + r.w + n) - x, h: Math.min(p.h, r.y + r.h + n) - y }; }
/* numbers only (the tests' way to check a picture without looking at it): size, ink, colours and a hash */
function measure(p) { let ink = 0; const cols = new Set(); let h = 2166136261;
  for (const c of p.rgba) { if (c) { ink++; cols.add(c); } h = Math.imul(h ^ (c & 0xFFFFFF), 16777619) >>> 0; }
  return { w: p.w, h: p.h, ink, colours: cols.size, hash: h.toString(16) }; }

/* ISO 9660: every file on the disc, {NAME/PATH: {lba, size}}; read(name) gives its bytes */
async function iso(sec) {
  const files = {};
  async function walk(lba, size, pre, depth) {
    if (depth > 8) return;
    for (let s = 0; s < Math.ceil(size / 2048); s++) { const b = await sec(lba + s); if (!b) return; let p = 0;
      while (p < 2048 && b[p]) { const L = b[p + 32]; let name = ''; for (let i = 0; i < L; i++) name += String.fromCharCode(b[p + 33 + i]);
        if (name !== '\0' && name !== '\x01') { const ext = u32(b, p + 2), sz = u32(b, p + 10);
          if (b[p + 25] & 2) await walk(ext, sz, pre + name + '/', depth + 1); else files[(pre + name).replace(/;1$/, '').toUpperCase()] = { lba: ext, size: sz }; }
        p += b[p]; } } }
  const pvd = await sec(16);
  if (!pvd || String.fromCharCode(pvd[1], pvd[2], pvd[3], pvd[4], pvd[5]) !== 'CD001') throw new Error('This file is not a PlayStation disc image.');
  await walk(u32(pvd, 158), u32(pvd, 166), '', 0);
  /* len bytes of a file from off (only the sectors they're in: MONSTER/BIM.AR is 43 MB and is read a piece at a time) */
  async function range(n, off, len) { const f = files[n]; if (!f) return null; off = Math.max(0, off); len = Math.max(0, Math.min(len, f.size - off));
    const out = new Uint8Array(len); let done = 0;
    while (done < len) { const p = off + done, s = await sec(f.lba + Math.floor(p / 2048)), o = p % 2048, k = Math.min(2048 - o, len - done);
      out.set(s.subarray(o, o + k), done); done += k; }
    return out; }
  return { files, has: n => !!files[n], size: n => files[n] ? files[n].size : 0, range, read: n => files[n] ? range(n, 0, files[n].size) : Promise.resolve(null) };
}

/* is it Koudelka? SYSTEM.CNF names one of the four USA discs */
const IDS = ['SLUS_010.51', 'SLUS_011.00', 'SLUS_011.01', 'SLUS_011.02'];
function discNo(d) { for (let i = 0; i < 4; i++) if (d.has(IDS[i])) return i + 1; return 0; }

/* the kit: the pictures the pages show. steps(d) lists them (so the menu can count them), make(d, name) makes one:
   border (0.24): the room that lies beside the game (RoomBorder.java; the menu's PICTURE > BORDER), the picture of one camera (BORDER),
     dot for dot as on the disc. cam/<sector> has the same one as a JPEG, which smears the finest colours, and here they show enlarged;
   title, word: the title picture and the wordmark (above);
   sacnoth (0.4): SACNOTH's card from the opening movie (MOVIE/SC00.STR, frame 140 of the 129-158 it holds still, after Infogrames'
     logo; kdstr.js), cut to its ink, its black made see-through (each pixel's alpha its brightest channel) so it lies on any ground;
   card/0-2 (0.4): the party's tarot cards, Koudelka, Edward and James (the id at character +0x404), from MENU/TAROT.KD8 (above);
   face/0-2 (0.4): their 32 x 40 faces from the in-game menu's sheet, MENU/MEMFONT.TX4 (above). Until 0.3 these were heads drawn from
     the battle models (kdmonster.js's portraits, no longer used);
   foe/100-1a1: each enemy type (the u16 at enemy +0x404), drawn from its model in MONSTER/BIM.AR in its idle pose (kdmonster.js);
   it/1-136 (0.6): the items' pictures, 128 x 128, from MENU/ITEMS/001.TX8: entry k is item k + 1 (all 136 equal Koudelka Dual 0.1's
     item pictures by numbers), each entry on a 2048-byte boundary (the rest of its last sector 0xFF); 115, 118 and 120 are blank;
   cam/<sector> (0.6): each camera's picture, section 0 of its room file (kdmap.js's cam), named by the file's first sector as the game
     has it at P+0x168 while that camera is up; the menu keeps these as JPEG (jpg64). One is all black (OMO01030.MDT, sector 50702;
     0.1 had none for it). The rooms' plans (room/<n>) come with the map (kdmap.js's build).
   desc/<id>-<page> (0.8): the items' descriptions, as the game keeps them: pictures of text (black letters, a tan shadow, nothing
     behind: the game draws them on its parchment window), MENU/ITEMS/001.TX4, 230 TX41 entries of 256 x 128, 4 bits, each on a
     2048-byte boundary. MENU/ITEMS/EXPLAIN.BIN says how many pages each item has: byte id (1 to 136; byte 0 and the tail are 0xFF),
     1 for most, more for the letters and diaries; item id's pages follow those of ids 1 to id - 1 (established 2026-12-16: the
     counts add up to the 230 entries, and the many-page items are exactly the three whose item picture is blank, with the wide
     entries). Each page is cut to the full width and down to 4 rows under its ink. Nine pages are blank (the "nothing equipped"
     items among them): the menu keeps them as {none: 1}.
   blank(p): nothing to see (every pixel clear or black); the menu keeps such a picture as {none: 1}, no file. */
const BORDER = 'MDT/AZU/AZU01020.MDT';
const KIT = ['border', 'title', 'word', 'sacnoth', 'card/0', 'card/1', 'card/2', 'face/0', 'face/1', 'face/2'];
const MAP = () => G.KDMap || (typeof require !== 'undefined' ? require('./kdmap.js') : null);   /* the menu loads kdmap.js after this */
function blank(p) { for (const c of p.rgba) if ((c >>> 24) && (c & 0xFFFFFF)) return false; return true; }
/* the TX entries of a file whose entries each start a sector */
function txSectors(b) { const out = []; let p = 0;
  while (p + 16 <= b.length) {
    if (b[p] !== 0x54 || b[p + 1] !== 0x58) { p = (Math.floor(p / 2048) + 1) * 2048; continue; }
    const size = u32(b, p + 4); if (!size) break;
    out.push(tx(b.subarray(p, p + size))[0]); p += size; }
  return out; }
const ITEMS = new WeakMap();
async function items(d) { let l = ITEMS.get(d); if (!l) { const b = await d.read('MENU/ITEMS/001.TX8'); l = b ? txSectors(b) : []; ITEMS.set(d, l); } return l; }
/* the items' descriptions (0.8): {pages: [id] = how many, first: [id] = its first entry, list: the 230 entries}, or null if the disc
   hasn't them as Koudelka keeps them */
const DESC = new WeakMap();
async function descs(d) {
  if (DESC.has(d)) return DESC.get(d);
  let out = null;
  if (d.has('MENU/ITEMS/001.TX4') && d.has('MENU/ITEMS/EXPLAIN.BIN')) {
    const e = await d.read('MENU/ITEMS/EXPLAIN.BIN'), b = await d.read('MENU/ITEMS/001.TX4'), list = b ? txSectors(b) : [];
    const pages = [0], first = [0]; let n = 0;
    for (let id = 1; id < e.length && e[id] !== 0xFF; id++) { pages.push(e[id]); first.push(n); n += e[id]; }
    if (pages.length > 100 && n === list.length && list.every(p => p && p.w === 256 && p.h === 128)) out = { pages, first, list };
  }
  DESC.set(d, out); return out;
}
/* a page cut to the full width and down to 4 rows under its ink (a blank one as it is) */
function descCut(p) { const box = inkBox(p, 0); return box ? crop(p, { x: 0, y: 0, w: p.w, h: Math.min(p.h, box.y + box.h + 4) }) : p; }
const MON = G.KDMonster || (typeof require !== 'undefined' ? require('./kdmonster.js') : null);
const STR = G.KDStr || (typeof require !== 'undefined' ? require('./kdstr.js') : null);
/* the disc as kdmonster.js reads it (whole files, or a piece of one), one per disc */
const MR = new WeakMap();
function mread(d) { let r = MR.get(d); if (!r) { r = p => d.read(p); r.range = (p, o, n) => d.range(p, o, n); r.size = p => d.size(p); MR.set(d, r); } return r; }
async function steps(d) {
  const out = KIT.slice(); if (!MON) return out;
  for (const e of await MON.list(mread(d))) out.push('foe/' + e.type.toString(16));
  if (d.has('MENU/ITEMS/001.TX8')) for (let i = 1; i <= (await items(d)).length; i++) out.push('it/' + i);
  if (MAP()) for (const c of MAP().cams(d)) out.push(c.name);
  const ds = await descs(d);
  if (ds) for (let id = 1; id < ds.pages.length; id++) for (let k = 1; k <= ds.pages[id]; k++) out.push('desc/' + id + '-' + k);
  return out;
}
/* a picture on black to one on nothing: alpha = the brightest channel, the colour brought up to match (over black it looks the same) */
function unblack(p) { const rgba = new Uint32Array(p.w * p.h);
  for (let i = 0; i < rgba.length; i++) { const c = p.rgba[i], r = c & 255, g = c >> 8 & 255, b = c >> 16 & 255, a = Math.max(r, g, b);
    rgba[i] = a < 3 ? 0 : (Math.round(r * 255 / a) | Math.round(g * 255 / a) << 8 | Math.round(b * 255 / a) << 16 | a << 24) >>> 0; }
  return { w: p.w, h: p.h, rgba }; }
async function make(d, name) {
  if (name === 'border') return await MAP().camOf(d, BORDER);
  if (/^card\/[0-2]$/.test(name)) {
    const k = +name.slice(5), s = tx(await d.read('MENU/TAROT.KD8'), k)[0];
    if (!s || s.w !== 128 || s.h !== 256) throw new Error('The tarot cards aren\'t where Koudelka keeps them.');
    const cell = crop(s, { x: (k & 1) * 64, y: (k >> 1) * 128, w: 64, h: 128 }), box = inkBox(cell, 0);
    if (!box || box.w < 40 || box.h < 80) throw new Error('A tarot card came out empty.');
    return crop(cell, box);
  }
  if (/^face\/[0-2]$/.test(name)) {
    const k = +name.slice(5), s = tx(await d.read('MENU/MEMFONT.TX4'), k)[0];
    if (!s || s.w !== 256) throw new Error('The party\'s faces aren\'t where Koudelka keeps them.');
    const p = crop(s, { x: k * 32, y: 0, w: 32, h: 40 }); if (measure(p).ink < 600) throw new Error('A face came out empty.');
    return p;
  }
  if (name === 'sacnoth') {
    const f = await STR.frame(d, 'MOVIE/SC00.STR', 140), box = inkBox(f, 24);
    if (!box || box.w < 100 || box.h > 80) throw new Error('SACNOTH\'s card isn\'t where Koudelka keeps it.');
    return unblack(crop(f, pad(box, 2, f)));
  }
  if (/^foe\/[0-9a-f]+$/.test(name)) {
    const r = mread(d), type = parseInt(name.slice(4), 16), l = await MON.list(r), e = l.find(x => x.type === type);
    if (!e) throw new Error('No such enemy: ' + name);
    return await MON.picture(r, e.i);
  }
  if (/^it\/\d+$/.test(name)) {
    const p = (await items(d))[+name.slice(3) - 1];
    if (!p || p.w !== 128 || p.h !== 128) throw new Error('The items\' pictures aren\'t where Koudelka keeps them.');
    return p;
  }
  if (/^desc\/\d+-\d+$/.test(name)) {
    const ds = await descs(d), m = /^desc\/(\d+)-(\d+)$/.exec(name), id = +m[1], k = +m[2];
    if (!ds) throw new Error('The items\' descriptions aren\'t where Koudelka keeps them.');
    if (!(id >= 1 && id < ds.pages.length && k >= 1 && k <= ds.pages[id])) throw new Error('No such description: ' + name);
    return descCut(ds.list[ds.first[id] + k - 1]);
  }
  if (/^cam\/\d+$/.test(name)) {
    const c = MAP().cams(d).find(x => x.name === name);
    if (!c) throw new Error('No such camera: ' + name);
    return await MAP().camOf(d, c.file);
  }
  if (name === 'title') {   // the title screen's picture, cut to its ink (it stands on black)
    const a = tex(await d.read('DATA/BACK1.TEX')), b = tex(await d.read('DATA/BACK2.TEX'));
    if (!a || !b || a.h !== b.h) throw new Error('The title picture isn\'t where Koudelka keeps it.');
    const p = join([a, b]), box = inkBox(p, 16); if (!box) throw new Error('The title picture is blank.');
    return crop(p, pad(box, 2, p));
  }
  if (name === 'word') {    // the wordmark, cut to its ink
    const p = tex(await d.read('DATA/LOGO8.TEX')); if (!p) throw new Error('The wordmark isn\'t where Koudelka keeps it.');
    const box = inkBox(p, 0); if (!box) throw new Error('The wordmark is blank.');
    return crop(p, box);
  }
  throw new Error('No such picture: ' + name);
}

/* a picture to PNG bytes as base64, through a canvas (pages only) */
function png64(p) { const c = document.createElement('canvas'); c.width = p.w; c.height = p.h;
  const x = c.getContext('2d'), im = x.createImageData(p.w, p.h); new Uint32Array(im.data.buffer).set(p.rgba); x.putImageData(im, 0, 0);
  return c.toDataURL('image/png').split(',')[1]; }
/* the same as JPEG (the camera pictures: a tenth of the size) */
function jpg64(p, q) { const c = document.createElement('canvas'); c.width = p.w; c.height = p.h;
  const x = c.getContext('2d'), im = x.createImageData(p.w, p.h); new Uint32Array(im.data.buffer).set(p.rgba); x.putImageData(im, 0, 0);
  return c.toDataURL('image/jpeg', q || 0.88).split(',')[1]; }

const api = { iso, discNo, tex, tx, txSectors, blank, join, crop, inkBox, measure, unblack, steps, make, png64, jpg64, KIT, BORDER, col, descs };
if (typeof module !== 'undefined' && module.exports) module.exports = api; else G.KDArt = api;
})(typeof window !== 'undefined' ? window : globalThis);
