/* What lives in each room (0.14: kdmap.js's foes, kit/foes.json) on the real discs. Numbers only: no name, no picture.
   The app reads a set record by record, each model's size saying where the next one starts. Here every set is also read whole and
   searched at each 2048-byte boundary for a record, and the two have to agree; then the counts, the fights the room scripts start, and
   the same list from all four discs.   node tests/kit/foes_test.js [disc numbers, 1 by default; "all"]   (KOUDELKA_WORK as elsewhere) */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = process.env.KDROOT || path.join(__dirname, '../..'), WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const A = path.join(ROOT, 'app/assets');
const KD = require(path.join(A, 'link/kdart.js')), KM = require(path.join(A, 'link/kdmap.js')), KG = require(path.join(A, 'link/guide.js')), RH = require(path.join(A, 'menu/rahash.js'));
let bad = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { bad++; console.log('FAIL ' + m); } };
const u32 = (b, p) => (b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24) >>> 0, BIM = 'MONSTER/BIM.AR';
const arg = process.argv.slice(2), discs = arg.includes('all') ? [1, 2, 3, 4] : arg.length ? arg.map(Number) : [1];

async function open(k) {
  const fd = fs.openSync(path.join(WORK, 'disc/disc' + k + '.chd'), 'r'), size = fs.fstatSync(fd).size;
  const read = async (o, l) => { const b = Buffer.alloc(l), g = fs.readSync(fd, b, 0, l, o); return new Uint8Array(b.buffer, b.byteOffset, g); };
  return KD.iso((await RH.open(read, size)).sec);
}

(async () => {
  let one = null;
  for (const k of discs) {
    const d = await open(k), M = await KM.build(d); let kb = 0;
    const count = {files: d.files, range: async (f, o, l) => { if (f === BIM) kb += l; return d.range(f, o, l); }};
    const t0 = Date.now(), F = await KM.foes(count, M.rooms), ms = Date.now() - t0;
    if (!one) one = JSON.stringify(F); else ok(JSON.stringify(F) === one, 'disc ' + k + ' gives another list');
    console.log('disc ' + k + ': ' + Object.keys(F.rooms).length + ' rooms, ' + Object.keys(F.kinds).length + ' kinds, ' + ms + ' ms, ' + (kb / 1024 | 0) + ' KB of the archive asked for, foes.json ' + JSON.stringify(F).length + ' bytes');
    if (k !== discs[0]) continue;

    /* the other way: every set whole, every boundary looked at */
    const base = d.files[BIM].lba, seen = {}, starts = []; let sets = 0;
    for (const id in M.rooms) {
      const f = Object.keys(d.files).filter(x => x.startsWith('MDT/') && x.split('/').pop().startsWith(M.rooms[id].file)).sort()[0], S = KM.sections(await d.range(f, 0, 76)), b = await d.range(f, S[3][0], S[3][1]);
      const r = [], s = [], sc = KM.script(await d.range(f, S[2][0], S[2][1]));
      if (sc && sc.fns.some(x => x.items.some(i => i.k === 'b' && i.id === 91))) starts.push(+id);   /* routine 91: the room's own fight begins */
      ok(b.length === 40 || b.length === 80 && (id === '22' || id === '54'), 'room ' + id + ': ' + b.length + ' bytes in section 3');
      for (let e = 0; e * 8 < b.length; e++) {
        const lba = u32(b, e * 8), len = u32(b, e * 8 + 4); if (!len) continue;
        if (!seen[lba]) { sets++; const w = await d.range(BIM, (lba - base) * 2048, len), g = [];
          for (let q = 40960; q + 1184 <= w.length; q += 2048) if (w[q + 1164] === 0x30 && w[q + 1165] === 0x31 && w[q + 1166] === 0x31 && w[q + 1167] === 0x32 && w[q + 1170] === 1 && w[q + 1171] === 0) g.push(256 + w[q]);
          seen[lba] = g.sort((x, y) => x - y); }
        if (e % 5 === 0) seen[lba].forEach(t => { if (!s.includes(t)) s.push(t); }); else if (!r.some(x => x.join() === seen[lba].join())) r.push(seen[lba]);
      }
      const mine = F.rooms[id] || {r: [], s: []};
      ok(JSON.stringify(mine.r) === JSON.stringify(r) && JSON.stringify(mine.s) === JSON.stringify(s), 'room ' + id + ': ' + JSON.stringify(mine) + ' against ' + JSON.stringify({r, s}));
    }
    console.log(sets + ' sets read whole');
    ok(sets === 332, sets + ' sets, not all 332'); ok(Object.keys(F.kinds).length === 121, Object.keys(F.kinds).length + ' kinds, not 121');
    for (const id in F.rooms) for (const g of F.rooms[id].r.concat([F.rooms[id].s])) for (const t of g) ok(!!F.kinds[t], 'type ' + t + ' has no record');
    /* the rooms whose scripts start a fight are the ones the guide knows a flag for, and the last (four more have a set that nothing starts) */
    const known = Object.keys(M.rooms).map(Number).filter(r => KG.fight(r) || r === KG.LAST), idle = Object.keys(F.rooms).map(Number).filter(r => F.rooms[r].s.length && !starts.includes(r));
    ok(starts.sort((x, y) => x - y).join() === known.sort((x, y) => x - y).join(), 'rooms that start a fight ' + starts + ', the guide\'s ' + known); ok(starts.every(r => F.rooms[r] && F.rooms[r].s.length), 'a room starts a fight it has no set for');
    console.log(starts.length + ' rooms start a fight; a set nothing starts: ' + idle.join(','));
    /* every boss the guide counts has a scripted set in its room */
    for (const [f, r] of KG.BOSSES.concat([[0, KG.LAST]])) ok(F.rooms[r] && F.rooms[r].s.length > 0, 'room ' + r + ' has no scripted fight (flag ' + f + ')');
    ok(Object.keys(F.kinds).every(t => { const q = F.kinds[t]; return q[1] <= q[2] && q[2] <= 136; }), 'an item number out of range');
    ok(F.rooms[1].s.join() === String(0x114), 'the first fight: ' + F.rooms[1].s);
    ok(F.kinds[0x165] && F.kinds[0x165][1] === 96 && F.rooms[88].s.includes(0x165), 'the pendant\'s second chance');
    const quiet = Object.keys(M.rooms).filter(id => !F.rooms[id] || !F.rooms[id].r.length);
    console.log('rooms with no random groups: ' + quiet.join(',') + '; most kinds in one room: ' + Math.max(...Object.values(F.rooms).map(x => new Set(x.r.flat()).size)));
  }
  console.log((bad ? bad + ' of ' : 'all ') + n + ' checks ' + (bad ? 'FAILED' : 'passed')); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(e.stack); process.exit(1); });
