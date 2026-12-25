/* The NEXT guide and the progress meter (0.14: app/assets/link/guide.js) on the real rooms, from the player's Disc 1:
   1. every step's room, item and flag is one the disc's own scripts know;
   2. the whole story walked in order, from the first room to the last: at each step the way there is through doors that are open with only
      the flags the steps so far have set (and what a room sets by itself: ALSO). A step out of order shows up as a shut door;
   3. the steps against the user's two saves, from their RAM ($KOUDELKA_WORK/ram/field.hex: room 89, late.hex: room 83, if made);
   4. the route's rules, the directions and the counts on a made-up map.
   Numbers only: no name or text of the game's is printed.   node tests/guide/guide_test.js   (KOUDELKA_WORK, KD_MAP as in kdmap_test) */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = process.env.KDROOT || path.join(__dirname, '../..'), WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const A = path.join(ROOT, 'app/assets');
const KG = require(path.join(A, 'link/guide.js')), KD = require(path.join(A, 'link/kdart.js')), KM = require(path.join(A, 'link/kdmap.js')), RH = require(path.join(A, 'menu/rahash.js'));
let bad = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { bad++; console.log('FAIL ' + m); } };

/* what a room sets by itself as you do a step there, or a door on the way does with the thing you hold (from the scripts) */
const ALSO = {92: [113, 133], 94: [134], 96: [], 135: [95], 137: [98], 119: [140], 141: [103], 138: [100], 104: [142], 106: [121, 328], 122: [], 123: [144],
  101: [118], 145: [117], 108: [147], 110: [109], 124: [132], 217: [], 126: [125], 309: [163], 222: [155, 224]};

function dump(file) {
  if (!fs.existsSync(file)) return null;
  const h = fs.readFileSync(file, 'utf8').replace(/\s+/g, ''), b = Buffer.from(h, 'hex'), u32 = a => b.readUInt32LE(a & 0x1FFFFF);
  const G = u32(0x800B4DD0), P = u32(u32(0x800AF470) + 0x328);
  return {room: u32(P + 0x14C), flag: f => !!(b[(G + 0x124 + (f >> 3)) & 0x1FFFFF] >> (f & 7) & 1)};
}

(async () => {
  const fd = fs.openSync(path.join(WORK, 'disc/disc1.chd'), 'r'), size = fs.fstatSync(fd).size;
  const read = async (o, l) => { const b = Buffer.alloc(l), k = fs.readSync(fd, b, 0, l, o); return new Uint8Array(b.buffer, b.byteOffset, k); };
  const d = await KD.iso((await RH.open(read, size)).sec), M = await KM.build(d), R = M.rooms;

  /* 1 */
  const items = {}; for (const r in R) for (const it of R[r].items) items[it.f] = [+r, it.item];
  const seen = new Set(Object.values(R).map(r => r.seen));
  const known = [...KG.STEPS.flatMap(s => (s.need || []).concat(s.want || [])), ...KG.ASIDE.map(a => [a[0], a[1], a[2]])];
  for (const [f, r, it, w] of known) { ok(!!R[r], 'room ' + r); ok(it > 0 || !!w || f === 197 || f === 144, 'flag ' + f + ' has neither an item nor words'); if (items[f] && it && items[f][1] === it) ok(items[f][0] === r, 'item ' + it + ' (flag ' + f + ') is in room ' + items[f][0] + ', not ' + r); }
  KG.STEPS.forEach((s, i) => ok(!!R[s.r], 'step ' + (i + 1) + ': no room ' + s.r));
  ok(seen.size === 92 && seen.has(89) && R[90].seen === 89, 'the bell tower step is room 90\'s seen flag');
  for (const [f, r] of KG.BOSSES) ok(!!R[r], 'boss room ' + r + ' (' + f + ')');
  ok(new Set(KG.BOSSES.map(b => b[0])).size === KG.BOSSES.length, 'a boss twice');
  for (const r in R) ok(!!KG.area(+r), 'room ' + r + ' has no area');
  ok(KG.NAMES.length === 93 && Object.keys(R).every(r => /^[A-Z][A-Z' ,-]{2,19}$/.test(KG.name(+r))) && KG.name(51) === 'ROOM 51', 'the rooms\' names');
  const words = [...KG.STEPS.flatMap(s => [s.h, ...(s.need || []).map(x => x[3] || '')]), ...KG.ASIDE.map(a => a[4])];
  const ids = words.flatMap(h => [...h.matchAll(/\{(\d+)\}/g)].map(m => +m[1]));
  ok(ids.every(i => i >= 1 && i <= 136), 'an item number out of range in the words');
  const LET = /^[A-Za-z0-9 /.%+\-!:',()&?*"#<>[\]={}]*$/;
  for (const h of [...words, ...KG.AREAS.map(a => a[0])]) ok(LET.test(h), 'a letter the font has not: ' + h.slice(0, 40));

  /* 2 */
  const set = new Set(), flag = f => set.has(f); let here = 1, rooms = 0, shut = [];
  const go = (to, keys, what) => { const w = KG.route(M, flag, here, to, keys);
    if (!w) { shut.push(what + ': no way from ' + here + ' to ' + to); here = to; return; }
    if (w.shut) shut.push(what + ': ' + w.shut + ' shut door(s) from ' + here + ' to ' + to + ' by ' + w.rooms.join('>'));
    if (w.rooms.length) ok(w.exits.length > 0 && w.exits.every(e => e.to.includes(w.rooms[0])), what + ': the first door');
    rooms += w.rooms.length; [here, ...w.rooms].forEach(r => set.add(R[r].seen)); here = to; };
  for (let i = 0; i < KG.STEPS.length; i++) {
    const s = KG.STEPS[i]; let guard = 0;
    for (;;) { const a = KG.at(flag); if (a.i !== i) { ok(a.i > i, 'step ' + (i + 1) + ' of ' + KG.STEPS.length + ': the guide is at ' + (a.i + 1)); break; }
      if (++guard > 9) { ok(false, 'step ' + (i + 1) + ' never ends'); break; }
      go(a.room, s.key ? [s.key] : null, 'step ' + (i + 1));
      if (a.need) set.add(a.need[0]); else { s.f.forEach(f => { (ALSO[f] || []).forEach(x => set.add(x)); }); s.f.forEach(f => set.add(f)); } }
  }
  ok(!shut.length, 'the walk: ' + shut.join('; '));
  ok(KG.at(flag).i === KG.STEPS.length && KG.at(flag).room === 92, 'the walk ends at the top');
  console.log('walked ' + KG.STEPS.length + ' steps through ' + rooms + ' doors');

  /* 3 */
  for (const [file, room, lo] of [['field.hex', 89, 49], ['late.hex', 83, 41]]) {
    const s = dump(path.join(WORK, 'ram', file)); if (!s) { console.log('no ' + file + ': skipped'); continue; }
    const a = KG.at(s.flag), p = KG.progress(M, s.flag);
    ok(s.room === room, file + ' is room ' + s.room);
    ok(a.i + 1 === lo, file + ': the guide is at step ' + (a.i + 1) + ', not ' + lo);
    const undone = KG.STEPS.map((t, i) => i < a.i && !t.f.every(s.flag) ? i + 1 : 0).filter(Boolean);
    console.log(file + ': room ' + s.room + ', step ' + (a.i + 1) + '/' + KG.STEPS.length + (undone.length ? ', passed without: ' + undone.join(',') : '') + ', story ' + p.story.join('/') + ', bosses ' + p.boss.join('/') + ', items ' + p.items.join('/') + ', rooms ' + p.rooms.join('/') + ', ' + p.all + '%'
      + ', bosses not down: ' + KG.BOSSES.filter(b => !s.flag(b[0])).map(b => b[0]).join(','));
    ok(p.areas.reduce((x, r) => x + r[1], 0) === p.rooms[0] && p.areas.reduce((x, r) => x + r[4], 0) === p.items[1], file + ': the areas add up');
    ok(p.items[1] === 99 && p.rooms[1] === 92, file + ': 99 items, 92 rooms');
  }

  /* 4: 1-2 open, 1-3 shut (5), 3-4 open, 2-4 the long way round by 5 */
  const mk = (o) => { const rooms = {}; for (const r in o) rooms[r] = {exits: o[r].map(([to, f]) => ({to: [to], at: [0, 0], lock: f ? {open: [[[f, true]]]} : undefined})), items: [], seen: null}; return {rooms}; };
  const T = mk({1: [[2], [3, 5]], 2: [[1], [6]], 6: [[4]], 3: [[1], [4]], 4: [[3], [6]], 7: []}), no = () => false;
  ok(KG.route(T, no, 1, 4).rooms.join() === '2,6,4', 'round a shut door');
  ok(KG.route(T, f => f === 5, 1, 4).rooms.join() === '3,4', 'through it once it opens');
  ok(KG.route(T, no, 1, 4, [5]).rooms.join() === '3,4', 'through it with the key');
  ok(KG.route(T, no, 1, 3).shut === 0 && KG.route(T, no, 1, 3).rooms.join() === '2,6,4,3', 'the other way in');
  ok(KG.route(T, no, 1, 7) === null && KG.route(T, no, 1, 99) === null && KG.route(null, no, 1, 2) === null, 'nowhere');
  const L = mk({1: [[2, 5]], 2: [[1]]}); ok(KG.route(L, no, 1, 2).shut === 1 && KG.route(L, no, 1, 2).exits.length === 1, 'only a shut door: it says so');
  ok(KG.route(T, no, 4, 4).rooms.length === 0, 'already there');
  ok(KG.lock({open: [[[5, true]]]}, () => null) === -1, 'a lock not read yet');
  ok([[0, 1, 'N'], [1, 1, 'NE'], [1, 0, 'E'], [1, -1, 'SE'], [0, -1, 'S'], [-1, -1, 'SW'], [-1, 0, 'W'], [-1, 1, 'NW']].every(([x, z, w]) => KG.dir(x * 500, z * 500) === w), 'directions');
  ok(KG.at(() => null) === null && KG.progress(M, () => null) === null, 'flags not read: nothing');
  const bare = KG.progress(null, () => true); ok(bare.story[0] === KG.STEPS.length && bare.items === null && bare.all === null && !bare.areas.length, 'no map yet: the story and the bosses only');
  const all = KG.progress(M, () => true, true), most = KG.progress(M, f => f !== 311, true), none = KG.progress(M, no);
  ok(all.all === 100 && most.all < 100 && none.all === 0, 'the average: ' + [all.all, most.all, none.all]);

  console.log((bad ? bad + ' of ' : 'all ') + n + ' checks ' + (bad ? 'FAILED' : 'passed')); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(e.stack); process.exit(1); });
