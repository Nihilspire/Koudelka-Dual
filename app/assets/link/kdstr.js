/* kdstr.js (Koudelka Dual 0.4): one frame of a PlayStation movie (.STR) from the player's disc, as a picture. Nothing from the game
   is here: only the movie format (Sony's, built on MPEG-1's tables) and the decoding the console's MDEC chip does.

   A movie is a run of 2048-byte sectors. A video sector starts u16 0x0160, u16 0x8001, u16 chunk number, u16 chunks in the frame,
   u32 frame number (from 1), u32 the frame's data size, u16 width, u16 height, then 12 header bytes; its last 2016 bytes are the
   frame's data, chunk after chunk (audio sectors in between are skipped). A frame's data: u16 code count, u16 0x3800, u16 quantiser
   scale, u16 version (2), then a bit stream read as little-end 16-bit words, high bit first: 16 x 16 macroblocks column by column
   (top to bottom, then left to right), each six 8 x 8 blocks (Cr, Cb, then four Y: top left, top right, bottom left, bottom right),
   each a 10-bit signed DC and MPEG-1's AC codes (ISO 11172-2 table B.5) up to the end-of-block code "10"; "000001" escapes to a 6-bit
   run and a 10-bit signed level. Levels are scaled by MPEG-1's default intra matrix and the frame's scale, (level x matrix x scale
   + 4) / 8, put in zigzag order, inverse-DCT'd, and turned to RGB with the JPEG constants (the MDEC's).
   Checked 2026-12-09 against the emulator's video memory while the game played the same frame (tests/kit/menu_movie_check.js: off
   by 0.036 a channel on average). The frames are 320 x 240 at 15 a second, ten sectors each (nine video, one sound). */
(function (G) {
'use strict';
const u16 = (b, p) => b[p] | b[p + 1] << 8, u32 = (b, p) => (b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24) >>> 0;

/* MPEG-1 AC codes: [code, length, run, level], the sign bit follows each */
const AC = [[3,2,0,1],[4,4,0,2],[5,5,0,3],[6,7,0,4],[0x26,8,0,5],[0x21,8,0,6],[0xa,10,0,7],[0x1d,12,0,8],[0x18,12,0,9],[0x13,12,0,10],
  [0x10,12,0,11],[0x1a,13,0,12],[0x19,13,0,13],[0x18,13,0,14],[0x17,13,0,15],[0x1f,14,0,16],[0x1e,14,0,17],[0x1d,14,0,18],[0x1c,14,0,19],
  [0x1b,14,0,20],[0x1a,14,0,21],[0x19,14,0,22],[0x18,14,0,23],[0x17,14,0,24],[0x16,14,0,25],[0x15,14,0,26],[0x14,14,0,27],[0x13,14,0,28],
  [0x12,14,0,29],[0x11,14,0,30],[0x10,14,0,31],[0x18,15,0,32],[0x17,15,0,33],[0x16,15,0,34],[0x15,15,0,35],[0x14,15,0,36],[0x13,15,0,37],
  [0x12,15,0,38],[0x11,15,0,39],[0x10,15,0,40],
  [3,3,1,1],[6,6,1,2],[0x25,8,1,3],[0xc,10,1,4],[0x1b,12,1,5],[0x16,13,1,6],[0x15,13,1,7],[0x1f,15,1,8],[0x1e,15,1,9],[0x1d,15,1,10],
  [0x1c,15,1,11],[0x1b,15,1,12],[0x1a,15,1,13],[0x19,15,1,14],[0x13,16,1,15],[0x12,16,1,16],[0x11,16,1,17],[0x10,16,1,18],
  [5,4,2,1],[4,7,2,2],[0xb,10,2,3],[0x14,12,2,4],[0x14,13,2,5],
  [7,5,3,1],[0x24,8,3,2],[0x1c,12,3,3],[0x13,13,3,4],
  [6,5,4,1],[0xf,10,4,2],[0x12,12,4,3],
  [7,6,5,1],[9,10,5,2],[0x12,13,5,3],
  [5,6,6,1],[0x1e,12,6,2],[0x14,16,6,3],
  [4,6,7,1],[0x15,12,7,2],
  [7,7,8,1],[0x11,12,8,2],
  [5,7,9,1],[0x11,13,9,2],
  [0x27,8,10,1],[0x10,13,10,2],
  [0x23,8,11,1],[0x1a,16,11,2],
  [0x22,8,12,1],[0x19,16,12,2],
  [0x20,8,13,1],[0x18,16,13,2],
  [0xe,10,14,1],[0x17,16,14,2],
  [0xd,10,15,1],[0x16,16,15,2],
  [8,10,16,1],[0x15,16,16,2],
  [0x1f,12,17,1],[0x1a,12,18,1],[0x19,12,19,1],[0x17,12,20,1],[0x16,12,21,1],[0x1f,13,22,1],[0x1e,13,23,1],[0x1d,13,24,1],[0x1c,13,25,1],
  [0x1b,13,26,1],[0x1f,16,27,1],[0x1e,16,28,1],[0x1d,16,29,1],[0x1c,16,30,1],[0x1b,16,31,1]];
const EOB = -1, ESC = -2, VLC = [];
for (let n = 0; n <= 16; n++) VLC.push(new Map());
for (const [c, n, run, lv] of AC) VLC[n].set(c, [run, lv]);
VLC[2].set(2, EOB); VLC[6].set(1, ESC);
const ZZ = [0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,35,42,49,56,57,50,43,36,29,22,15,23,30,
  37,44,51,58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63];
const Q = [2,16,19,22,26,27,29,34,16,16,22,24,27,29,34,37,19,22,26,27,29,34,34,38,22,22,26,27,29,34,37,40,22,26,27,29,32,35,40,48,
  26,27,29,32,35,40,48,58,26,27,29,34,38,46,56,69,27,29,35,38,46,56,69,83];
const CS = new Float64Array(64);   // CS[u*8+x] = C(u)/2 cos((2x+1)u pi/16)
for (let u = 0; u < 8; u++) for (let x = 0; x < 8; x++) CS[u * 8 + x] = (u ? 0.5 : Math.SQRT1_2 / 2) * Math.cos((2 * x + 1) * u * Math.PI / 16);
function idct(F, out) { const t = new Float64Array(64);
  for (let v = 0; v < 8; v++) for (let x = 0; x < 8; x++) { let s = 0; for (let u = 0; u < 8; u++) s += F[v * 8 + u] * CS[u * 8 + x]; t[v * 8 + x] = s; }
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { let s = 0; for (let v = 0; v < 8; v++) s += t[v * 8 + x] * CS[v * 8 + y]; out[y * 8 + x] = s; } }

function reader(b, start) { let p = 0; const words = (b.length - start) >> 1;
  const bit = () => { const w = p >> 4; const v = w < words ? b[start + w * 2] | b[start + w * 2 + 1] << 8 : 0; return (v >> (15 - (p++ & 15))) & 1; };
  const bits = k => { let v = 0; for (let i = 0; i < k; i++) v = v << 1 | bit(); return v; };
  return { bit, bits, sbits: k => { const v = bits(k); return v & (1 << (k - 1)) ? v - (1 << k) : v; }, over: () => p > words * 16 }; }
function ac(r) { let c = 0;
  for (let n = 1; n <= 16; n++) { c = c << 1 | r.bit(); const e = VLC[n].get(c);
    if (e === undefined) continue; if (e === EOB) return null; if (e === ESC) { const run = r.bits(6); return [run, r.sbits(10)]; }
    return [e[0], r.bit() ? -e[1] : e[1]]; }
  throw new Error('This movie frame doesn\'t decode.'); }
const clamp = v => v < -1024 ? -1024 : v > 1023 ? 1023 : v;
const c8 = v => { v = Math.round(v); return (v < -128 ? -128 : v > 127 ? 127 : v) + 128; };

/* a frame's data (version 2) to a picture of w x h, RGBA packed little-end with alpha 255 */
function decode(b, w, h) {
  if (u16(b, 2) !== 0x3800 || u16(b, 6) !== 2) throw new Error('Not a version 2 movie frame.');
  const q = u16(b, 4), r = reader(b, 8), mw = Math.ceil(w / 16), mh = Math.ceil(h / 16), rgba = new Uint32Array(w * h);
  const F = new Float64Array(64), blk = [0, 1, 2, 3, 4, 5].map(() => new Float64Array(64));
  for (let mx = 0; mx < mw; mx++) for (let my = 0; my < mh; my++) {
    for (let k = 0; k < 6; k++) { F.fill(0); F[0] = clamp(r.sbits(10) * Q[0]); let i = 0;
      for (;;) { const e = ac(r); if (!e) break; i += e[0] + 1; if (i > 63) throw new Error('This movie frame doesn\'t decode.');
        const z = ZZ[i]; F[z] = clamp((e[1] * Q[z] * q + 4) >> 3); }
      idct(F, blk[k]); }
    if (r.over()) throw new Error('This movie frame ends early.');
    const cr = blk[0], cb = blk[1];
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const X = mx * 16 + x, Y = my * 16 + y; if (X >= w || Y >= h) continue;
      const yy = blk[2 + (y >> 3) * 2 + (x >> 3)][(y & 7) * 8 + (x & 7)], c = (y >> 1) * 8 + (x >> 1), R = cr[c], B = cb[c];
      rgba[Y * w + X] = (c8(yy + 1.402 * R) | c8(yy - 0.3437 * B - 0.7143 * R) << 8 | c8(yy + 1.772 * B) << 16 | 255 << 24) >>> 0; }
  }
  return { w, h, rgba };
}

/* frame k of a movie on the disc (d from KDArt.iso); at sector `near` or after it (a frame takes ten sectors in Koudelka's movies,
   so frame k starts near (k - 1) x 10). Reads only the sectors it needs. */
async function frame(d, name, k, near) {
  const secs = Math.floor(d.size(name) / 2048); if (!secs) throw new Error('No movie ' + name + ' on this disc.');
  let s = Math.max(0, near == null ? (k - 1) * 10 - 20 : near), got = null, w = 0, h = 0, len = 0, need = 0;
  for (let n = 0; s < secs && n < 400; s++, n++) {
    const b = await d.range(name, s * 2048, 2048); if (u32(b, 0) !== 0x80010160) continue;
    const f = u32(b, 8); if (f > k && got) break; if (f !== k) continue;
    if (!got) { need = u16(b, 6); got = new Array(need); len = u32(b, 12); w = u16(b, 16); h = u16(b, 18); }
    got[u16(b, 4)] = b.subarray(32, 2048);
    if (got.filter(Boolean).length === need) break;
  }
  if (!got || got.filter(Boolean).length !== need) throw new Error('Frame ' + k + ' of ' + name + ' isn\'t on this disc.');
  const data = new Uint8Array(need * 2016); got.forEach((c, i) => data.set(c, i * 2016));
  return decode(data.subarray(0, Math.max(8, Math.min(len, data.length))), w, h);
}

const api = { decode, frame };
if (typeof module !== 'undefined' && module.exports) module.exports = api; else G.KDStr = api;
})(typeof window !== 'undefined' ? window : globalThis);
