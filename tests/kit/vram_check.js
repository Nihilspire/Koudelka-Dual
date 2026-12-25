/* tests/kit/vram_check.js (Koudelka Dual 0.3): the kit's enemy and party textures (app/assets/link/kdmonster.js, read from the
   disc the way the menu reads it) against the game's own video memory in a save state, byte for byte. Numbers only.
   node tests/kit/vram_check.js [disc1.chd] [state]   (default $KOUDELKA_WORK/disc/disc1.chd and states/newgame.state, the first battle)
   The state is pcsx_rearmed c881679's, uncompressed: RAM (2 MB) at byte 36901; the GPU's freeze block after RAM, the 512 KB BIOS,
   the 64 KB scratch and 792 bytes of CPU registers (byte 2724669), its 1 MB of video memory 1032 bytes into it. (From
   docs/kit-monsters.md, established 2026-12-09.) */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = path.join(__dirname, '..', '..');
const RH = require(path.join(ROOT, 'app', 'assets', 'menu', 'rahash.js'));
const KD = require(path.join(ROOT, 'app', 'assets', 'link', 'kdart.js'));
const MON = require(path.join(ROOT, 'app', 'assets', 'link', 'kdmonster.js'));
const WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const DISC = process.argv[2] || path.join(WORK, 'disc', 'disc1.chd'), STATE = process.argv[3] || path.join(WORK, 'states', 'newgame.state');
let bad = 0;
const say = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; };
if (!fs.existsSync(DISC) || !fs.existsSync(STATE)) { console.log('SKIP: needs ' + DISC + ' and ' + STATE); process.exit(0); }

/* the texture's palette and every row of its pixels, looked for in video memory (2048 bytes a row); true if all rows sit together */
function vcheck(vram, what, t) {
  const rowBytes = t.w * t.bpp / 8, clut = Buffer.from(t.clut.buffer, t.clut.byteOffset, (t.bpp === 8 ? 256 : 16) * 2);
  const find = n => { const at = []; let p = vram.indexOf(n); while (p >= 0 && at.length < 4) { if (p % 2 === 0) at.push(p); p = vram.indexOf(n, p + 1); } return at; };
  const ca = find(clut).map(p => [(p % 2048) / 2, p / 2048 | 0]);
  let best = null;
  for (const p of find(Buffer.from(t.pix.subarray(0, rowBytes)))) { const x = (p % 2048) / 2, y = p / 2048 | 0; let same = 0;
    for (let r = 0; r < t.h && y + r < 512; r++)
      if (vram.compare(Buffer.from(t.pix.subarray(r * rowBytes, (r + 1) * rowBytes)), 0, rowBytes, (y + r) * 2048 + x * 2, (y + r) * 2048 + x * 2 + rowBytes) === 0) same++;
    if (!best || same > best.same) best = { x, y, same }; }
  say(!!(best && best.same === t.h && ca.length), what + ': ' + t.w + 'x' + t.h + ' ' + t.bpp + '-bit, palette at ' + JSON.stringify(ca) + ', pixels at ' +
    (best ? '(' + best.x + ',' + best.y + '), ' + best.same + ' of ' + t.h + ' rows the same' : 'nowhere'));
}

(async () => {
  const fd = fs.openSync(DISC, 'r'), size = fs.fstatSync(fd).size;
  const rd = async (off, len) => { const b = Buffer.alloc(len); const n = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); };
  const d = await KD.iso((await RH.open(rd, size)).sec);
  const read = p => d.read(p); read.range = (p, o, n) => d.range(p, o, n); read.size = p => d.size(p);
  const st = fs.readFileSync(STATE), ram = st.subarray(36901, 36901 + 0x200000), vram = st.subarray(2724669 + 1032, 2724669 + 1032 + 0x100000);
  say(st.length >= 2724669 + 1032 + 0x100000, 'the state holds RAM and video memory where they should be (' + st.length + ' bytes)');
  const list = await MON.list(read);
  let checked = 0;
  for (let i = 0; i < 3; i++) {
    const p = ram.readUInt32LE(0xAFA58 + 4 * i); if (p < 0x80010000 || p >= 0x80200000) continue;
    const type = ram.readUInt16LE((p & 0x1FFFFF) + 0x404), k = list.findIndex(e => e.type === type);
    say(k >= 0, 'enemy ' + 'ABC'[i] + ': type ' + type.toString(16) + ' (the u16 at its object +0x404) is in the kit\'s list');
    if (k >= 0) { vcheck(vram, 'enemy ' + 'ABC'[i] + ' (type ' + type.toString(16) + ') from MONSTER/BIM.AR', await MON.texture(read, k)); checked++; }
  }
  say(checked > 0, checked + ' enemy texture(s) checked');
  const ko = MON.model(await read('MODEL/CAP_KO.SDR'), 0);
  vcheck(vram, 'Koudelka from MODEL/CAP_KO.SDR', { w: ko.w, h: ko.h, bpp: ko.bpp, clut: ko.clut, pix: ko.pix });
  fs.closeSync(fd);
  console.log(bad ? 'FAILED ' + bad : 'ALL PASS'); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('FAIL ' + e.stack); process.exit(1); });
