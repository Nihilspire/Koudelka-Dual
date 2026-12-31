/* The story played in the guide's order by the rooms' own scripts (0.20; play.js), from the first room to the last fight. At every step:
   1. it can be done now, and what has to be had or done first is what the step says (need, or an item its words name). What a player does
      anyway needs no words: things in the room itself, doors on the way that play a film, what goes off when one walks over it, bolts and keys at
      the door they belong to.
      Something listed under GOOD TO HAVE may not be a must;
   2. what STILL OPEN shows as open can be had now, or after fetching the item its words name; what it dims can't be reached now;
   3. GOOD TO HAVE can be had;
   4. the ways are true: a way called open can be walked, up to a film or a fight on it, and none called shut can (but DEAD's).
   Then the numbers and warnings in the words, also after a wrong try: the organ, the scale, the dolls, the tiles, the pendant, the letter and the
   prayer, the guarded save points.
   guide_test.js has the rules that need no playing.  node tests/guide/play_test.js   (KOUDELKA_WORK; GUIDE: another guide.js to hold against
   the disc; LANES: how many workers look at 2 to 4, else one: each more takes 800 MB and saves no time (four, up to 0.22: 5.7 GB in all);
   TRAIL=1 prints what each step does, room/zone and flags, TRAIL=only nothing else (the rig's `story` goes by it); about half a minute) */
'use strict';
const path = require('path'), os = require('os'), {Worker, isMainThread, parentPort, workerData} = require('worker_threads'), P = require('./play.js');
const ROOT = process.env.KDROOT || path.join(__dirname, '../..'), WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work'), A = path.join(ROOT, 'app/assets');
const G = require(process.env.GUIDE || path.join(A, 'link/guide.js'));
/* the two in the lowest hallway can't be beaten (the walkthroughs agree; the script can't know): every fight there ends in getting away */
const fight = (g, room) => room === 26 ? 2 : 1, words = s => [...s.matchAll(/\{(\d+)\}/g)].map(m => +m[1]);

if (!isMainThread) {   /* 2, 3 and 4, at a step's start */
  const W = P.world(workerData), M = G.mend(W.M);
  /* 'done', 'now', 'shut' (its room can't be reached), 'no', or the items to fetch first */
  const can = (g, X, flag, room) => {
    if (g.flag(flag)) return 'done'; if (X.acts.some(a => !a.over && a.after.flag(flag))) return 'now';
    const at = X.nodes.filter(q => q.room === room).slice(0, 2); if (!at.length) return 'shut'; if (at.some(q => P.solve(q, c => c.flag(flag), 1500))) return 'now';
    const got = W.rooms[room].items.filter(i => !g.has(i) && X.acts.some(a => !a.over && a.after.has(i)));
    if (got.length) for (const q of at) { const d = q.copy(); d.bag.push(...got); d.enter(room, q.sec, q.pos); if (P.solve(d, c => c.flag(flag), 1500)) return got; }
    return 'no';
  };
  parentPort.on('message', ({n, at}) => {
    const g = new P.Game(W, {fight}).load(at), X = P.explore(g), f = x => g.flag(x), a = G.at(f), bad = [...X.errs], here = g.pos && {x: g.pos[0], z: g.pos[2]}, list = G.waits(M, f, g.room, here); let ways = 0;
    if (a.i !== n) bad.push('the guide is at step ' + (a.i + 1));
    for (const x of list) {
      const c = can(g, X, x.flag, x.room), now = c === 'now' || Array.isArray(c);
      if (now === x.shut) bad.push('STILL OPEN ' + (x.shut ? 'dims ' : 'shows ') + x.flag + ' (room ' + x.room + '), but it is ' + (now ? 'to be had' : c));
      if (Array.isArray(c) && !c.some(i => words(x.h).includes(i))) bad.push('STILL OPEN ' + x.flag + ' needs item ' + c + ' and doesn\'t say so');
    }
    for (const w of a.want) { const c = can(g, X, w[0], w[1]); if (c !== 'now' && !Array.isArray(c)) bad.push('GOOD TO HAVE ' + w[0] + ' (room ' + w[1] + '): ' + c); }
    for (const id in M.rooms) {
      const w = G.route(M, f, g.room, +id, [], here), open = !!w && !w.shut, there = X.rooms.has(+id); ways++;
      if (there && !open && !G.DEAD.some(d => d[1] === +id)) bad.push('the way to room ' + id + ' is called shut and can be walked');
      if (!open || there || !n) continue;   /* n 0: the first room lets nobody out before its fight */
      let last = g.room; for (const r of w.rooms) { if (!X.rooms.has(r)) break; last = r; }
      if (!X.acts.some(k => k.room === last && k.last.some(l => /^(movie|scene|fight)/.test(l)))) bad.push('the way to room ' + id + ' is called open and ends in room ' + last);
    }
    parentPort.postMessage({n, bad, ways, list: list.length, want: a.want.length});
  });
} else (async () => {
  const t0 = Date.now(), D = await P.read(path.join(WORK, 'disc/disc1.chd'), A), W = P.world(D), M = G.mend(D.M), last = G.STEPS.length - 1, until = t0 + 170000, sec = () => Math.round((Date.now() - t0) / 1000) + ' s';
  let bad = 0, n = 0; const ok = (c, m) => { n++; if (!c) { bad++; console.log('FAIL ' + m); } }, sum = {list: 0, want: 0, ways: 0}, saved = [], back = [];
  const only = process.env.TRAIL === 'only', lanes = Array.from({length: only ? 0 : +(process.env.LANES || 1)}, () => new Worker(__filename, {workerData: D})), wait = {};
  lanes.forEach(w => { w.on('message', m => { m.bad.forEach(b => ok(false, 'step ' + (m.n + 1) + ': ' + b)); for (const s in sum) { sum[s] += m[s]; n += m[s]; } wait[m.n](); }); w.on('error', e => { ok(false, 'a worker: ' + e.stack); Object.values(wait).forEach(r => r()); }); });
  const look = k => only || back.push(new Promise(r => { wait[k] = r; lanes[k % lanes.length].postMessage({n: k, at: saved[k]}); }));

  /* 1: does the step say what was needed first, or does it happen by itself? '' or what's wrong */
  const exits = (room, zone) => (M.rooms[room].exits || []).filter(e => e.zone === zone);
  function said(t, s, need, target) {
    const id = t.what.item || t.what.flag, item = !!t.what.item, ex = exits(t.room, t.zone), way = G.route(M, x => t.before.flag(x), t.room, target, s.key ? [s.key] : []), names = q => q[item ? 2 : 0] === id;
    if (t.why === 'walk' || t.why === 'do' && t.room === target || !item && id === s.key || (s.need || []).some(names) || item && words(s.h + (need && need[3] || '')).includes(id)) return '';
    if (ex.some(e => e.lock && e.lock.open.some(l => l.some(c => c[0] === id && c[1])))) return '';
    if (way && way.rooms.length && ex.some(e => e.to.includes(way.rooms[0]))) return '';
    if (t.room === target && !ex.length && t.after.room === target) return '';
    const what = (item ? 'item ' : 'flag ') + id + ' (room ' + t.room + ', zone ' + t.zone + ')'; return (s.want || []).some(names) ? 'can\'t be done without ' + what + ', which it only calls good to have' : 'needs ' + what + ' first and doesn\'t say so';
  }
  let g = new P.Game(W, {fight}), step = -1, won = false, acts = 0; g.enter(1, 0);
  for (let k = 0; k < 200 && !won; k++) {
    const a = G.at(x => g.flag(x)), s = a.step; if (a.i !== step) { ok(a.i === step + 1, 'after step ' + (step + 1) + ' the guide goes on to ' + (a.i + 1)); step = a.i; saved[step] = g.save(); look(step); }
    const flag = a.need ? a.need[0] : s.f.find(x => !g.flag(x));
    if (step === last) { won = P.explore(g).acts.some(q => q.over && q.after.flag(flag) && q.last.some(l => l.startsWith('fight'))); break; }
    const r = P.get(g, {flag}, a.room, until); if (!r) { ok(false, 'step ' + (step + 1) + ' (flag ' + flag + ', room ' + a.room + ') can\'t be done now'); break; }
    for (const t of r.trail) { const w = said(t, s, a.need, a.room); ok(!w, 'step ' + (step + 1) + ' ' + w); acts++; if (process.env.TRAIL) console.log((step + 1) + '  ' + t.room + '/' + t.zone + ' ' + t.why + ': ' + t.last.join(' ')); } g = r.after;
  }
  if (only) process.exit(won && !bad ? 0 : 1);
  ok(won, 'the story is not played to its last fight'); console.log('played ' + step + ' steps to the last fight, ' + acts + ' things done, ' + sec());

  /* the numbers and warnings in the words. from: the game as it is where that flag's step begins, in a room of it */
  const at = f => G.STEPS.findIndex(s => s.f.includes(f)), from = (f, room, more) => new P.Game(W, {fight}).load({...saved[at(f)], ...(room === undefined ? {} : {room, sec: 0, pos: null}), ...more});
  const press = (c, zone, plan, ev) => { const z = c.spots().find(q => q.zone === zone && q.ev === (ev || 7)); if (z) c.use(z, plan || []); return c; }, fights = l => l.filter(x => x.startsWith('fight')).length;
  const orders = l => l.length < 2 ? [l] : l.flatMap((x, k) => orders([...l.slice(0, k), ...l.slice(k + 1)]).map(p => [x, ...p])), says = (f, re) => re.test(G.STEPS[at(f)].h);
  if (won && [217, 201, 209, 89, 145, 138].every(f => at(f) >= 0)) {
    const organ = orders([0, 1, 2, 3]).filter(p => press(from(217, 84), 48, p).flag(217)).join(' | '); ok(organ === '2,1,0,3' && says(217, /the third, the second, the first, the fourth/), 'the organ opens for ' + organ);
    const wrong = press(from(217, 84), 48, [0, 0, 0, 0]), off = wrong.flag(217); ok(!off && press(wrong, 48, [2, 1, 0, 3]).flag(217), 'the organ after a wrong try');
    const beam = {zone: 128, ev: 7}, tries = from(201, 73, {flags: saved[at(201)].flags.concat(202, 206), pos: [-1300, 0, 400]}).uses(beam, 0), hit = tries.find(c => c.flag(201)), scale = tries.filter(c => c.flag(201)).map(c => c.lines.slice(-2).join('')); ok(scale.join() === '25' && says(201, /set it to 25/), 'the scale takes ' + scale);
    ok(tries.length > 1 && tries.filter(c => c !== hit).every(c => { const q = c.copy(); q.use(beam, hit.took); return q.flag(201); }), 'the scale after a wrong try');
    /* the dolls: from untouched and from every way they can stand (but right), the hint's words are done as they say; a wrong move is remembered through a door */
    const D4 = [210, 211, 212, 213], dolls = more => { const q = from(209, 79, {flags: saved[at(209)].flags.concat(more)}), h = G.hint(G.STEPS[at(209)], f => q.flag(f)), l = /now, move (.*?)\./.exec(h)[1], plan = ['first', 'second', 'third', 'fourth'].map(x => l.includes('the ' + x) ? 0 : 1); return press(q, 48, plan).flag(209) ? l : ''; };
    const all4 = [...Array(16).keys()].filter(k => k !== 3).map(k => dolls([330, ...D4.filter((_, i) => k >> i & 1)])); ok(dolls([]) === 'the first and the fourth' && all4.every(l => l) && new Set(all4).size === 15 && all4.includes('the second'), 'the dolls: ' + [dolls([]), ...all4].join(' | '));
    const moved = press(from(209, 79), 48, [0, 0, 1, 1]), again = new P.Game(W, {fight}).load(moved.save()); ok(!moved.flag(209) && again.flag(330) && G.hint(G.STEPS[at(209)], f => again.flag(f)).includes('move the second and the fourth.'), 'the dolls after a wrong try');
    /* the tiles: a right one stays lit, any other puts all out */
    const lit = q => [301, 302, 303, 304, 305, 306, 307, 308].filter(f => q.flag(f)).length, step8 = l => { const q = from(169, 40, {flags: saved[at(169)].flags.concat(165)}); l.forEach(z => press(q, z, [], 5)); return q; };
    ok(lit(step8([129, 130])) === 2 && lit(step8([129, 130, 129])) === 2 && lit(step8([129, 130, 128])) === 0 && step8([129, 130, 131, 132, 131, 133, 134, 135, 136]).flag(169) && step8([129, 130, 128, 136, 135, 134, 133, 131, 132, 130, 129]).flag(169) && says(169, /side by side, and a step on any other puts them all out/), 'the tiled floor');
    const bag = saved[at(89)].bag, tower = b => P.explore(from(89, undefined, {bag: b})).acts.some(q => q.room === 89 && q.over); ok(!tower(bag) && tower(bag.filter(x => x !== 96)) && says(89, /Don't go in without the \{96\}/), 'the bell tower ends the game without the pendant, and only then');
    const cell = (item, flag) => { const q = saved[at(145)], a = P.explore(from(145, undefined, {bag: q.bag.filter(x => x !== 120).concat(item), flags: q.flags.filter(x => x !== 197).concat(flag)})).acts.find(a => a.room === 22 && a.after.flag(145)); return a ? fights(a.last) : 0; };
    const cells = [cell([120], [197]), cell([120], []), cell([], [197]), cell([], [])].join(); ok(cells === '1,2,2,2' && says(145, /it is the only one/), 'the girl\'s cell: one fight with the letter and the prayer, else two: ' + cells);
    const bars = l => l.reduce((c, z) => press(c, z), from(138, 24)).flag(138); ok(bars([96, 112, 144]) && !bars([144]) && !bars([96, 144]) && !bars([112, 144]), 'the cells: both things have to be looked at before the bars');
    for (const [f, room] of [[137, 19], [139, 31], [119, 37], [104, 48], [143, 64], [108, 72], [148, 83]]) { const k = P.explore(from(f)).acts.filter(a => a.room === room && a.zone === 160 && a.ev === 5 && fights(a.last)); ok(M.rooms[room].save && k.length && says(f, /save point/), 'step ' + (at(f) + 1) + ' and what guards its save point'); }
  } else ok(false, 'the words\' numbers weren\'t tried');
  await Promise.all(back); lanes.forEach(w => w.terminate());
  console.log('STILL OPEN ' + sum.list + ' lines, GOOD TO HAVE ' + sum.want + ', ' + sum.ways + ' ways looked at, ' + sec());
  console.log((bad ? bad + ' of ' : 'all ') + n + ' checks ' + (bad ? 'FAILED' : 'passed')); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(e.stack); process.exit(1); });
