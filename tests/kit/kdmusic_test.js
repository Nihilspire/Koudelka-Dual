/* tests/kit/kdmusic_test.js (Koudelka Dual 0.14): the launcher's menu music (app/assets/menu/kdmusic.js). First the decoder and the maker on
   made-up sound, then the opening's music from the real discs. Numbers only: nothing it makes is kept.
   node tests/kit/kdmusic_test.js [OUT.wav [disc.chd]]   (OUT.wav: only makes the file, for tests/scripts/kd_music_test.py) */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), crypto = require('crypto');
const ROOT = path.join(__dirname, '..', '..');
const M = require(path.join(ROOT, 'app', 'assets', 'menu', 'kdmusic.js'));
const RH = require(path.join(ROOT, 'app', 'assets', 'menu', 'rahash.js')), KD = require(path.join(ROOT, 'app', 'assets', 'link', 'kdart.js'));
const WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
let n = 0, bad = 0;
const t = (what, ok, more) => { n++; if (!ok) bad++; console.log((ok ? 'PASS ' : 'FAIL ') + what + (ok || more === undefined ? '' : ' ' + JSON.stringify(more))); };
const nop = async () => {};

async function disc(f) {
  const fd = fs.openSync(f, 'r'), size = fs.fstatSync(fd).size;
  const rd = async (off, len) => { const b = Buffer.alloc(len), k = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, k); };
  const o = await RH.open(rd, size); return { raw: o.raw, file: (await KD.iso(o.sec)).files[M.FILE] };
}
async function wav(raw, file, rest) { const p = []; const r = await M.make(raw, file, rest || nop, b => p.push(Buffer.from(b))); return Object.assign(r, { wav: Buffer.concat(p), pieces: p.length }); }
const md5 = b => crypto.createHash('md5').update(b).digest('hex');
const pcm = w => new Int16Array(w.buffer.slice(w.byteOffset + 44, w.byteOffset + w.length));
const rms = (a, f, e) => { let s = 0; for (let i = f; i < e; i++) s += a[i] * a[i]; return Math.sqrt(s / (e - f)); };

/* a made-up movie: sound(i, side) is sample i (37,800 a second), put into sectors with filter 0; every eighth sector is sound, from the first-th on */
function movie(secs, sound, first) {
  const N = Math.ceil(secs * M.RATE / M.PER), out = [];
  for (let k = 0; k < N * 8 + first - 7; k++) {
    const s = new Uint8Array(2352); s.set([0, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 0]); s[15] = 2; s[16] = 1; s[17] = 1; s[18] = 0x48; s[19] = 0;
    if (k >= first && (k - first) % 8 === 0) { s[18] = 0x64; s[19] = 1; const at = (k - first) / 8 * M.PER;
      for (let g = 0; g < 18; g++) for (let u = 0; u < 8; u++) { const p = 24 + g * 128, side = u & 1, i0 = at + g * 112 + (u >> 1) * 28, v = []; let top = 0;
        for (let i = 0; i < 28; i++) { v.push(sound(i0 + i, side)); top = Math.max(top, Math.abs(v[i])); }
        let sh = 0; while (sh < 12 && 7 * (4096 >> sh + 1) >= top) sh++;
        s[p + [0, 1, 2, 3, 8, 9, 10, 11][u]] = sh;
        for (let i = 0; i < 28; i++) { const q = Math.max(-8, Math.min(7, Math.round(v[i] / (4096 >> sh)))) & 15; s[p + 16 + i * 4 + (u >> 1)] |= side ? q << 4 : q; } } }
    out.push(s);
  }
  return { raw: async i => out[i - 1000] || new Uint8Array(0), file: { lba: 1000, size: out.length * 2048 } };
}

(async () => {
  if (process.argv[2]) { const d = await disc(process.argv[3] || path.join(WORK, 'disc', 'disc1.chd')), r = await wav(d.raw, d.file); fs.writeFileSync(process.argv[2], r.wav); console.log(JSON.stringify({ ms: r.ms, from: r.from })); return; }

  /* the decoder against the format's own words, written out slowly: every filter and shift, the last two samples carried from sector to sector */
  { let seed = 7; const rnd = k => (seed = seed * 1103515245 + 12345 & 0x7FFFFFFF) >> 8 & k, st = [0, 0, 0, 0], L = new Int16Array(4032), R = new Int16Array(4032), want = [[], []], old = [[0, 0], [0, 0]];
    for (let k = 0; k < 2; k++) { const s = new Uint8Array(2352); for (let i = 24; i < 2328; i++) s[i] = rnd(255);
      for (let g = 0; g < 18; g++) for (let u = 0; u < 8; u++) s[24 + g * 128 + [0, 1, 2, 3, 8, 9, 10, 11][u]] = rnd(3) << 4 | rnd(15);
      M.sector(s, st, L, R, k * 2016);
      for (let g = 0; g < 18; g++) for (let u = 0; u < 8; u++) { const p = 24 + g * 128, h = s[p + (u < 4 ? u : u + 4)], f = h >> 4, sh = (h & 15) > 12 ? 9 : h & 15, side = u % 2;
        for (let i = 0; i < 28; i++) { const b = s[p + 16 + i * 4 + Math.floor(u / 2)]; let q = side ? b >> 4 : b % 16; if (q > 7) q -= 16;
          const x = Math.floor(q * 4096 / 2 ** sh) + Math.floor(([0, 60, 115, 98][f] * old[side][0] + [0, 0, -52, -55][f] * old[side][1] + 32) / 64), y = Math.max(-32768, Math.min(32767, x));
          want[side].push(y); old[side] = [y, old[side][0]]; } } }
    t('the decoder: 8,064 samples as the format says', want[0].length === 4032 && want[0].every((v, i) => v === L[i]) && want[1].every((v, i) => v === R[i])); }

  /* where the music is */
  { const F = M.RATE / 60, m = new Int16Array(F * 400), put = (a, b, v) => { for (let i = a * F; i < b * F; i++) m[i] = i & 1 ? v : -v; };
    put(10, 60, 3000); put(120, 200, 500); put(206, 300, 500); t('cut: from the first sound after the last silence (a rest of 6 pictures is no silence)', JSON.stringify(M.cut(m, 0, m.length)) === JSON.stringify([120 * F, 300 * F]), M.cut(m, 0, m.length).map(x => x / F));
    put(310, 390, 30); t('cut: hiss is silence', M.cut(m, 0, m.length)[1] === 300 * F); t('cut: no sound at all', M.cut(new Int16Array(F * 60), 0, F * 60) === null); }

  /* 37,800 to 22,050 a second: what can be kept is, what can't is gone rather than folded back */
  { const W = M.weights(), run = hz => { const out = []; for (let j = 100; j < 4000; j++) { const a = j * 12, i0 = Math.floor(a / 7) - 31, h = W[a % 7]; let v = 0; for (let x = 0; x < 64; x++) v += Math.sin(2 * Math.PI * hz * (i0 + x) / M.RATE) * h[x]; out.push(v - (hz < 9000 ? Math.sin(2 * Math.PI * hz * j / M.OUT) : 0)); } return rms(out, 0, out.length); };
    t('weights: each row adds up to one', W.length === 7 && W.every(h => Math.abs(h.reduce((a, b) => a + b, 0) - 1) < 1e-6)); t('weights: 100 Hz to 8 kHz come through as they were', [100, 1000, 4000, 8000].every(f => run(f) < 0.004), [100, 1000, 4000, 8000].map(run));
    t('weights: 12.5 to 18 kHz are gone', [12500, 14000, 18000].every(f => run(f) < 0.001), [12500, 14000, 18000].map(run)); }

  /* a made-up movie: a jingle, six seconds of nothing, 20 seconds of a tune, one second of nothing */
  { const hz = 441, on = i => i < 3 * M.RATE || i >= 9 * M.RATE && i < 29 * M.RATE, f = (i, side) => on(i) ? 8000 * Math.sin(2 * Math.PI * hz * i / M.RATE) + (side ? 4000 : -4000) * Math.sin(2 * Math.PI * 97 * i / M.RATE) : 0, d = movie(30, f, 7), r = await wav(d.raw, d.file), a = pcm(r.wav);
    t('a made-up movie: from 0.1 s before the tune to its end', Math.abs(r.from - 8900) < 20 && Math.abs(r.ms - 20100) < 40, [r.from, r.ms]); t('a WAV: one side, 16 bits, 22,050 a second, as long as it says', r.wav.toString('latin1', 0, 4) + r.wav.toString('latin1', 8, 16) === 'RIFFWAVEfmt ' && r.wav.readUInt32LE(4) === r.wav.length - 8
      && r.wav.readUInt16LE(20) === 1 && r.wav.readUInt16LE(22) === 1 && r.wav.readUInt32LE(24) === 22050 && r.wav.readUInt32LE(28) === 44100 && r.wav.readUInt16LE(34) === 16 && r.wav.readUInt32LE(40) === a.length * 2 && Math.abs(a.length / 22.05 - r.ms) < 1);
    const mid = rms(a, 22050 * 5, 22050 * 15), want = 8000 / Math.SQRT2 * M.LEVEL; t('the two sides made one, at the game\'s level', Math.abs(mid / want - 1) < 0.02, [mid, want]);
    let up = 0; for (let i = 22050 * 5; i < 22050 * 15; i++) if (a[i] < 0 && a[i + 1] >= 0) up++; t('and the same note', Math.abs(up / 10 - hz) < 1, up / 10);
    const E = a.length; t('it fades out over a second, to nothing', Math.abs(rms(a, E - 13230, E - 8820) / want - 0.5) < 0.05 && rms(a, E - 100, E) < 20 && a[E - 1] === 0, [rms(a, E - 13230, E - 8820) / want, rms(a, E - 100, E)]); t('in pieces', r.pieces > 10);
    const r2 = await wav(d.raw, d.file); t('the same again to the byte', md5(r.wav) === md5(r2.wav));
    let k = 0; const stop = {}; let got; try { await wav(d.raw, d.file, async () => { if (++k === 40) throw stop; }); } catch (e) { got = e; } t('called off from outside, it stops there', got === stop && k === 40);
    const s = movie(9, i => i > 2 * M.RATE && i < 8 * M.RATE ? 5000 * Math.sin(i / 20) : 0, 3); const why = async (raw, file) => { try { await wav(raw, file); return 'made'; } catch (e) { return e.message; } };
    t('under ten seconds of it is a failure', (await why(s.raw, s.file)).includes('isn\'t whole'), await why(s.raw, s.file)); t('a movie without sound too', (await why(movie(9, () => 0, 0).raw, s.file)).includes('isn\'t on that disc')); t('and a file that doesn\'t keep it (.iso)', (await why(async () => null, s.file)).includes('.chd or .bin')); }

  /* the real thing */
  const first = path.join(WORK, 'disc', 'disc1.chd'); if (!fs.existsSync(first)) { console.log('SKIP: no discs in ' + WORK); }
  else { const all = []; for (let k = 1; k <= 4; k++) { const f = path.join(WORK, 'disc', 'disc' + k + '.chd'); if (fs.existsSync(f)) { const d = await disc(f), t0 = Date.now(), r = await wav(d.raw, d.file); r.t = Date.now() - t0; all.push(r); } }
    const a = pcm(all[0].wav); let top = 0; for (const v of a) top = Math.max(top, Math.abs(v)); t('the opening\'s music, 82.7 s from 12.2 s into the movie', Math.abs(all[0].ms - 82650) < 200 && Math.abs(all[0].from - 12233) < 40, [all[0].ms, all[0].from]);
    t('loud enough, and nowhere clipped', top > 6000 && top < 20000, top); t('it starts on the first note', rms(a, 0, 1500) < 40 && rms(a, 2300, 6600) > 60, [rms(a, 0, 1500), rms(a, 2300, 6600)]); t('every disc gives the same file', all.every(r => md5(r.wav) === md5(all[0].wav)), all.length); console.log('  ' + all.length + ' discs, ' + all.map(r => r.t).join(', ') + ' ms, ' + (all[0].wav.length / 1e6).toFixed(2) + ' MB'); }
  console.log(bad ? bad + ' of ' + n + ' FAILED' : 'ALL PASS (' + n + ' checks)'); process.exit(bad ? 1 : 0);
})();
