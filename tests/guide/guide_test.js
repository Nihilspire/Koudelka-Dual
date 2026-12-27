/* The NEXT guide and the progress meter (0.14: app/assets/link/guide.js) on the real rooms, from the player's Disc 1. Whether the steps are in
   order and the hints true is play_test.js's to say (0.20): it plays the story. Here, in a second or two:
   1. every step's room, item and flag is one the disc's own scripts know, and the words keep the rules: no name of the game's, no letter the
      font hasn't, no two rooms with one name, nothing without words that isn't an item, nobody sent to save where a fight waits; STILL OPEN's
      things stand in the order in which they open up, and the monastery's parts in the order in which the story comes to them;
   2. the three floors that open later and the hall that one of them cuts in two on the real map, and the ways back that aren't ways;
   3. the steps against the user's two saves, from their RAM ($KOUDELKA_WORK/ram/field.hex: room 89, late.hex: room 83, if made);
   4. the route's rules, STILL OPEN's, the directions and the counts on a made-up map.
   Numbers only: no name or text of the game's is printed.   node tests/guide/guide_test.js   (KOUDELKA_WORK, KD_MAP as in kdmap_test) */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = process.env.KDROOT || path.join(__dirname, '../..'), WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const A = path.join(ROOT, 'app/assets');
const KG = require(path.join(A, 'link/guide.js')), KD = require(path.join(A, 'link/kdart.js')), KM = require(path.join(A, 'link/kdmap.js')), RH = require(path.join(A, 'menu/rahash.js'));
let bad = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { bad++; console.log('FAIL ' + m); } };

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
  const known = [...KG.STEPS.flatMap(s => (s.need || []).concat(s.want || [])), ...KG.ASIDE.map(a => [a[0], a[1], a[2], a[4]])];
  for (const [f, r, it, w] of known) { ok(!!R[r], 'room ' + r); ok(it > 0 || !!w, 'flag ' + f + ' has neither an item nor words'); if (items[f] && it && items[f][1] === it) ok(items[f][0] === r, 'item ' + it + ' (flag ' + f + ') is in room ' + items[f][0] + ', not ' + r); }
  KG.STEPS.forEach((s, i) => ok(!!R[s.r], 'step ' + (i + 1) + ': no room ' + s.r));
  ok(seen.size === 92 && seen.has(89) && R[90].seen === 89, 'the bell tower step is room 90\'s seen flag');
  for (const [f, r] of KG.BOSSES) ok(!!R[r], 'boss room ' + r + ' (' + f + ')');
  ok(new Set(KG.BOSSES.map(b => b[0])).size === KG.BOSSES.length, 'a boss twice');
  for (const r in R) ok(!!KG.area(+r), 'room ' + r + ' has no area');
  ok(KG.NAMES.length === 93 && Object.keys(R).every(r => /^[A-Z][A-Z' ,-]{2,19}$/.test(KG.name(+r))) && KG.name(51) === 'ROOM 51', 'the rooms\' names');
  const twice = Object.keys(R).filter(r => Object.keys(R).some(q => q !== r && KG.name(+q) === KG.name(+r))); ok(!twice.length, 'rooms with one name: ' + twice);
  const words = [...KG.STEPS.flatMap(s => [s.h, ...(s.need || []).concat(s.want || []).map(x => x[3] || '')]), ...KG.ASIDE.map(a => a[4])];
  ok(!words.some(h => /save (it )?(there|here|on it)/i.test(h)), 'nobody is sent to save where a fight waits');
  ok(KG.STEPS.every(s => s.h.length <= 260 && s.f.length > 0), 'a hint for every step, none too long'); ok(new Set(KG.STEPS.flatMap(s => s.f)).size === KG.STEPS.flatMap(s => s.f).length && new Set(KG.ASIDE.map(a => a[0])).size === KG.ASIDE.length, 'a flag twice');
  ok(KG.STEPS.every(s => !(s.want || []).some(w => (s.need || []).some(q => q[0] === w[0]))), 'a thing can\'t be both a must and good to have');
  /* when a thing opens up: with the step that sets its flag, or needs it set; 187 comes with the fourth of the statues' jewels; else after the thing it waits for */
  const when = f => { const g = f === 187 ? 191 : f, i = g ? KG.STEPS.findIndex(s => s.f.includes(g) || (s.need || []).some(x => x[0] === g)) : -1, a = KG.ASIDE.find(a => a[0] === g); return !g ? 0 : i >= 0 ? i + 1 : a ? when(a[3]) + .5 : NaN; }, opens = KG.ASIDE.map(a => when(a[3]));
  ok(opens.every((x, i) => x >= (i ? opens[i - 1] : 0)), 'STILL OPEN out of order: ' + KG.ASIDE.map((a, i) => a[0] + ' at ' + opens[i]).join(', '));
  const comes = KG.AREAS.map(a => KG.STEPS.findIndex(s => KG.area(s.r) === a[0])); ok(comes.every((x, i) => x > (i ? comes[i - 1] : -1)), 'the parts out of order: ' + comes);
  const ids = words.flatMap(h => [...h.matchAll(/\{(\d+)\}/g)].map(m => +m[1]));
  ok(ids.every(i => i >= 1 && i <= 136), 'an item number out of range in the words');
  ok(words.every(h => !/\{(?!\d+\}|dolls\})/.test(h)) && KG.STEPS.every(s => !/\{\D/.test(KG.hint(s, () => false)) && (s.h.includes('{dolls}') || KG.hint(s, () => true) === s.h)), 'something in the words that nothing fills in');
  const LET = /^[A-Za-z0-9 /.%+\-!:',()&?*"#<>[\]={}]*$/;
  for (const h of [...words, ...KG.AREAS.map(a => a[0])]) ok(LET.test(h), 'a letter the font has not: ' + h.slice(0, 40));

  /* 2: no exit has a lock of its own where the floor is the lock; after mend it has; twice does no harm */
  const no = () => false, by = l => f => l.includes(f), ex = (r, to) => R[r].exits.filter(e => e.to.includes(to)), way = (f, a, b) => KG.route(M, f, a, b);
  ok(KG.FLOORS.every(([r, to]) => ex(r, to).length > 0 && ex(r, to).every(e => !e.lock)), 'the three doors have a lock of their own after all');
  const before = JSON.stringify(M), once = JSON.stringify(KG.mend(M)); ok(once !== before && JSON.stringify(KG.mend(M)) === once, 'mend, once and twice'); ok(KG.mend(null) === null && !!KG.mend({}), 'mend without a map');
  for (const [r, to, f] of KG.FLOORS) { ok(ex(r, to).every(e => KG.lock(e.lock, no) === 1 && KG.lock(e.lock, by([f])) === 0), 'the floor from ' + r + ' to ' + to); }
  for (const [r, to, f] of KG.DEAD) { ok(ex(r, to).every(e => !e.lock && e.dead) && way(no, r, to).rooms[0] !== to && way(by([f]), r, to).rooms.join() === String(to), 'the way from ' + r + ' to ' + to + ' ends in a corner until ' + f); }
  for (const [r, f, z] of KG.HALVES) { const l = R[r].exits.filter(e => e.at), low = e => e.at[1] < z; ok(l.some(low) && !l.every(low), 'room ' + r + ' has doors on both sides of its floor'); ok(KG.half(r, no, {x: 0, z: z - 1}) === 1 && KG.half(r, no, {x: 0, z: z + 1}) === 2 && !KG.half(r, by([f]), {x: 0, z}) && !KG.half(r, no, null) && !KG.half(1, no, {x: 0, z}), 'the halves of ' + r);
    for (const e of l) for (const s of [-900, 900]) { const at = {x: 0, z: z + s}, own = low(e) === (s < 0), w = KG.route(M, no, r, e.to[0], [], at); ok(KG.door(e, no, at) === (own ? 0 : 1) && KG.door(e, by([f]), at) === 0 && (own ? w.shut === 0 && w.rooms.join() === String(e.to[0]) : w.shut > 0 || w.rooms[0] !== e.to[0]), 'the door from ' + r + ' to ' + e.to + ' from z ' + at.z); } }
  const gone = Object.keys(R).flatMap(r => (R[r].exits || []).filter(e => e.at === null).map(e => r + '>' + e.to)); ok(gone.join(' ') === '84>86 86>84 90>89 91>90 92>91', 'the exits nobody can take: ' + gone.join(' '));
  ok([86, 87, 88, 89, 90, 91, 92].every(r => way(() => true, r, 84) === null) && [90, 91, 92].every(r => way(() => true, r, 89) === null) && !!way(() => true, 87, 89), 'no way back from the wall, none down the tower');

  /* 3 */
  for (const [file, room, lo] of [['field.hex', 89, 49], ['late.hex', 83, 42]]) {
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
  const T = mk({1: [[2], [3, 5]], 2: [[1], [6]], 6: [[4]], 3: [[1], [4]], 4: [[3], [6]], 7: []});
  ok(KG.route(T, no, 1, 4).rooms.join() === '2,6,4', 'round a shut door');
  ok(KG.route(T, f => f === 5, 1, 4).rooms.join() === '3,4', 'through it once it opens');
  ok(KG.route(T, no, 1, 4, [5]).rooms.join() === '3,4', 'through it with the key');
  ok(KG.route(T, no, 1, 3).shut === 0 && KG.route(T, no, 1, 3).rooms.join() === '2,6,4,3', 'the other way in');
  ok(KG.route(T, no, 1, 7) === null && KG.route(T, no, 1, 99) === null && KG.route(null, no, 1, 2) === null, 'nowhere');
  const L = mk({1: [[2, 5]], 2: [[1]]}); ok(KG.route(L, no, 1, 2).shut === 1 && KG.route(L, no, 1, 2).exits.length === 1, 'only a shut door: it says so');
  ok(KG.route(T, no, 4, 4).rooms.length === 0, 'already there');
  const V = mk({1: [[2]], 2: [[1], [3]], 3: []}); V.rooms[2].exits[0].at = null; V.rooms[2].exits[1].dead = {open: [[[5, true]]]};
  ok(KG.route(V, no, 2, 1) === null && KG.route(V, no, 1, 3).shut === 1 && KG.route(V, by([5]), 1, 3).shut === 0, 'an exit with no place is none; a dead corner counts as shut');
  /* STILL OPEN: the attic's map from room 1 with the doors as they are; what's reachable first, both in the story's order; done, over, not yet, or NEXT's own: not there */
  const W = mk({1: [[0, 5], [16], [69]], 0: [[1]], 16: [[1]], 69: [[1]], 42: []}), wl = (l, here) => KG.waits(W, by(l), here === undefined ? 1 : here).map(x => (x.shut ? '-' : '') + x.flag + (x.way ? ':' + x.way.rooms.length : '')).join(' ');
  const upto = f => KG.STEPS.slice(0, KG.STEPS.findIndex(s => s.f.includes(f))).flatMap(s => s.f), A1 = upto(145);
  ok(wl([]) === '' && wl(A1) === '158:1 197:1 -310:1', 'STILL OPEN from room 1: ' + wl(A1)); ok(wl(A1.concat(5)) === '310:1 158:1 197:1', 'with the door open: ' + wl(A1.concat(5)));
  ok(wl(A1.concat(158)) === '197:1 -310:1' && wl(A1.concat(145)) === '158:1 -310:1', 'done with, or past its time'); ok(wl(A1, 69) === '197:0 158:2 -310:2' || wl(A1, 69) === '158:2 197:0 -310:2', 'from its own room: ' + wl(A1, 69));
  const bare2 = l => KG.waits(null, by(l), 1).map(x => x.flag).join(); ok(bare2(A1) === '310,158,170,195,197,144' && bare2(A1.concat(126)) === '', 'without the map: ' + bare2(A1)); ok(KG.waits(W, () => null, 1).length === 0, 'STILL OPEN before the flags are read');
  const fount = KG.STEPS.findIndex(s => s.f.includes(192)), F1 = upto(192).concat(187, 188, 189, 190, 191); ok(KG.at(by(F1)).i === fount && !KG.waits(null, by(F1), 1).some(x => x.flag === 192) && KG.waits(null, by(F1.concat(101)), 1).some(x => x.flag === 192), 'the fountain is under NEXT, and under STILL OPEN once it\'s been left behind');
  ok(KG.lock({open: [[[5, true]]]}, () => null) === -1, 'a lock not read yet');
  ok([[0, 1, 'N'], [1, 1, 'NE'], [1, 0, 'E'], [1, -1, 'SE'], [0, -1, 'S'], [-1, -1, 'SW'], [-1, 0, 'W'], [-1, 1, 'NW']].every(([x, z, w]) => KG.dir(x * 500, z * 500) === w), 'directions');
  ok(KG.at(() => null) === null && KG.progress(M, () => null) === null, 'flags not read: nothing');
  const bare = KG.progress(null, () => true); ok(bare.story[0] === KG.STEPS.length && bare.items === null && bare.all === null && !bare.areas.length, 'no map yet: the story and the bosses only');
  const all = KG.progress(M, () => true, true), most = KG.progress(M, f => f !== 311, true), none = KG.progress(M, no);
  ok(all.all === 100 && most.all < 100 && none.all === 0, 'the average: ' + [all.all, most.all, none.all]);

  console.log((bad ? bad + ' of ' : 'all ') + n + ' checks ' + (bad ? 'FAILED' : 'passed')); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(e.stack); process.exit(1); });
