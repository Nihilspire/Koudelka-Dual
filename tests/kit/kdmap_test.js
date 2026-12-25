/* tests/kit/kdmap_test.js (Koudelka Dual 0.5, 0.6): the rooms' maps (app/assets/link/kdmap.js), made from the real discs the way the menu
   makes them, checked by numbers only. Nothing is written anywhere.
   node tests/kit/kdmap_test.js [disc files...]   (default: $KOUDELKA_WORK/disc/disc1.chd to disc4.chd)
   With KD_OLD_LINK (or ~/kd_old_link.html) set to Koudelka Dual 0.1's recovered Link page (Recovered\...\assets\link\index.html,
   which carries Koudelka Link 0.7's hand-made room table), the map is checked against that table too: rooms' "seen" flags, every
   exit and where it is, which flags open it, every item (flag, item number, spot, hidden or not), every save point. Only numbers
   are compared and printed.
   What's known (2026-12-09): 92 rooms; 0.7's 182 exits all found, plus 8 it didn't list; its 99 items all found. Four locks differ
   from 0.7's, each because the room's script has more to it than the table had (49 to 50, 55 to 54, 61 to 62, 70 to 76).
   0.6: each room's plan (its frame: long side 256; against 0.7's table, the same scale in 89 rooms) and every camera's picture
   (288, 320 x 240, the same on every disc). tests/kit/old_pics_check.py compares the pictures themselves with 0.1's. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), crypto = require('crypto');
const ROOT = path.join(__dirname, '..', '..');
const RH = require(path.join(ROOT, 'app', 'assets', 'menu', 'rahash.js'));
const KD = require(path.join(ROOT, 'app', 'assets', 'link', 'kdart.js'));
const KM = require(path.join(ROOT, 'app', 'assets', 'link', 'kdmap.js'));
const WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
let bad = 0;
const say = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; };
function reader(file) {
  const fd = fs.openSync(file, 'r');
  return { size: fs.fstatSync(fd).size, close: () => fs.closeSync(fd), read: async (off, len) => {
    const b = Buffer.alloc(len); const n = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); } };
}

/* a made-up room: a floor of three triangles (one in zone 1), and a script whose zone-1 handler goes to room 9 when flag 5 is set and
   flag 6 isn't, and otherwise says so (made-up text) */
function madeUp() {
  const code = [], at = () => code.length;
  const op = (...b) => code.push(...b), i32 = v => [v & 255, v >> 8 & 255, v >> 16 & 255, v >> 24 & 255];
  const push = v => op(0x17, ...i32(v)), game = (id, n) => { push(id); op(0x08, 0xe7, 0x03, n + 1); };
  const fix = (p, v) => code.splice(p, 4, ...i32(v));
  const file = '\\MDT\\XYZ\\XYZ09000.MDT;1', msg = 'It will not open.';
  const enc = t => { const o = [0x60, 0x60]; for (const c of t) { const k = c.charCodeAt(0); o.push(0x60 | k & 15, 0x60 | k >> 4); } return o.concat(0, 0); };
  const data = [...Buffer.from(file), 0], mAt = data.length; data.push(...enc(msg));
  // routine A: switch on its argument; case 1 calls routine B
  op(0x0c, 0, 0); op(0x21, 12, 0, 0x13); op(0x1c); push(1); op(0x52, 0x05); const toNext = at(); op(0, 0, 0, 0);
  op(0x09); const callB = at(); op(0, 0, 0, 0, 0); op(0x04); const toEnd = at(); op(0, 0, 0, 0);
  fix(toNext, at()); fix(toEnd, at()); op(0x0d);
  // routine B: if (flag 5 && flag 6 == 0) go to room 9 else the message
  const B = at(); fix(callB, B); code[callB + 4] = 0;
  op(0x0c, 0, 0); push(5); game(52, 1); op(0x1c, 0x05); const sc = at(); op(0, 0, 0, 0); op(0x25);
  push(6); game(52, 1); push(0); op(0x52); fix(sc, at());
  op(0x05); const toElse = at(); op(0, 0, 0, 0);
  [1, 2, 0, 9, 3, 4].forEach(push); op(0x24, ...i32(0x80000000)); game(12, 7);
  op(0x04); const toDone = at(); op(0, 0, 0, 0);
  fix(toElse, at()); push(224); push(0); op(0x24, ...i32(0x80000000 + mAt)); game(60, 3);
  fix(toDone, at()); op(0x0d);
  const s = [...i32(0), ...Buffer.from('SACNOTH RURI0110'), ...i32(code.length), ...code, ...i32(data.length), ...data];
  // the floor: offset (1000, 0, -2000); two plain triangles and one in zone 1
  const tri = (a, b, c, z) => { const t = new Array(40).fill(0); [a, b, c].forEach((v, k) => { const o = 12 + k * 8;
    [v[0], 0, v[1]].forEach((n, j) => { t[o + j * 2] = n & 255; t[o + j * 2 + 1] = n >> 8 & 255; }); }); t[36] = z; return t; };
  const fl = new Array(64).fill(0); fl[14] = 3; fl.splice(16, 4, ...i32(1000)); fl.splice(24, 4, ...i32(-2000));
  fl.push(...tri([0, 0], [600, 0], [0, 600], 0), ...tri([600, 0], [600, 600], [0, 600], 0), ...tri([600, 0], [900, 0], [600, 300], 1));
  const head = 76, b = new Uint8Array(head + fl.length + s.length), v = new DataView(b.buffer);
  b.set(Buffer.from('mdt0')); v.setUint32(4, b.length - 12, true); v.setUint32(8, 0x5A5A5A08, true);
  v.setUint32(12, head, true); v.setUint32(16, 0, true); v.setUint32(20, head, true); v.setUint32(24, fl.length, true);
  v.setUint32(28, head + fl.length, true); v.setUint32(32, s.length, true);
  b.set(fl, head); b.set(s, head + fl.length);
  return {b, msg};
}

(async () => {
  const {b, msg} = madeUp(), r = KM.room(b, 'XYZ08');
  say(r.tris.length === 3 && r.tris[0][0] === 1000 && r.tris[0][1] === -2000 && r.tris[2][6] === 1, 'made-up room: the floor, its offset and zones');
  const e = r.exits[0] || {};
  say(r.exits.length === 1 && e.zone === 1 && e.to.join() === '9' && e.at && e.at[0] === 1700 && e.at[1] === -1900, 'made-up room: the exit, its zone, room and spot');
  say(e.lock && JSON.stringify(e.lock.open) === '[[[5,true],[6,false]]]' && e.lock.msg === msg, 'made-up room: the lock (flag 5 and not flag 6, read through "&&") and its message');
  say(r.goes.XYZ09 === 9, 'made-up room: the room number from the go-to call');
  say(KM.sections(new Uint8Array(80)) === null && KM.script(new Uint8Array(40)) === null, 'not a room file, not a script: null');

  let files = process.argv.slice(2);
  if (!files.length) files = [1, 2, 3, 4].map(n => path.join(WORK, 'disc', 'disc' + n + '.chd')).filter(f => fs.existsSync(f));
  if (!files.length) console.log('SKIP the discs: none at ' + path.join(WORK, 'disc'));
  let M = null, H = null, CH = null;
  for (const f of files) {
    const rd = reader(f), base = path.basename(f);
    try {
      const d = await KD.iso((await RH.open(rd.read, rd.size)).sec);
      const t0 = Date.now(), m = await KM.build(d), ms = Date.now() - t0, j = JSON.stringify(m), h = crypto.createHash('sha256').update(j).digest('hex').slice(0, 16);
      const R = Object.values(m.rooms), n = k => R.reduce((a, x) => a + k(x), 0);
      console.log(base + ': ' + R.length + ' rooms, ' + n(x => x.tris.length) + ' triangles, ' + n(x => x.exits.length) + ' exits (' + n(x => x.exits.filter(y => y.lock).length) + ' with locks, '
        + n(x => x.exits.filter(y => !y.at).length) + ' by events), ' + n(x => x.items.length) + ' items (' + n(x => x.items.filter(y => !y.at).length) + ' without a spot), '
        + n(x => x.save ? 1 : 0) + ' saves; ' + j.length + ' bytes, ' + ms + ' ms, ' + h);
      say(R.length === 92 && R.every(x => x.seen != null) && n(x => x.items.length) === 99 && n(x => x.save ? 1 : 0) === 9 && j.length < 1e6, base + ': 92 rooms, each with its seen flag; 99 items; 9 saves; under 1 MB');
      say(R.every(x => x.exits.every(y => y.to.length && (!y.lock || y.lock.open.length))), base + ': every exit goes somewhere; every lock has a way to open');
      say(!H || h === H, base + ': the same map as ' + path.basename(files[0]));
      say(m.v === 2 && R.every(x => x.plan && Math.max(x.plan.w, x.plan.h) === 256 && Math.min(x.plan.w, x.plan.h) >= 16 && x.plan.k > 0), base + ': every room\'s plan, long side 256');
      // every camera's picture: 288, 320 x 240, opaque, the same on every disc
      const t1 = Date.now(), cs = KM.cams(d), ch = crypto.createHash('sha256'); let okc = 0;
      for (const c of cs) { const p = await KM.camOf(d, c.file); if (p && p.w === 320 && p.h === 240 && p.rgba.every(v => v >>> 24 === 255)) okc++;
        ch.update(c.name); if (p) ch.update(Buffer.from(p.rgba.buffer)); }
      const chs = ch.digest('hex').slice(0, 16);
      say(cs.length === 288 && okc === 288 && (!CH || chs === CH), base + ': 288 cameras\' pictures, 320 x 240, opaque' + (CH ? ', the same as ' + path.basename(files[0]) : '') + ' (' + (Date.now() - t1) + ' ms, ' + chs + ')');
      if (!M) { M = m; H = h; CH = chs; }
    } catch (err) { say(false, base + ': ' + (err && err.stack || err)); }
    rd.close();
  }

  const old = process.env.KD_OLD_LINK || path.join(os.homedir(), 'kd_old_link.html');
  if (!M || !fs.existsSync(old)) { console.log('SKIP Koudelka Link 0.7\'s table: ' + (M ? 'no ' + old : 'no map')); }
  else {
    const T = JSON.parse(fs.readFileSync(old, 'utf8').match(/var ROOMS=(\{.*?\});\n/s)[1]);
    const px = (R, a) => a ? [(a[0] - R.x0) * R.k, (R.z0 - a[1]) * R.k] : null, dist = (a, b) => a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 1e9;
    const same = (a, b) => { const fl = [...new Set(a.concat(b).flat().map(c => c[0]))], ev = (o, m) => o.some(t => t.every(([f, v]) => !!(m >> fl.indexOf(f) & 1) === v));
      for (let m = 0; m < 1 << fl.length; m++) if (ev(a, m) !== ev(b, m)) return false; return true; };
    let rooms = 0, seen = 0, ex = 0, exOk = 0, exNear = 0, lk = 0, lkOk = 0, it = 0, itOk = 0, itNear = 0, hid = 0, sv = 0, svOk = 0;
    const lkDiff = [];
    for (const id of Object.keys(T)) {
      const O = T[id], N = M.rooms[id]; rooms++;
      if (!N) continue;
      if (N.seen === O.mk) seen++;
      for (const d of O.d) {
        ex++;
        const e = N.exits.find(x => x.to.includes(d[2]));
        if (!e) continue;
        exOk++; if (dist(px(O, e.at), [d[0], d[1]]) <= 14) exNear++;
        if (d.length > 3 || e.lock) { lk++; if (d.length > 3 && e.lock && same(d[3], e.lock.open)) lkOk++; else if (d.length > 3) lkDiff.push(id + '-' + d[2]); }
      }
      for (const p of O.p) {
        it++;
        const x = N.items.find(y => y.item === p[2] && y.f === p[3]);
        if (!x) continue;
        itOk++;
        if (p[0] < 0 || dist(px(O, x.at), [p[0], p[1]]) <= 6) itNear++;
        if (p[0] < 0 || !!p[4] === !!x.hid) hid++;
      }
      if (O.s || N.save) { sv++; if (O.s && N.save && dist(px(O, N.save.at), [O.s[0], O.s[1]]) <= 12) svOk++; }
    }
    say(rooms === 92 && seen === 92, '0.7: every room\'s seen flag (' + seen + '/' + rooms + ')');
    say(exOk === ex && exNear >= ex - 1, '0.7: every exit (' + exOk + '/' + ex + '), ' + exNear + ' within 14 of its pixels (70 to 76 is two doors in the script, one in 0.7)');
    say(lkDiff.sort().join() === '49-50,55-54,61-62,70-76', '0.7: its locks open on the same flags (' + lkOk + '), but for the four the script says more about: ' + lkDiff.join(' '));
    say(itOk === it && itNear === it && hid === it, '0.7: every item (' + itOk + '/' + it + '), its flag and number, spot (' + itNear + ') and hidden or not (' + hid + ')');
    say(sv === 9 && svOk === 9, '0.7: every save point and its spot (' + svOk + '/' + sv + ')');
    let fk = 0, fs1 = 0;
    for (const id of Object.keys(T)) { const O = T[id], P = M.rooms[id] && M.rooms[id].plan; if (!P) continue;
      if (Math.abs(P.k / O.k - 1) < 0.01) fk++; if (Math.abs(P.w - O.w) <= 1 && Math.abs(P.h - O.h) <= 1) fs1++; }
    say(fk >= 89 && fs1 >= 89, '0.7: the plans\' frames: the same scale in ' + fk + ' rooms, the same size (to a pixel) in ' + fs1);
  }
  console.log(bad ? bad + ' FAILED' : 'ALL PASS');
  process.exit(bad ? 1 : 0);
})();
