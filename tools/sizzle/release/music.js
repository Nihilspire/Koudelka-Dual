/* tools/sizzle/release: the reel's music: the sound of the opening movie, off the player's own disc with the app's decoder (assets/menu/kdmusic.js), but both sides and at
   its own 37,800 samples a second (the launcher's file is one side at 22,050).   node music.js OUT.wav [disc1.chd]
   What it writes is the game's music: it stays on the player's PC, out of the source and offline. KDROOT: the app's source; KOUDELKA_WORK: where the discs are. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = process.env.KDROOT || path.join(__dirname, '..', '..', '..'), at = (...p) => path.join(ROOT, 'app', 'assets', ...p);
const M = require(at('menu', 'kdmusic.js')), RH = require(at('menu', 'rahash.js')), KD = require(at('link', 'kdart.js'));

(async () => {
  const fd = fs.openSync(process.argv[3] || path.join(process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work'), 'disc', 'disc1.chd'), 'r');
  const o = await RH.open(async (off, len) => { const b = Buffer.alloc(len), k = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, k); }, fs.fstatSync(fd).size);
  const file = (await KD.iso(o.sec)).files[M.FILE], N = Math.ceil(file.size / 2048), L = new Int16Array((Math.ceil(N / 8) + 1) * M.PER), R = new Int16Array(L.length), st = [0, 0, 0, 0]; let n = 0;
  for (let i = 0; i < N && n + M.PER <= L.length;) { const s = await o.raw(file.lba + i); if (!s || !(s[18] & 4) || s[19] !== 1) { i++; continue; } M.sector(s, st, L, R, n); n += M.PER; i += 8; }
  const one = L.map((v, i) => v + R[i] >> 1), c = M.cut(one, 0, n), from = Math.max(0, c[0] - M.RATE / 10), len = c[1] - from, b = Buffer.alloc(44 + len * 4);
  b.write('RIFF', 0); b.writeUInt32LE(36 + len * 4, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(M.RATE, 24); b.writeUInt32LE(M.RATE * 4, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(len * 4, 40);
  let top = 0, sum = 0, apart = 0; for (let i = 0; i < len; i++) { const l = L[from + i], r = R[from + i]; b.writeInt16LE(l, 44 + i * 4); b.writeInt16LE(r, 46 + i * 4); top = Math.max(top, Math.abs(l), Math.abs(r)); sum += l * l + r * r; apart += Math.abs(l - r); }
  fs.writeFileSync(process.argv[2], b); console.log('%s s, loudest %d of 32767, on average %d, the sides %d apart', (len / M.RATE).toFixed(2), top, Math.round(Math.sqrt(sum / len / 2)), Math.round(apart / len));
})();
