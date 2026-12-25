/* kdmusic.js (Koudelka Dual 0.14): the launcher's menu music (Dual Playbook 05 "Launcher: menu music"), made from the player's own disc.
   Nothing from the game is here: only the PlayStation's CD sound format.

   Which piece: the title screen is silent, so it's the music of the opening movie that leads to it, MOVIE/SC00.STR (the same file on
   all four discs), from its first note after the two companies' cards to its end: 82.6 seconds. The other Duals record theirs by running
   the game unseen; here the music lies on the disc as a sound track of its own, so it's read as the disc pictures are: no game is
   started, no save is opened, and the same disc always gives the same file.

   A movie's sound (XA, CD-ROM XA's ADPCM): every eighth sector has submode bit 2 (0x04, sound) set, and its coding byte says how: 1 is
   stereo, 37,800 samples a second, 4 bits each. Such a sector holds 18 sound groups of 128 bytes after its 24 header bytes. A group is
   16 parameter bytes and 28 rows of 4 data bytes; its 8 units are 28 samples each, taken in turns left (a data byte's low half) and
   right (the high half). A unit's parameter byte (at 0-3 and 8-11; the rest repeat them): the low half is the shift, the high half picks
   one of four filters, which add part of the two samples before it.
   Checked against the game itself: tests/scripts/kd_music_test.py plays the movie in the emulator and compares the two sounds. */
(function (G) {
'use strict';
const FILE = 'MOVIE/SC00.STR', RATE = 37800, OUT = 22050, PER = 2016;     /* PER: samples a side in one sound sector */
const K0 = [0, 60, 115, 98], K1 = [0, 0, -52, -55], PAR = [0, 1, 2, 3, 8, 9, 10, 11];
/* The game turns the CD's sound down to this while the movie plays, and the launcher shouldn't be louder than the game. */
const LEVEL = 0.398;
const QUIET = 40, GAP = 8, FRAME = RATE / 60;   /* a silence: nothing over QUIET (of 32768) for GAP pictures (8/60 s) or longer */
const PAD = 64, TAPS = 64, PIECE = 32768, LEAST = 10;

const isSound = s => !!s && s.length >= 2352 && (s[18] & 4) !== 0 && s[19] === 1;

/* One sound sector (all 2352 bytes) into L and R from at on. st is the last two samples of each side, [l1, l2, r1, r2], carried from
   sector to sector. */
function sector(s, st, L, R, at) {
  for (let g = 0; g < 18; g++) {
    const p = 24 + g * 128;
    for (let u = 0; u < 8; u++) {
      const h = s[p + PAR[u]], sh = (h & 15) > 12 ? 9 : h & 15, f = h >> 4 & 3, a = K0[f], b = K1[f], side = u & 1, o = side ? R : L;
      let x1 = st[side * 2], x2 = st[side * 2 + 1], q = p + 16 + (u >> 1), w = at + g * 112 + (u >> 1) * 28;
      for (let i = 0; i < 28; i++, q += 4) {
        const n = side ? s[q] >> 4 : s[q] & 15;
        let v = ((n << 28 >> 16) >> sh) + (a * x1 + b * x2 + 32 >> 6);
        v = v > 32767 ? 32767 : v < -32768 ? -32768 : v;
        o[w++] = v; x2 = x1; x1 = v;
      }
      st[side * 2] = x1; st[side * 2 + 1] = x2;
    }
  }
}

/* Where the music is in m[a..b): from the first sound after the last silence to the last sound, in whole pictures. null: no sound. */
function cut(m, a, b) {
  const loud = w => { for (let i = a + w * FRAME, e = i + FRAME; i < e; i++) if (m[i] > QUIET || m[i] < -QUIET) return true; return false; };
  let to = Math.floor((b - a) / FRAME); while (to > 0 && !loud(to - 1)) to--;
  if (!to) return null;
  let from = to, still = 0;
  for (let w = to - 1; w >= 0; w--) { if (loud(w)) { from = w; still = 0; } else if (++still >= GAP) break; }
  return [a + from * FRAME, a + to * FRAME];
}

/* 37,800 to 22,050 a second is 12 samples in for 7 out: seven rows of weights, one for each place an output sample can fall between two
   input ones. A low-pass at 10.2 kHz (Kaiser window), so nothing folds back. */
function weights() {
  const i0 = x => { let s = 1, t = 1; for (let k = 1; k < 40; k++) { t *= (x / (2 * k)) * (x / (2 * k)); s += t; } return s; };
  const H = TAPS / 2, fc = 2 * 10200 / RATE, rows = [];
  for (let p = 0; p < 7; p++) {
    const h = new Float32Array(TAPS); let sum = 0;
    for (let k = 0; k < TAPS; k++) { const u = k - H + 1 - p / 7, x = Math.PI * fc * u, w = u / H;
      h[k] = (x ? Math.sin(x) / x : 1) * i0(8 * Math.sqrt(Math.max(0, 1 - w * w))) / i0(8); sum += h[k]; }
    for (let k = 0; k < TAPS; k++) h[k] /= sum;
    rows.push(h);
  }
  return rows;
}

/* a WAV's first 44 bytes: one side, 16 bits, n samples */
function head(n) {
  const b = new Uint8Array(44), v = new DataView(b.buffer), put = (o, s) => { for (let i = 0; i < s.length; i++) b[o + i] = s.charCodeAt(i); };
  put(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); put(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, OUT, true); v.setUint32(28, OUT * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); put(36, 'data'); v.setUint32(40, n * 2, true);
  return b;
}

/* All of it. raw(n): sector n's 2352 bytes (null when the disc file doesn't keep them: an .iso); file: {lba, size} of FILE; rest():
   awaited after every small step, it gives the page its breaks and throws to call the work off; put(bytes): takes the WAV, a piece at a
   time. The music with 0.1 s of the silence before it, both sides made one, a 0.1 s fade in and a 1 s fade out. Answers {ms, from}: how long
   it is, and where in the movie it starts. */
async function make(raw, file, rest, put) {
  const N = Math.ceil(file.size / 2048), L = new Int16Array(PER), R = new Int16Array(PER), st = [0, 0, 0, 0];
  const m = new Int16Array(PAD + (Math.ceil(N / 8) + 1) * PER + PAD); let n = PAD;
  for (let i = 0; i < N && n + PER + PAD <= m.length;) {
    const s = await raw(file.lba + i);
    if (!s) throw new Error('This kind of disc file leaves the music out. Use the .chd or .bin.');
    if (!isSound(s)) { i++; await rest(); continue; }
    sector(s, st, L, R, 0);
    for (let k = 0; k < PER; k++) m[n + k] = L[k] + R[k] >> 1;
    n += PER; i += 8;                                    /* the next one is eight on; if it isn't, the search goes on from there */
    await rest();
  }
  const c = cut(m, PAD, n); if (!c) throw new Error('The opening\'s music isn\'t on that disc.');
  const from = Math.max(PAD, c[0] - RATE / 10), len = Math.floor((c[1] - from) * 7 / 12);
  if (len < LEAST * OUT) throw new Error('The opening\'s music isn\'t whole on that disc.');
  const W = weights(), up = OUT / 10, down = OUT; put(head(len)); await rest();
  for (let j = 0; j < len;) {
    const k = Math.min(PIECE, len - j), b = new Uint8Array(k * 2);
    for (let e = j + k, o = 0; j < e; j++) {
      const t = j * 12, h = W[t % 7]; let q = from + Math.floor(t / 7) - TAPS / 2 + 1, v = 0;
      for (let x = 0; x < TAPS; x++) v += m[q++] * h[x];
      v *= LEVEL; if (j < up) v *= j / up; if (len - j <= down) v *= (len - j - 1) / down;
      const y = v > 32767 ? 32767 : v < -32768 ? -32768 : Math.round(v); b[o++] = y & 255; b[o++] = y >> 8 & 255;
    }
    put(b); await rest();
  }
  return { ms: Math.round(len / OUT * 1000), from: Math.round((from - PAD) / RATE * 1000) };
}

G.KDMusic = { FILE, RATE, OUT, PER, LEVEL, isSound, sector, cut, weights, head, make };
if (typeof module !== 'undefined') module.exports = G.KDMusic;
})(typeof window !== 'undefined' ? window : globalThis);
