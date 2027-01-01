/* xa2wav.js IN.xa OUT.wav   a movie's sound sectors (films.js takes them) as a stereo WAV at 37,800, by the app's own decoder (kdmusic.js) */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const g = {};
g.window = g.self = g.globalThis = g;
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', '..', 'app', 'assets', 'menu', 'kdmusic.js'), 'utf8'), Object.assign(g, { Int16Array, Uint8Array, Float64Array, Math, console }));

const M = g.KDMusic, b = fs.readFileSync(process.argv[2]), n = Math.floor(b.length / 2352), L = new Int16Array(n * M.PER), R = new Int16Array(n * M.PER), past = [0, 0, 0, 0];
for (let i = 0; i < n; i++) M.sector(new Uint8Array(b.buffer, b.byteOffset + i * 2352, 2352), past, L, R, i * M.PER);

const o = Buffer.alloc(44 + L.length * 4);
o.write('RIFF', 0); o.writeUInt32LE(36 + L.length * 4, 4); o.write('WAVEfmt ', 8); o.writeUInt32LE(16, 16); o.writeUInt16LE(1, 20); o.writeUInt16LE(2, 22);
o.writeUInt32LE(M.RATE, 24); o.writeUInt32LE(M.RATE * 4, 28); o.writeUInt16LE(4, 32); o.writeUInt16LE(16, 34); o.write('data', 36); o.writeUInt32LE(L.length * 4, 40);
for (let i = 0; i < L.length; i++) { o.writeInt16LE(L[i], 44 + i * 4); o.writeInt16LE(R[i], 46 + i * 4); }
fs.writeFileSync(process.argv[3], o);
console.log(path.basename(process.argv[3]) + ': ' + (L.length / M.RATE).toFixed(1) + ' s');
