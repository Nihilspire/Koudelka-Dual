/* THE END on Link's page (0.14, Dual Playbook 05 "End report", "Tap to sign", "Single screen: the end card shrinks after it's signed"; the
   signing pad is Symphony of the Night Dual's). The card itself is endcard.js.

   When it comes up (RAM-MAP "Scenes", from the game's own code): the movies that end the story are number 17 (the bell tower without the
   pendant, room 89), 19 (the last fight won) and 20 (lost; both room 92): scene A+0x368 is 3 with A+0x334 one more than the movie. After 19
   and 20 come story scene 22 (scene 4, A+0x334 22) and the end (scene 5, A+0x338 1); after 17 the end with A+0x338 0, which by itself is an
   ordinary game over. All three were played to their end in the driver (24 Dec 2026): one follows straight on the other, and the end's
   picture stays up until the game is reset. After other movies the room comes back for five seconds before the next thing, so the field only
   counts as the ending being over once it has been played for some seconds; the title and a battle count at once.

   The card's numbers are taken as the ending starts. It covers the whole page through the ending and the credits, and stays over the title
   until CLOSE. Once the game is played again, a card with nothing written on it folds away (LAST ENDING: on the quiet screen until then, in
   SETTINGS after), and a signed one closes. CLOSE holds until the ending is over. SAVE hands the card to the app (Native.cardSave, a file each,
   the menu's SIGNED CARDS); what the app can't take waits in this page's storage and is handed over at the next start. On one screen the
   card slides the panel out by itself, and shrinks to a small box once it's signed, so the credits stay in view. */
(function (G) {
'use strict';
const D = document.documentElement, $ = id => document.getElementById(id), now = () => performance.now();
const ENDING = {17: 1, 19: 1, 20: 1}, LAST_SCENE = 22, PLAY_MS = 6000;
const CSS = `
#endc{position:absolute;inset:0;z-index:10;display:none;flex-direction:column;overflow-y:auto;padding:3rem 6rem;background:radial-gradient(ellipse at 50% 30%,#2b2417,#0c0a06 70%,#020202)}
#app.theend>#endc{display:flex}
#endin{margin:auto 0;width:100%}
#endmsg{height:8rem;margin-top:4rem;text-align:center;line-height:0}
#sigbox{cursor:pointer;touch-action:none;border-color:#967a49}
.kdsig.done #sigbox{border-color:#4f8a4f}
#sigbox:active{border-color:#edce87}
#sighint{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none}
#sigts{display:flex;flex-direction:column;gap:2rem}
#sigbtn{display:flex;gap:4rem}
.echip{display:inline-flex;align-items:center;justify-content:center;min-width:44rem;height:max(30rem,42px);padding:0 4rem;border:1rem solid #967a49;background:linear-gradient(115deg,#292619,#141410 55%,#211d14);cursor:pointer;touch-action:manipulation}
.echip.go{border-color:#edce87;background:linear-gradient(#63301e,#32140f)}
.echip.off{opacity:.35;pointer-events:none}
.echip:active{background:#523521}
#endmini{display:none}
html.panelonly.compact #app{width:var(--cw);height:var(--ch);top:calc(50% - var(--ch) / 2);bottom:auto;padding:0;border:1rem solid #967a49}
html.panelonly.compact #railBtn{right:var(--cw)}
html.compact #app>*{display:none!important}
html.compact #app>#endmini{display:flex!important;position:absolute;inset:0;flex-direction:column;align-items:center;justify-content:center;gap:4%;padding:4% 0;cursor:pointer;line-height:0;background:#0c0a06}
#endmini canvas{width:88%;flex:1;min-height:0;border:1rem solid #4f8a4f;background:#0f0c08}
html.nowait #app,html.nowait #railBtn{transition:none}
#pad{position:fixed;inset:0;z-index:40;display:none;flex-direction:column;gap:4px;padding:4px;touch-action:none;background:radial-gradient(ellipse at 50% 40%,#2b2417,#0c0a06 75%,#020202)}
html.panelonly #pad{background:rgba(6,5,3,.92)}
html.pad #pad{display:flex}
html.pad #app,html.pad #railBtn{visibility:hidden}
#padbox{flex:1;min-height:0;position:relative;border:2px solid #ffd23c;background:rgba(15,12,8,.75)}
#padbox canvas{position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:crosshair}
#padbox>i{position:absolute;left:5%;right:5%;top:70%;height:1px;background:#6b5335}
#padx{position:absolute;left:5%;bottom:calc(30% + 2rem);opacity:.6;line-height:0}
#padhint{position:absolute;left:0;right:0;top:26%;display:flex;flex-direction:column;align-items:center;gap:6rem}
#padx,#padhint{pointer-events:none}
#padbtn{flex:none;display:flex;gap:8px;justify-content:center;height:max(20rem,min(48px,16.6vh))}
#padbtn .echip{flex:1;max-width:100rem;height:100%}
`;
/* E: {c: the card (endcard.js), saved, closed, open: brought back by hand, live: its ending is still playing, past: the game has been played
   since, chip: LAST ENDING on the quiet screen, msg} */
let E = null, snap = null, snapAt = -1e9, known = false, playing = false, hits = 0, reply = 0, away = 0, playAt = 0, shown = false, compact = false, padUp = false, pen = null, key = '', drawn = '';
let swapAt = -1e9, spent = -1e9, lastPointer = -1e9;   /* when something last changed places; until when a click is spent; the last press or lift */
const downs = {}, dead = {};                            /* pointers on the glass; those whose whole press does nothing */
const t = (s, k, z) => T(s, k, z === undefined ? 1 : z);
function set(el, h) { if (el && el.__h !== h) { el.__h = h; el.innerHTML = h; } }   /* only when it changes: a button redrawn under a finger loses the tap */
const inked = () => !!(E && E.c.s && E.c.s.length);

/* ---- which ending is playing ---- */
/* its movie's number (-1: one is, its movie went unseen), 0 none, null can't tell now. was: the one that was playing */
function signal(s, sc, linked, was) {
  if (!linked || sc == null || !s.A) return null;
  const n = u32(s.A + 0x334), m = u32(s.A + 0x338);
  if (sc === 3) return n == null ? null : ENDING[n - 1] ? n - 1 : 0;
  if (sc === 4) return n == null ? null : n === LAST_SCENE ? was || -1 : 0;
  if (sc === 5) return m == null ? null : m === 1 ? was || -1 : was === 17 ? 17 : 0;
  return 0;
}
/* the party and the time as last seen while playing: a movie may already have put the room away */
function note(s) {
  const n = Math.max(1, Math.min(3, s.size || 1)), p = [];
  for (let i = 0; i < n; i++) { const c = chr(s.P, i), lv = c ? u8(c + 0x477) : null; if (lv) p.push([idOf(c, i), cname(i, c), lv]); }
  if (p.length) { snap = {p, t: playTime(s)}; snapAt = now(); }
}
function make(s, v, dev) {
  if (!snap) note(s);
  const time = playTime(s), g = G.KDGuide && s.G ? KDGuide.progress(kitMap(), n => flag(s, n), v === 19) : null;
  let used = false; try { used = !!(Native.devUsed && Native.devUsed()); } catch (e) {}
  return {ts: 0, date: '', at: Date.now(), v, t: time != null ? time : snap ? snap.t : null, p: snap ? snap.p : [],
    n: g ? {story: g.story, boss: g.boss, items: g.items, rooms: g.rooms} : {}, all: g ? g.all : null, areas: g ? g.areas : [], dev: dev || used ? 1 : 0, s: [], u: 1};
}
function begin(s, v) { padClose(); E = {c: make(s, v), saved: false, closed: false, open: false, live: true, past: false, chip: false, msg: ''}; key = ''; keep(); }

/* each draw of the page: true while the card covers it */
function tick(s, sc, linked) {
  const fresh = lastOk !== reply; reply = lastOk;
  if (linked && (sc === 1 || sc === 2) && s.load !== 1 && now() - snapAt > 1000) note(s);
  const was = E && E.live ? E.c.v : 0, v = signal(s, sc, linked, was);
  if (v !== null) { known = true; playing = !!v; }   /* until the game has answered once, a card kept from last time stays down */
  if (v) {
    away = playAt = 0;
    if (was) { if (E.c.v === -1 && v !== -1) { E.c.v = v; key = ''; keep(); } }
    else if (fresh && ++hits >= 2) { hits = 0; begin(s, v); }
  } else if (v === 0) {
    hits = 0;
    if (!inPlay(s)) playAt = 0; else if (!playAt) playAt = now();
    const played = playAt && now() - playAt > PLAY_MS;
    if (was) { if (sc === 0 || sc === 2) { if (fresh) away++; } else away = 0;
      if (away >= 2 || played) { E.live = false; away = 0; keep(); } }
    if (E && !E.live && (played || sc === 2)) { E.past = true; if (E.chip) { E.chip = false; keep(); }
      if (!E.closed && !E.open && !padUp && (E.saved || !inked())) close(); }
  }
  return view();
}

/* ---- kept on this device ---- */
function keep() { LS.set('end', E ? JSON.stringify({c: Object.assign({}, E.c, {s: KDCard.short(E.c.s)}), saved: E.saved, closed: E.closed, live: E.live}) : 'null'); }
function queue() { try { const q = JSON.parse(LS.get('cards', '[]')); return Array.isArray(q) ? q.filter(x => x && x.ts && typeof x.j === 'string') : []; } catch (e) { return []; } }
function toApp(ts, j) { try { return !!(HAS_NATIVE && Native.cardSave && Native.cardSave(ts, j)); } catch (e) { return false; } }
/* 1 the app has it, 2 it waits here for the next start, 0 it's nowhere */
function store(ts, j) {
  const q = queue().filter(x => x.ts !== ts);
  if (toApp(ts, j)) { LS.set('cards', JSON.stringify(q)); return 1; }
  q.push({ts, j}); const txt = JSON.stringify(q.slice(-20)); LS.set('cards', txt); return LS.get('cards', '') === txt ? 2 : 0;
}
function start() {
  KDCard.style(); const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
  const app = $('app'), e = document.createElement('div'), m = document.createElement('div'), p = document.createElement('div');
  e.id = 'endc'; e.innerHTML = '<div id="endin"><div id="endcard"></div><div id="endmsg"></div></div>'; app.appendChild(e);
  m.id = 'endmini'; m.setAttribute('role', 'button'); m.setAttribute('aria-label', 'THE WHOLE CARD'); m.addEventListener('pointerup', e2 => { if (!dead[e2.pointerId]) full(); }); app.appendChild(m);
  p.id = 'pad'; p.innerHTML = '<div id="padbox"><i></i><canvas></canvas><div id="padx"></div><div id="padhint"></div></div><div id="padbtn"></div>'; document.body.appendChild(p);
  writing($('padbox').querySelector('canvas'));
  try { const k = JSON.parse(LS.get('end', 'null')); if (k && k.c && Array.isArray(k.c.s) && !(k.saved && k.closed && !k.live)) E = {c: k.c, saved: !!k.saved, closed: !!k.closed, live: !!k.live, open: false, past: false, chip: false, msg: ''}; } catch (x) {}
  const q = queue(); if (q.length) LS.set('cards', JSON.stringify(q.filter(x => !toApp(x.ts, x.j))));
  if (HAS_NATIVE && Native.panelFull) try { Native.panelFull(false); } catch (x) {}   /* a page just loaded has no pad up */
}

/* ---- presses ----
   The second tap of a double tap would land on whatever took the first one's button's place (the pad, the card, the box): for 250 ms after
   each swap a press does nothing, its lift and its click too. While one finger writes, any other is a resting palm. A button acts as the
   finger lifts on it, not on the click: Chromium sends no click for a tap right after a stroke. A click with no press before it (TalkBack)
   acts too. */
function guard(e) { lastPointer = now(); downs[e.pointerId] = 1; delete dead[e.pointerId]; if (now() - swapAt < 250 || pen) { dead[e.pointerId] = 1; e.stopPropagation(); e.preventDefault(); } }
function gone(e) { lastPointer = now(); delete downs[e.pointerId]; if (dead[e.pointerId]) spent = now() + 350; }
addEventListener('pointerdown', guard, true);
addEventListener('pointerup', gone, true); addEventListener('pointercancel', gone, true);
addEventListener('click', e => { if (now() < spent || now() - swapAt < 250) { e.stopPropagation(); e.preventDefault(); } }, true);
let held = null;
const chipAt = e => { const c = document.elementFromPoint(e.clientX, e.clientY); return c && c.closest ? c.closest('.echip') : null; };
const DO = {sign: () => padOpen(), save: () => save(), close: () => close(), clear: () => clear(), back: () => padClose()};
addEventListener('pointerdown', e => { if (held) return; const c = chipAt(e); if (c) held = {id: e.pointerId, k: c.dataset.do}; });
addEventListener('pointerup', e => { const h = held; if (!h || h.id !== e.pointerId) return; held = null; if (dead[h.id]) return; const c = chipAt(e); if (c && c.dataset.do === h.k) { DO[h.k](); spent = now() + 350; } });
addEventListener('pointercancel', e => { if (held && held.id === e.pointerId) held = null; });
addEventListener('click', e => { if (now() - lastPointer < 700 || !e.target.closest) return; const c = e.target.closest('.echip'); if (c) DO[c.dataset.do](); else if (e.target.closest('#sigbox')) padOpen(); else if (e.target.closest('#endmini')) full(); });
function chip(label, act, go, off) { return '<span class="echip' + (go ? ' go' : '') + (off ? ' off' : '') + '" role="button" aria-label="' + label + '" data-do="' + act + '">' + t(label, go ? 'y' : 'w') + '</span>'; }

/* ---- the big field: the whole screen this page is on ---- */
function padOpen() { if (!E || padUp) return; padUp = true; pen = null; swapAt = now(); E.msg = ''; D.classList.add('pad'); if (HAS_NATIVE && Native.panelFull) try { Native.panelFull(true); } catch (e) {} padDraw(); }
function padClose() { if (!padUp) return; padUp = false; pen = null; swapAt = now(); D.classList.remove('pad'); if (HAS_NATIVE && Native.panelFull) try { Native.panelFull(false); } catch (e) {} drawn = ''; keep(); if (shown) sig(); }
G.onPadShut = padClose;   /* the app: BACK or PAUSE MENU with the field up, one step a press */
function padDraw() {
  const c = $('padbox').querySelector('canvas'), g = KDCard.size(c); KDCard.draw(g, E.c.s, 0, 0, Math.min(c.width, c.height), 4 * (devicePixelRatio || 1));
  set($('padx'), t('X', 'g'));
  set($('padhint'), inked() ? '' : '<div>' + T('SIGN YOUR CARD', 'y') + '</div><div>' + t('WRITE ANYWHERE IN THE BOX', 'g') + '</div>');
  set($('padbtn'), chip('CLEAR', 'clear', false, !inked()) + chip('BACK', 'back') + chip('SAVE', 'save', true, !inked() || E.saved));
}
function writing(c) {
  const at = e => { const r = c.getBoundingClientRect(), u = Math.min(r.width, r.height); return [Math.max(0, Math.min(r.width, e.clientX - r.left)) / u, Math.max(0, Math.min(r.height, e.clientY - r.top)) / u]; };
  c.addEventListener('pointerdown', e => { if (pen || !padUp || !E) return; e.preventDefault();
    for (const id in downs) if (+id !== e.pointerId) dead[id] = 1;   /* a palm already down: its lift presses nothing */
    try { c.setPointerCapture(e.pointerId); } catch (x) {}
    pen = {id: e.pointerId, st: [at(e)]}; E.c.s.push(pen.st); E.saved = false; E.c.date = ''; padDraw(); });
  c.addEventListener('pointermove', e => { if (!pen || e.pointerId !== pen.id) return; e.preventDefault(); const l = e.getCoalescedEvents ? e.getCoalescedEvents() : []; (l.length ? l : [e]).forEach(q => pen.st.push(at(q))); padDraw(); });
  const up = e => { if (pen && e.pointerId === pen.id) { pen = null; keep(); } };
  c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
}
function clear() { if (!E) return; E.c.s = []; E.c.date = ''; E.saved = false; E.msg = ''; drawn = ''; keep(); if (padUp) padDraw(); if (shown) sig(); }
/* SAVE: signed again is the same card (its time stays), not a second one */
function save() {
  if (!E || E.saved || !inked()) return;
  const d = new Date(), c = E.c, ts = c.ts || d.getTime(), date = KDCard.stamp(d), r = store(ts, JSON.stringify(Object.assign({}, c, {ts, date, s: KDCard.short(c.s)})));
  if (r) { c.ts = ts; c.date = date; E.saved = true; }
  E.msg = r === 1 ? 'SAVED. IT IS UNDER SIGNED CARDS IN THE MENU.' : r ? 'SAVED HERE. THE MENU HAS IT AFTER THE NEXT START.' : 'COULD NOT SAVE IT. TRY AGAIN.';
  drawn = ''; keep();
  if (r && PANEL && railIsOpen) compactSet(true);   /* before the field goes: straight to the box */
  padClose(); swapAt = now(); if (shown) sig();
}

/* ---- the card on the page ---- */
function view() {
  const on = !!E && !E.closed && (E.open || known && (E.live || padUp || inked() || !E.past));
  if (on !== shown) {
    shown = on; swapAt = now(); $('app').classList.toggle('theend', on);
    if (on) { closePop(); if ($('set').className) closeSet(); if (PANEL && playing && !E.saved) railOpen(true); }
    else { if (padUp) padClose(); if (compact) compactSet(false); key = ''; set($('endcard'), ''); }
  }
  if (!on) return false;
  const k = [E.c.at, E.c.v, E.c.t, E.c.all, E.c.dev, kitUrl('title'), kitUrl('card/0')].join('|');
  if (k !== key) { key = k; drawn = ''; $('endcard').__h = null; set($('endcard'), KDCard.html(E.c, T, 'link')); }
  sig(); return true;
}
function sig() {
  const r = document.querySelector('#endcard .kdsig'); if (!r || !E) return;
  if (!r.firstChild) {
    r.innerHTML = '<div class="kdbox" id="sigbox" role="button" aria-label="TAP TO SIGN"><canvas></canvas><div id="sighint"></div></div><div class="kdside"><div id="sigts"></div><div id="sigbtn"></div></div>';
    const b = $('sigbox'); let id = null;
    b.addEventListener('pointerdown', e => { id = e.pointerId; try { b.setPointerCapture(id); } catch (x) {} });
    b.addEventListener('pointerup', e => { if (e.pointerId !== id) return; id = null; padOpen(); spent = now() + 350; });   /* as the finger lifts, a stroke begun on it too */
    b.addEventListener('pointercancel', () => { id = null; });
  }
  const s = E.saved, d = E.c.date || KDCard.stamp(new Date()); r.classList.toggle('done', s);
  set($('sigts'), d.split(' ').map(x => '<div>' + t(x, s ? 'n' : 'w') + '</div>').join(''));   /* the date and the time tick until SAVE */
  set($('sigbtn'), (s ? chip('SIGN AGAIN', 'sign') : inked() ? chip('SAVE', 'save', true) : chip('SIGN', 'sign', true)) + chip('CLOSE', 'close'));
  set($('sighint'), inked() ? '' : t('TAP TO SIGN', 'c'));
  set($('endmsg'), E.msg ? t(E.msg, s ? 'n' : 'r') : t('THANK YOU FOR PLAYING', 'g'));
  const c = $('sigbox').firstChild, k = [E.c.s.length, inked() ? E.c.s[E.c.s.length - 1].length : 0, c.clientWidth, c.clientHeight, devicePixelRatio].join(' ');
  if (k !== drawn) { drawn = k; const g = KDCard.size(c); KDCard.fit(g, E.c.s, c.width, c.height, KDCard.pen(c)); }
}
/* CLOSE holds until the ending is over (E stays, closed); a signed card of an ending that's over is the app's now */
function close() {
  padClose(); if (E) { E.closed = true; E.open = false; E.chip = !E.saved && !E.past; if (E.saved && !E.live) E = null; keep(); }
  swapAt = now(); view(); last = {}; if (PANEL && railIsOpen) railOpen(false); else render();
}
function reopen() { if (!E) return; E.closed = false; E.open = true; E.chip = false; E.msg = ''; keep(); view(); }
/* the box: at the right edge, 4:3, 30% of the height and at most a third of the width: the time, the date, the signature */
function geom() { const ch = Math.min(Math.round(innerHeight * .3), Math.round(innerWidth / 3 * 3 / 4)), cw = Math.round(ch * 4 / 3); D.style.setProperty('--cw', cw + 'px'); D.style.setProperty('--ch', ch + 'px'); return [cw, ch]; }
function compactSet(on) { if (compact === !!on) return; compact = !!on; swapAt = now(); D.classList.toggle('compact', compact); G.fit(); }
function full() { if (compact) compactSet(false); view(); }
function mini() {
  const [cw, ch] = geom(), u = parseFloat(D.style.fontSize) || 1, tm = KDCard.clock(E.c.t), dt = (E.c.date || '').slice(0, 10);
  const z = (s, share, top) => Math.max(1, Math.min(top, Math.floor(cw * .88 / (s.length * 7 * u)), Math.floor(ch * share / (8 * u))));
  set($('endmini'), '<div style="zoom:' + z(tm, .3, 6) + '">' + t(tm, 'w') + '</div><div style="zoom:' + z(dt, .14, 3) + '">' + t(dt, 'n') + '</div><canvas></canvas>');
  const c = $('endmini').querySelector('canvas'), g = KDCard.size(c); KDCard.fit(g, E.c.s, c.width, c.height, Math.max(3, c.height / 14));   /* a thick pen: the box is small */
}
/* the page's fit(): the sizes, and how wide the panel is now for the app (0: the page's own) */
function fitted() { if (!E) { if (!compact) return 0; } const w = geom()[0]; drawn = ''; if (compact && E) mini(); if (padUp && E) padDraw(); return compact ? w : 0; }
/* the panel shuts or opens (railOpen): shut with the field up, both go at once; the box closes the card; opened again while its ending still runs, a closed card is back */
function rail(on) {
  if (!on) { if (padUp) { padClose(); D.classList.add('nowait'); setTimeout(() => D.classList.remove('nowait'), 60); } if (compact) { compactSet(false); if (E && !E.closed) { E.closed = true; E.open = false; keep(); view(); } } }
  else if (E && E.live && E.closed) reopen();
}
/* a stroke ends when the page changes size under it: its points would jump */
addEventListener('resize', () => { if (pen) { pen = null; keep(); } });
addEventListener('pagehide', () => { if (E) keep(); });

/* LAST ENDING: on the quiet screen after a card was closed unsigned, until the game is played again; then in SETTINGS */
const waits = () => !!E && E.closed && !E.saved;
G.KDEnd = {start, tick, fitted, rail, reopen, close, shown: () => shown, pad: () => padUp,
  quiet: () => waits() && E.chip ? '<div class="pan btn nar" style="width:90rem" id="lastend" onclick="KDEnd.reopen()">' + T('LAST ENDING', 'y', 1) + '</div>' : '',
  row: () => waits() ? '<div class="opt">' + T('LAST ENDING', 'c', 1) + T('NOT SIGNED YET', 'g', 1) + '<span class="sp"></span><span class="chip" onclick="closeSet();KDEnd.reopen()">' + T('SHOW IT', 'w', 1) + '</span></div>' : '',
  state: () => E && {live: E.live, saved: E.saved, closed: E.closed, open: E.open, past: E.past, chip: E.chip, compact, pad: padUp, card: E.c}};
/* playtest codes: the card with what's in memory now, as if the last fight had been won */
G.endView = () => { E = {c: make(S(), 19, 1), saved: false, closed: false, open: true, live: false, past: true, chip: false, msg: ''}; key = ''; if (PANEL) railOpen(true); view(); };
})(window);
