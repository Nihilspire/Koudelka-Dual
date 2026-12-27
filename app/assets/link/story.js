/* Link's story hint, progress meter and "what lives here" (0.14; Dual Playbook 05 "NEXT guide", "Progress or checklist", "Encounter table").
   The steps, the rooms' names and the counting are guide.js's; this draws them:
   - NEXT, the strip under the MAP: the place the story goes to, which door leads there and how many rooms on. The hint itself waits for a tap.
     On the map the door is ringed, with a dotted line to it (maplive.js).
   - the STORY tab: NEXT again, STILL OPEN (what the story lets you walk past: how far each is, and dim at the end what a shut door is in the
     way of), and PROGRESS: the story, bosses, items and rooms. The story's count is the same everywhere: the steps behind you, of all.
   - the tab in the map's corner: what can attack in this room, from kit/foes.json (the menu makes it from the disc's room files). A kind not
     met yet is dimmed; one that waits for the story is only a "?". How often each comes isn't on the disc as far as anyone has read it, so
     nothing here says so. Kinds met are kept on this device (kd_met).
   Everything reads the running game's flags; nothing is written. Uses the page's globals (T, rd, flag, roomId, leaderPos, kitMap, kitMan, kitUrl,
   itemName, foeName, ruled, bar, CFG, LS, MAPNM). */
(function (G) {
'use strict';
const SP = '<span class="sp"></span>';
const row = (h, cls) => '<div class="row' + (cls ? ' ' + cls : '') + '">' + h + '</div>';
/* words that wrap, in the page's normal letters (small: 1) */
const words = (s, col, z) => '<div class="mw' + (z ? '' : ' big') + '">' + String(s).split(' ').map(w => T(w, col, z)).join('') + '</div>';
const tap = (label, js) => ' role="button" aria-label="' + String(label).replace(/["<>&]/g, '') + '" onclick="' + js + '"';

/* ---- the story now, read once a change ---- */
let memo = {key: null, v: null};
function side(P, x, z) {   /* where in the room, as the map shows it */
  const w = P.w / P.k, h = P.h / P.k, dx = x - (P.x0 + w / 2), dz = z - (P.z0 - h / 2);
  return Math.hypot(dx, dz) < Math.max(w, h) * .1 ? 'MIDDLE' : KDGuide.dir(dx, dz);
}
const fill = h => h.replace(/\{(\d+)\}/g, (m, n) => itemName(+n));
const the = n => (/'s /.test(n) ? '' : 'the ') + n;   /* the Blue Key, but Someone's Doll */
const farOf = n => !n ? 'IN THIS ROOM' : n === 1 ? 'NEXT ROOM' : n + ' ROOMS';
/* the way from the leader's room to another: {rooms, shut, spots: the doors to take in this one, door: "NE DOOR", far: "3 ROOMS"} or null */
function wayTo(s, f, room, keys) {
  const id = roomId(s), M = kitMap(), R = M && id != null ? M.rooms[id] : null, p = leaderPos(s), w = R ? KDGuide.route(M, f, id, room, keys, p) : null; if (!w) return null;
  const at = w.exits.filter(e => e.at).map(e => e.at); let door = '';
  if (at.length && R.plan) { let b = at[0]; if (p) at.forEach(a => { if (Math.hypot(a[0] - p.x, a[1] - p.z) < Math.hypot(b[0] - p.x, b[1] - p.z)) b = a; }); door = side(R.plan, b[0], b[1]) + ' DOOR'; }
  return {rooms: w.rooms, shut: w.shut, spots: at, door, far: farOf(w.rooms.length)};
}
/* null while the flags aren't in. room, place, far, door, spots (this room's, to mark), words, need, want, way, i of n, prog, asides */
function look(s) {
  const b = s.G ? rd(s.G + 0x124, 128) : null, id = roomId(s); if (!b || id == null) return null;
  const M = kitMap(), man = kitMan(), f = n => !!(b[n >> 3] >> (n & 7) & 1), p = leaderPos(s), key = [id, KDGuide.half(id, f, p), M ? 1 : 0, man ? man.t : 0].concat(Array.from(b)).join();
  if (memo.key === key) return memo.v;
  const a = KDGuide.at(f), st = a.step, R = M && M.rooms[id], here = id === a.room;
  const v = {i: a.i, n: KDGuide.STEPS.length, room: a.room, place: KDGuide.name(a.room), here, spots: [], door: '', far: here ? 'IN THIS ROOM' : '', f};
  v.way = wayTo(s, f, a.room, st && st.key ? [st.key] : []);
  if (v.way && !here) { v.spots = v.way.spots; v.door = v.way.door; v.far = v.way.far; }
  if (here && R) {   /* in the room: the thing to pick up, where the disc says where it lies */
    const to = a.need ? [a.need[0]] : st ? st.f : [], it = R.items.find(i => i.at && to.includes(i.f)); if (it) { v.spots = [it.at]; if (R.plan) v.door = side(R.plan, it.at[0], it.at[1]) + ','; }
  }
  v.words = st ? fill(KDGuide.hint(st, f)) : 'The top of the tower, and the last fight. Winning it and losing it are two different endings.';
  v.need = !a.need ? null : {place: KDGuide.name(a.need[1]), words: a.need[3] ? fill(a.need[3]) : 'You need ' + the(itemName(a.need[2])) + ' first.'};
  v.goal = st ? KDGuide.name(st.r) : v.place;
  v.want = a.want.map(w => (w[2] ? itemName(w[2]) : fill(w[3])) + ': ' + KDGuide.name(w[1]));
  v.asides = KDGuide.waits(M, f, id, p).map(x => ({...x, words: fill(x.h), far: x.shut ? 'NOT NOW' : x.way ? farOf(x.way.rooms.length) : ''}));
  v.prog = KDGuide.progress(M, f, false);
  memo = {key, v}; return v;
}

/* ---- NEXT ---- */
function strip(s) {
  if (!CFG.next) return '';
  const v = look(s); if (!v) return '<div class="pan next">' + row(T('NEXT', 'o', 1) + T('...', 'g', 1)) + '</div>';
  return '<div class="pan next"' + tap('NEXT, ' + v.place + '. TAP FOR A HINT', "openPop({view:'hint'})") + '>' +
    row(T('NEXT', 'o', 1) + T(v.place, 'y') + SP + (v.door ? T(v.door, 'w', 1) : '') + (v.far ? T(v.far, v.here ? 'n' : 'g', 1) : '')) +
    row(T('TAP FOR A HINT', 'c', 1) + SP + T('STORY', 'o', 1) + bar('xp', v.prog.story[0], v.prog.story[1]) + T(v.prog.story[0] + '/' + v.prog.story[1], 'w', 1)) + '</div>';
}
/* the plan's spots to mark: in the picture's pixels */
function marks(s) {
  const v = CFG.next ? look(s) : null, id = roomId(s), M = kitMap(), R = M && M.rooms[id], P = R && R.plan; if (!v || !P) return [];
  return v.spots.map(a => [(a[0] - P.x0) * P.k, (P.z0 - a[1]) * P.k]);
}

/* ---- the STORY tab ---- */
const count = v => v.prog.story[0] + '/' + v.prog.story[1];
function gauge(label, n) { return '<div class="gauge">' + row(T(label, 'o', 1) + SP + T(n[0] + '/' + n[1], n[0] === n[1] ? 'n' : 'w', 1)) + bar('xp', n[0], n[1]) + '</div>'; }
function view(s) {
  const v = look(s); if (!v) return '<div class="pan" style="flex:1">' + T('Reading the story...', 'g') + '</div>';
  const p = v.prog; let h = '<div class="story">';
  if (CFG.next) {
    h += '<div class="stcol"><div class="pan nextcard"' + tap('NEXT, ' + v.place + '. TAP FOR A HINT', "openPop({view:'hint'})") + '>' + ruled(T('NEXT', 'y'), T(count(v), 'g', 1)) +
      row(T(v.place, 'w')) + row((v.door ? T(v.door, 'w', 1) : '') + T(v.far || '-', v.here ? 'n' : 'g', 1)) + row(T('TAP FOR A HINT', 'c', 1) + SP + '<i class="arrow"></i>') + '</div>';
    h += '<div class="pan openlist">' + ruled(T('STILL OPEN', 'y', 1), T(v.asides.length, 'g', 1)) + '<div class="oplist">' +
      (v.asides.length ? v.asides.map(a => '<div class="oprow' + (a.shut ? ' notnow' : '') + '"' + tap(KDGuide.name(a.room) + (a.far ? ', ' + a.far : ''), "openPop({view:'aside',i:" + a.i + '})') + '>' + (pic(a.item) || (kitMan() ? '<span class="noic"></span>' : '')) + T(KDGuide.name(a.room), a.shut ? 'g' : 'w', 1) + SP + (a.far ? T(a.far, 'g', 1) : '') + '<i class="arrow"></i></div>').join('') : row(T('Nothing else is waiting', 'g', 1))) + '</div></div></div>';
  }
  h += '<div class="pan prog"' + (p.all === null ? '' : tap('PROGRESS, PART BY PART', "openPop({view:'parts'})")) + '>' + ruled(T('PROGRESS', 'y')) +
    (p.all === null ? '' : '<div class="pct">' + T(p.all + '%', p.all === 100 ? 'n' : 'w', 3) + '</div>') + gauge('STORY', p.story) + gauge('BOSSES', p.boss) +
    (p.all === null ? words('Items and rooms come with the disc pictures (menu, SYSTEM)', 'g', 1) : gauge('ITEMS', p.items) + gauge('ROOMS', p.rooms) + SP + row(T('PART BY PART', 'c', 1) + SP + '<i class="arrow"></i>')) + '</div>';
  return h + '</div>';
}
/* an item's picture, only once it's in the kit; nothing in its place without one */
function pic(id) { const u = id ? kitUrl('it/' + id) : ''; return u ? '<img class="ic" alt="" src="' + u + '">' : ''; }

/* ---- what lives here ---- */
let foes = {m: null, t: -1, at: -1e9};
function table() {
  if (!DUAL || !Native.genRead) return null; const man = kitMan(), t = man ? man.t : 0;
  if (foes.m ? foes.t === t : performance.now() - foes.at < 5000) return foes.m;
  foes.at = performance.now(); foes.t = t; foes.m = null; if (man && !man.foes) return null;
  try { const m = JSON.parse(Native.genRead('kit/foes.json') || 'null'); if (m && m.v === 1 && m.rooms && m.kinds) foes.m = m; } catch (e) {}
  return foes.m;
}
let MET = {}; try { MET = JSON.parse(LS.get('met', '{}')) || {}; } catch (e) { MET = {}; }
function met(type) { if (!type || MET[type]) return; MET[type] = 1; LS.set('met', JSON.stringify(MET)); }
/* the room's kinds: [{t, boss, lo, hi, met, story: it waits for the story}]; the story's fight goes from the list once it's won. Four rooms (10, 38,
   55, 67) have a fight's set on the disc that their scripts never start: guide.js knows no fight there, and neither does the list */
function lives(s, id) {
  const M = table(), q = M && M.rooms[id]; if (!q) return [];
  const out = [], seen = {}, w = KDGuide.fight(id), over = w ? flag(s, w) !== false : +id !== KDGuide.LAST;
  const add = (t, story) => { if (seen[t]) return; seen[t] = 1; const k = M.kinds[t] || [0, 0, 0]; out.push({t, boss: !!k[0], lo: k[1], hi: Math.max(k[1], k[2]), met: !!MET[t], story}); };
  if (!over) (q.s || []).forEach(t => add(t, true)); (q.r || []).forEach(g => g.forEach(t => add(t, false)));
  return out;
}
function corner(s, id) {
  if (!CFG.lives) return ''; const l = lives(s, id); if (!l.length) return '';
  const k = l.find(x => x.met) || l.find(x => !x.story), u = k ? kitUrl('foe/' + k.t.toString(16)) : '';
  return '<span class="foetab"' + tap('WHAT LIVES HERE, ' + l.length, "event.stopPropagation();openPop({view:'lives',room:" + id + '})') + '>' + (u ? '<img alt="" src="' + u + '"' + (k.met ? '' : ' class="un"') + '>' : T('?', 'r')) + '<span class="n">' + T(l.length, 'y', 1) + '</span></span>';
}
function lifeCard(k) {
  const known = k.met || !k.story, u = known ? kitUrl('foe/' + k.t.toString(16)) : '', name = k.met ? foeName(k.t) || 'MET BEFORE' : known ? 'NOT MET YET' : '?';
  const drop = !known ? '' : !k.lo ? T('Drops nothing', 'g', 1) : T('Drops', 'o', 1) + (k.hi > k.lo ? T('one of ' + (k.hi - k.lo + 1), 'g', 1) : '');
  return '<div class="life' + (k.met ? '' : ' un') + '" data-type="' + k.t.toString(16) + '"><div class="foe' + (u ? ' pic' : '') + '">' + (u ? '<img alt="" src="' + u + '">' : T('?', 'r', 3)) + '</div><div class="col">' +
    words(name, k.met ? 'y' : known ? 'w' : 'r', 1) + (known && k.boss ? row(T('BOSS', 'r', 1)) : '') + (k.story ? words('Waits here for the story', 'g', 1) : '') + (drop ? row(drop) : '') + (known && k.lo ? words(itemName(k.lo) + (k.hi > k.lo ? ' to ' + itemName(k.hi) : ''), 'w', 1) : '') + '</div></div>';
}

/* ---- the sheets a tap opens: '' closes it ---- */
const HEAD = (a, b) => '<div class="sheet">' + ruled(a, b), FOOT = ruled(T('Tap to close', 'g', 1)) + '</div>';
function wayHtml(w, M) {
  if (!w) return M ? row(T('No way there from this room that the map knows', 'g', 1)) : ''; if (!w.rooms.length) return row(T('You are in the room', 'n', 1));
  const l = w.rooms.slice(0, 7).map(r => KDGuide.name(r)), more = w.rooms.length - l.length;
  return words((w.door ? w.door + ' > ' : '') + l.join(' > ') + (more > 0 ? ' > ' + more + ' MORE' : ''), 'w', 1) + (w.shut ? row(T('A door on the way is shut for now', 'r', 1)) : '');
}
function popup(it, s) {
  const v = look(s);
  if (it.view === 'lives') { const l = roomId(s) === it.room ? lives(s, it.room) : []; return l.length ? HEAD(T('WHAT LIVES HERE', 'y'), T(KDGuide.name(it.room), 'g', 1)) + '<div class="lives">' + l.map(lifeCard).join('') + '</div>' + FOOT : ''; }
  if (!v) return '';
  if (it.view === 'hint') return HEAD(T('NEXT', 'o') + T(v.need ? v.goal : v.place, 'y'), T(count(v), 'g', 1)) + words(v.words, 'w') +
    (v.need ? ruled(T('FIRST', 'o', 1) + T(v.need.place, 'y', 1)) + words(v.need.words, 'w') : '') + (v.want.length ? ruled(T('GOOD TO HAVE', 'o', 1)) + v.want.map(w => words(w, 'w', 1)).join('') : '') +
    ruled(T('THE WAY', 'o', 1)) + wayHtml(v.way, kitMap()) + FOOT;
  if (it.view === 'aside') { const a = v.asides.find(x => x.i === it.i); return a ? HEAD(T('STILL OPEN', 'o') + T(KDGuide.name(a.room), 'y')) + '<div class="withpic">' + pic(a.item) + words(a.words, 'w') + '</div>' + ruled(T('THE WAY', 'o', 1)) + wayHtml(wayTo(s, v.f, a.room, [a.flag]), kitMap()) + FOOT : ''; }
  if (it.view === 'parts') { const p = v.prog; if (p.all === null) return '';
    return HEAD(T('PART BY PART', 'y'), T(p.all + '%', 'w', 1)) + '<div class="parts"><span></span>' + T('ROOMS', 'o', 1) + T('ITEMS', 'o', 1) +
      p.areas.map(a => a[1] ? T(a[0], a[1] === a[2] && a[3] === a[4] ? 'n' : 'w', 1) + T(a[1] + '/' + a[2], a[1] === a[2] ? 'n' : 'w', 1) + (a[4] ? T(a[3] + '/' + a[4], a[3] === a[4] ? 'n' : 'w', 1) : T('-', 'g', 1)) : T('NOT SEEN YET', 'g', 1) + T('-', 'g', 1) + T('-', 'g', 1)).join('') + '</div>' + FOOT; }
  return '';
}
G.KDStory = {look, strip, marks, view, corner, lives, met, popup, table};
})(window);
