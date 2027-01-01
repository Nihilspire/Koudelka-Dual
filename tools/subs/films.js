/* films.js DISC.chd OUT [NAME]
   The sound of a disc's films, as the disc has it, by the app's own disc readers:
     MOVIE/SCnn.STR (a movie)          its sound sectors whole, 2352 bytes each, to OUT/SCnn.xa
     MOVIE/SCnn_0.MCF (a story scene)  its left and right side, the sound chip's ADPCM, to OUT/SCnn_0.l and .r
   With NAME only the films whose names have it. It is the game's sound: it stays on your computer. */
'use strict';
const fs = require('fs'), path = require('path');
const APP = path.join(__dirname, '..', '..', 'app', 'assets');
const RH = require(path.join(APP, 'menu', 'rahash.js')), KD = require(path.join(APP, 'link', 'kdart.js'));

const SOUND = 4;        // the sound bit in a sector's submode (STR), and the type of a sound sector (MCF)
const USED = 1680;      // of the 2016 bytes in an MCF's sound sector: 105 blocks, one picture's worth; the rest is zeros

async function open(file) {
  const fd = fs.openSync(file, 'r'), size = fs.fstatSync(fd).size;
  const d = await RH.open(async (off, len) => { const b = Buffer.alloc(len), n = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); }, size);
  return { raw: n => d.raw(n), files: (await KD.iso(n => d.sec(n))).files };
}

(async () => {
  const [disc, out, only] = process.argv.slice(2);
  if (!out) { console.log('films.js DISC.chd OUT [NAME]'); process.exit(2); }
  fs.mkdirSync(out, { recursive: true });
  const d = await open(disc);
  for (const [f, q] of Object.entries(d.files)) {
    const m = /^MOVIE\/(SC\d\d(?:_0)?)\.(STR|MCF)$/.exec(f);
    if (!m || only && !m[1].includes(only)) continue;
    const all = Math.ceil(q.size / 2048), part = [[], []];
    for (let i = 0; i < all; i++) {
      const s = await d.raw(q.lba + i);
      if (!s) throw new Error(f + ': no whole sector at ' + i + ' (an .iso has none)');
      if (m[2] === 'STR') { if (s[18] & SOUND) part[0].push(Buffer.from(s)); continue; }
      const h = s.subarray(24);                                                  // the 32 bytes of head: type at 2, left or right at 4
      if ((h[2] | h[3] << 8) === SOUND) part[h[4] & 1].push(Buffer.from(h.subarray(32, 32 + USED)));
    }
    const to = path.join(out, m[1]);
    if (m[2] === 'STR') fs.writeFileSync(to + '.xa', Buffer.concat(part[0])); else { fs.writeFileSync(to + '.l', Buffer.concat(part[0])); fs.writeFileSync(to + '.r', Buffer.concat(part[1])); }
    console.log(m[1] + ': ' + part[0].length + (part[1].length ? ' and ' + part[1].length : '') + ' of ' + all + ' sectors are sound');
  }
})().catch(e => { console.error(e.message); process.exit(1); });
