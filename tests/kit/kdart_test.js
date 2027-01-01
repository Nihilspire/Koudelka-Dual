/* tests/kit/kdart_test.js (Koudelka Dual 0.3-0.6): the disc pictures (app/assets/link/kdart.js), made from the real discs the way the
   menu page makes them (rahash.js's RH.open over chd.js + zstd.js), checked by numbers only: sizes, how much ink, how many colours,
   a hash. No picture is written anywhere.
   node tests/kit/kdart_test.js [disc files...]   (default: $KOUDELKA_WORK/disc/disc1.chd to disc4.chd)
   What's known (2026-12-09, from the four USA discs): DATA/BACK1.TEX + BACK2.TEX are the title picture, 2 x 160 x 240, 8 bits;
   DATA/LOGO8.TEX the 160 x 32 wordmark; MOVIE/SC00.STR holds SACNOTH's card; MENU/TAROT.KD8 the four tarot cards, MENU/MEMFONT.TX4
   the menu's faces. Every one is the same on all four discs, so each disc gives the same pictures. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = path.join(__dirname, '..', '..');
const RH = require(path.join(ROOT, 'app', 'assets', 'menu', 'rahash.js'));
const KD = require(path.join(ROOT, 'app', 'assets', 'link', 'kdart.js'));
const WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
let bad = 0;
const say = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; };

function reader(file) {
  const fd = fs.openSync(file, 'r');
  return { size: fs.fstatSync(fd).size, close: () => fs.closeSync(fd), read: async (off, len) => {
    const b = Buffer.alloc(len); const n = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); } };
}

(async () => {
  // the formats on made-up bytes first: a 2 x 2 .TEX, a TX4 with two entries; colour 0 see-through, 0x7FFF white
  const t = new Uint8Array(24 + 512 + 4); const dv = new DataView(t.buffer);
  dv.setUint32(0, 0xFFFFFFFF, true); dv.setUint16(12, 1, true); dv.setUint16(14, 2, true); dv.setUint16(16, 2, true); t[18] = 1; t[19] = 8;
  dv.setUint16(24 + 2, 0x7FFF, true); dv.setUint16(24 + 4, 0x001F, true); t.set([0, 1, 2, 1], 24 + 512);
  const p = KD.tex(t);
  say(p && p.w === 2 && p.h === 2 && p.rgba[0] === 0 && p.rgba[1] === 0xFFFFFFFF && p.rgba[2] === 0xFF0000FF, '.TEX: size, see-through 0, white, red');
  const e = n => { const b = new Uint8Array(16 + 32 + 2 * n / 2); const v = new DataView(b.buffer);
    b.set([0x54, 0x58, 0x34, 0x20]); v.setUint32(4, b.length, true); v.setUint16(8, 2, true); v.setUint16(10, n / 2, true); b[12] = 4;
    v.setUint16(16 + 2, 0x7C00, true); b.fill(0x10, 48); return b; };
  const two = new Uint8Array([...e(2), ...e(4)]), ents = KD.tx(two);
  say(ents.length === 2 && ents[1].h === 2 && ents[0].rgba[1] === 0xFFFF0000 && ents[0].rgba[0] === 0, 'TX4: two entries, 4 bits a pixel, the low nibble first');
  // a TX41 with two palettes (as MEMFONT.TX4 has four): the pixels after both; palette 1 on asking, 0 otherwise
  const m2 = new Uint8Array(16 + 64 + 2); const mv = new DataView(m2.buffer);
  m2.set([0x54, 0x58, 0x34, 0x31]); mv.setUint32(4, m2.length, true); mv.setUint16(8, 2, true); mv.setUint16(10, 2, true); m2[12] = 4;
  mv.setUint16(16 + 2, 0x7C00, true); mv.setUint16(48 + 2, 0x03E0, true); m2.fill(0x10, 80);
  const a0 = KD.tx(m2)[0], a1 = KD.tx(m2, 1)[0], a9 = KD.tx(m2, 9)[0];
  say(a0.rgba[1] === 0xFFFF0000 && a1.rgba[1] === 0xFF00FF00 && a9.rgba[1] === 0xFFFF0000 && a1.rgba[0] === 0, 'TX41 with two palettes: the pixels after both, palette 1 when asked, 0 for one it lacks');
  // unblack: a picture on black to one on nothing, the same over black
  const ub = KD.unblack({ w: 3, h: 1, rgba: new Uint32Array([0xFF000000, 0xFF102040, 0xFFFFFFFF]) });
  say(ub.rgba[0] === 0 && (ub.rgba[1] >>> 24) === 0x40 && (ub.rgba[1] & 255) === 255 && ub.rgba[2] === 0xFFFFFFFF, 'unblack: black goes, a dim colour becomes the full colour, half see-through');
  say(KD.tex(new Uint8Array(30)) === null, 'not a .TEX: null');

  let files = process.argv.slice(2);
  if (!files.length) files = [1, 2, 3, 4].map(n => path.join(WORK, 'disc', 'disc' + n + '.chd')).filter(f => fs.existsSync(f));
  if (!files.length) { console.log('SKIP the discs: none at ' + path.join(WORK, 'disc')); }
  const seen = {}, firstHash = {};
  let first = null;
  for (const f of files) {
    const r = reader(f), base = path.basename(f);
    try {
      const d0 = await RH.open(r.read, r.size), d = await KD.iso(d0.sec);
      const no = KD.discNo(d);
      say(no >= 1, base + ': Koudelka disc ' + no + ' (' + Object.keys(d.files).length + ' files)');
      // a piece of a file is the same bytes as that part of the whole file
      const whole = await d.read('DATA/LOGO8.TEX'), piece = await d.range('DATA/LOGO8.TEX', 1000, 4000), tail = await d.range('DATA/LOGO8.TEX', 5000, 4000);
      say(whole.length === 5656 && d.size('DATA/LOGO8.TEX') === 5656 && piece.length === 4000 && piece.every((v, i) => v === whole[1000 + i])
          && tail.length === 656 && tail.every((v, i) => v === whole[5000 + i]), base + ': a ranged read matches the whole file, and stops at its end');
      // the kit's list: the border's room (0.24), title, word, sacnoth, three tarot cards, three faces, every enemy type (121, kdmonster.js); 0.6: the 136 items'
      // pictures and the 288 cameras' (kdmap.js)
      const t0 = Date.now(), names = await KD.steps(d), foes = names.filter(n => n.startsWith('foe/')), its = names.filter(n => n.startsWith('it/')), cams = names.filter(n => n.startsWith('cam/'));
      const dns = names.filter(n => n.startsWith('desc/'));
      say(names.length === 785 && names.slice(0, 10).join() === 'border,title,word,sacnoth,card/0,card/1,card/2,face/0,face/1,face/2' && foes.length === 121
          && foes.includes('foe/114') && its.length === 136 && its[0] === 'it/1' && its[135] === 'it/136' && cams.length === 288 && dns.length === 230,
          base + ': the kit lists 785 pictures: the border, 130 as before, 136 items, 288 cameras, 230 description pages; the Werewolf (foe/114) among 121 enemies (' + (Date.now() - t0) + ' ms)');
      // 0.8: the descriptions' pages by item, from MENU/ITEMS/EXPLAIN.BIN: one each, the three letters and diaries 37, 46, 14
      const per = {}; for (const n of dns) { const id = +n.slice(5).split('-')[0]; per[id] = (per[id] || 0) + 1; }
      const many = Object.keys(per).filter(k => per[k] > 1).map(k => k + ':' + per[k]).join(' ');
      say(Object.keys(per).length === 136 && many === '115:37 118:46 120:14' && dns[0] === 'desc/1-1' && dns[dns.length - 1] === 'desc/136-1',
          base + ': every item has a description; more than one page only for ' + many);
      // items: each 128 x 128 with ink; cameras: 320 x 240, every one made (numbers only)
      if (files.indexOf(f) === 0) {
        const t2 = Date.now(), ib = [];
        const bl = [];
        for (const n of its) { const p = await KD.make(d, n), m = KD.measure(p); if (KD.blank(p)) bl.push(n); else if (m.w !== 128 || m.h !== 128 || m.ink < 500) ib.push(n); firstHash[n] = m.hash; }
        say(!ib.length && bl.join() === 'it/115,it/118,it/120', base + ': the 136 items\' pictures, 128 x 128, three blank (115, 118, 120: ' + bl.join(' ') + '), the rest with ink (' + (Date.now() - t2) + ' ms)' + (ib.length ? ': ' + ib.join(' ') : ''));
        const t3 = Date.now(), cb = [], ch = new Set();
        const cbl = [];
        for (const n of cams) { const p = await KD.make(d, n), m = KD.measure(p); if (KD.blank(p)) cbl.push(n); if (p.w !== 320 || p.h !== 240 || m.colours < 20 && !KD.blank(p)) cb.push(n); ch.add(m.hash); firstHash[n] = m.hash; }
        say(!cb.length && ch.size === 287 && cbl.join() === 'cam/50702', base + ': the 288 cameras\' pictures, 320 x 240, ' + ch.size + ' different (two files hold the same), one all black (' + cbl.join(' ') + ', 0.1 had none) (' + (Date.now() - t3) + ' ms)' + (cb.length ? ': ' + cb.join(' ') : ''));
        // the description pages: 256 wide, cut 4 rows under their ink, two colours (the letters' black and their tan shadow) on nothing;
        // the blank ones are the "nothing equipped" items' (76-78) and a few others, and none of the documents' pages is blank
        const t4 = Date.now(), db = [], dbl = [], dh = new Set(); let hmin = 999, hmax = 0;
        for (const n of dns) { const p = await KD.make(d, n), m = KD.measure(p); firstHash[n] = m.hash;
          if (KD.blank(p)) { dbl.push(n); if (p.w !== 256 || p.h !== 128) db.push(n); continue; }
          const box = KD.inkBox(p, 0), cols = new Set(); for (const c of p.rgba) if (c) cols.add(c);
          if (p.w !== 256 || !box || p.h !== Math.min(128, box.y + box.h + 4) || cols.size !== 2 || m.ink < 300) db.push(n + ' ' + JSON.stringify(m));
          dh.add(m.hash); hmin = Math.min(hmin, p.h); hmax = Math.max(hmax, p.h); }
        const docBlank = dbl.filter(n => /^desc\/(115|118|120)-/.test(n));
        say(!db.length && dbl.length === 9 && ['desc/76-1', 'desc/77-1', 'desc/78-1'].every(n => dbl.includes(n)) && !docBlank.length && dh.size === 221,
          base + ': the 230 description pages, 256 wide, ' + hmin + ' to ' + hmax + ' tall, two colours on nothing, ' + dh.size + ' different; 9 blank (' + dbl.join(' ') + ') (' + (Date.now() - t4) + ' ms)' + (db.length ? ': ' + db.slice(0, 5).join('; ') : ''));
      } else {
        const sm = ['it/1', 'it/77', 'it/136', cams[0], cams[150], cams[287], 'desc/1-1', 'desc/118-46', 'desc/136-1']; let same = 0;
        for (const n of sm) { const m = KD.measure(await KD.make(d, n)); if (firstHash[n] === m.hash) same++; }
        say(same === sm.length, base + ': nine items\', cameras\' and descriptions\' pictures the same as on the first disc');
      }
      if (!first) first = names.join(); else say(names.join() === first, base + ': the same list as the first disc');
      // on the first disc: every enemy made, none empty (numbers only)
      if (files.indexOf(f) === 0) {
        const t1 = Date.now(); let bad = [];
        for (const n of foes) { const p = KD.measure(await KD.make(d, n));
          if (p.ink < 1000 || p.colours < 100 || p.w < 20 || p.h < 40) bad.push(n + ' ' + JSON.stringify(p)); }
        say(!bad.length, base + ': the 121 enemies all made, none empty or tiny (' + (Date.now() - t1) + ' ms)' + (bad.length ? ': ' + bad.join('; ') : ''));
        const w = KD.measure(await KD.make(d, 'foe/114'));
        say(w.h >= 100 && w.h <= 190 && w.w <= 256, base + ': the Werewolf: ' + w.w + 'x' + w.h);
      }
      const cards = [], faces = [];
      for (const name of KD.KIT) {
        const pic = await KD.make(d, name), m = KD.measure(pic);
        console.log('     ' + name + ': ' + JSON.stringify(m));
        // the border's room: the picture of the camera that the app names in RoomBorder.java, where it takes the map's JPEG of it until it has this one
        if (name === 'border') { const c = 'cam/' + d.files[KD.BORDER].lba, java = fs.readFileSync(path.join(ROOT, 'app', 'src', 'com', 'jack', 'koudelka', 'RoomBorder.java'), 'utf8');
          say(m.w === 320 && m.h === 240 && m.hash === 'c18a40a6' && KD.measure(await KD.make(d, c)).hash === m.hash && cams.includes(c) && java.includes('ART = { "kit/border.png", "kit/' + c + '.jpg" }'),
            base + ': the border\'s room, 320x240, is ' + c + ', and the app looks for it there'); }
        if (name === 'title') say(m.w >= 280 && m.w <= 300 && m.h >= 200 && m.h <= 225 && m.colours > 64, base + ': the title picture cut to its ink, about 293 x 217');
        if (name === 'word') say(m.w >= 140 && m.w <= 160 && m.h >= 10 && m.h <= 32 && m.ink > 300, base + ': the wordmark cut to its ink');
        if (name === 'sacnoth') { let clear = 0, part = 0; for (const c of pic.rgba) { const a = c >>> 24; if (!a) clear++; else if (a < 255) part++; }
          say(m.w >= 260 && m.w <= 290 && m.h >= 40 && m.h <= 56 && m.ink > 3000 && clear > 1000 && part > 1000,
            base + ': SACNOTH\'s card cut to its ink (' + m.w + 'x' + m.h + '), its black see-through (' + clear + ' clear, ' + part + ' partly)'); }
        if (name.startsWith('card/')) cards.push(m);
        if (name.startsWith('face/')) faces.push(m);
        seen[name] = seen[name] || new Set(); seen[name].add(m.hash);
      }
      say(cards.length === 3 && cards.every(m => m.w === 52 && m.h === 96 && m.ink > 4000 && m.colours > 100) && new Set(cards.map(m => m.hash)).size === 3,
        base + ': three different tarot cards, 52x96 (' + cards.map(m => m.colours + ' colours').join(', ') + ')');
      say(faces.length === 3 && faces.every(m => m.w === 32 && m.h === 40 && m.ink === 1280 && m.colours <= 16) && new Set(faces.map(m => m.hash)).size === 3,
        base + ': three different faces, 32x40, at most 16 colours (' + faces.map(m => m.colours).join(', ') + ')');
    } catch (x) { say(false, base + ': ' + (x && x.stack || x)); }
    r.close();
  }
  for (const k in seen) say(seen[k].size === 1, k + ': the same on every disc tried (' + files.length + ')');
  // not a disc
  try { await KD.iso(async () => new Uint8Array(2048)); say(false, 'a blank image is refused'); }
  catch (x) { say(/not a PlayStation disc/.test(x.message), 'a blank image is refused: ' + x.message); }
  console.log(bad ? 'FAILED ' + bad : 'ALL PASS'); process.exit(bad ? 1 : 0);
})();
