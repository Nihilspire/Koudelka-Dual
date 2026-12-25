/* tests/kit/menu_movie_check.js (Koudelka Dual 0.4): two of the kit's sources against the game's own video memory. Numbers only.
   1. SACNOTH's card: MOVIE/SC00.STR's frame 140 as app/assets/link/kdstr.js decodes it, against the 24-bit frame the game shows
      (states/sacnoth.state: Disc 1 booted with no buttons, 1050 frames in, the card on screen; display at (0,0), 320 x 240, 24-bit).
   2. The party's faces: MENU/MEMFONT.TX4's pixels and its four palettes, against the in-game menu's video memory
      (states/menu_triangle.state: the user's slot 1 with the menu open).
   node tests/kit/menu_movie_check.js [disc1.chd]
   The states are pcsx_rearmed c881679's: RAM at byte 36901; the GPU's freeze block at 2724669 (u32 version, u32 status, 256 u32 of
   control: [5] the display's start), its 1 MB of video memory 1032 bytes into it (docs/kit-monsters.md). */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = path.join(__dirname, '..', '..');
const RH = require(path.join(ROOT, 'app', 'assets', 'menu', 'rahash.js'));
const KD = require(path.join(ROOT, 'app', 'assets', 'link', 'kdart.js'));
const ST = require(path.join(ROOT, 'app', 'assets', 'link', 'kdstr.js'));
const WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const DISC = process.argv[2] || path.join(WORK, 'disc', 'disc1.chd');
const S1 = path.join(WORK, 'states', 'sacnoth.state'), S2 = path.join(WORK, 'states', 'menu_triangle.state');
let bad = 0;
const say = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; };
if (!fs.existsSync(DISC)) { console.log('SKIP: needs ' + DISC); process.exit(0); }
const G = 2724669;
const vramOf = st => st.subarray(G + 1032, G + 1032 + 0x100000);

(async () => {
  const fd = fs.openSync(DISC, 'r'), size = fs.fstatSync(fd).size;
  const rd = async (off, len) => { const b = Buffer.alloc(len); const n = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); };
  const d = await KD.iso((await RH.open(rd, size)).sec);

  if (fs.existsSync(S1)) {
    const st = fs.readFileSync(S1), v = vramOf(st), ctl5 = st.readUInt32LE(G + 8 + 5 * 4), ctl8 = st.readUInt32LE(G + 8 + 8 * 4);
    const dx = ctl5 & 0x3FF, dy = ctl5 >> 10 & 0x1FF;
    say(ctl8 & 0x10, 'sacnoth.state shows a 24-bit (movie) frame at (' + dx + ',' + dy + ')');
    const p = await ST.frame(d, 'MOVIE/SC00.STR', 140);
    let err = 0, max = 0;
    for (let y = 0; y < p.h; y++) for (let x = 0; x < p.w; x++) { const c = p.rgba[y * p.w + x], o = (dy + y) * 2048 + dx * 2 + x * 3;
      const e = Math.abs((c & 255) - v[o]) + Math.abs((c >> 8 & 255) - v[o + 1]) + Math.abs((c >> 16 & 255) - v[o + 2]); err += e; if (e > max) max = e; }
    err /= p.w * p.h * 3;
    say(p.w === 320 && p.h === 240 && err < 0.2 && max <= 12, 'SC00.STR frame 140 decoded: ' + p.w + 'x' + p.h + ', off by ' + err.toFixed(3) + ' a channel on average, ' + max + ' at most (three channels), from the game\'s frame');
    const k = KD.measure(await KD.make(d, 'sacnoth'));
    say(k.w > 200 && k.w < 300 && k.h > 30 && k.h < 60, 'the kit\'s sacnoth: the card cut to its ink, ' + k.w + 'x' + k.h);
  } else console.log('SKIP SACNOTH\'s card: no ' + S1);

  if (fs.existsSync(S2)) {
    const v = vramOf(fs.readFileSync(S2)), b = Buffer.from(await d.read('MENU/MEMFONT.TX4'));
    const w = b.readUInt16LE(8), h = b.readUInt16LE(10), pix = 16 + 4 * 32, row = w / 2;
    say(b.toString('latin1', 0, 4) === 'TX41' && b.length === 16 + 4 * 32 + w * h / 2, 'MEMFONT.TX4: a TX41, ' + w + 'x' + h + ' 4-bit, four palettes before the pixels');
    // the pixels: every row of the sheet, together in video memory
    const p0 = v.indexOf(b.subarray(pix, pix + row)); let same = 0;
    if (p0 >= 0) for (let r = 0; r < h; r++) if (v.compare(b, pix + r * row, pix + (r + 1) * row, p0 + r * 2048, p0 + r * 2048 + row) === 0) same++;
    say(same === h, 'the menu\'s video memory holds its pixels at (' + (p0 % 2048) / 2 + ',' + (p0 / 2048 | 0) + '), ' + same + ' of ' + h + ' rows the same');
    // the palettes: each of the four found
    const at = [0, 1, 2, 3].map(k => { const p = v.indexOf(b.subarray(16 + k * 32, 48 + k * 32)); return p < 0 ? null : [(p % 2048) / 2, p / 2048 | 0]; });
    say(at.every(Boolean), 'and its four palettes: ' + JSON.stringify(at));
    const f = [0, 1, 2].map(k => KD.measure(KD.crop(KD.tx(b, k)[0], { x: k * 32, y: 0, w: 32, h: 40 })));
    say(f.every(m => m.ink === 1280 && m.colours <= 16), 'faces 0-2 at (32k, 0) under palette k: 32x40, every pixel drawn, at most 16 colours (' + f.map(m => m.colours).join(', ') + ')');
  } else console.log('SKIP the faces: no ' + S2);
  fs.closeSync(fd);
  console.log(bad ? 'FAILED ' + bad : 'ALL PASS'); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('FAIL ' + e.stack); process.exit(1); });
