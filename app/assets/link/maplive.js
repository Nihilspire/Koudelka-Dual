/* The moving parts of Link's MAP (0.14, Dual Playbook 06 "Map behaviour"). The page draws the room once (planView) and again only when
   something on it changes; this moves the rest over it: the leader's arrow, the line to the way out, the camera's picture, and the view.
   - Three sizes, a tap on the tag in the corner: WHOLE ROOM, NEAR, CLOSE UP (kept as kd_zoom). No pinch.
   - Closer in, the view follows the leader, but stays still while they're in the middle 40% of it.
   - A drag looks round; 4 s after the finger lifts the view goes back to the leader by itself.
   - The page hears from the game about 7 times a second: the arrow glides between two answers rather than jumping. A new room, or a jump of
     more than a quarter of the map, is no glide.
   Everything here is in the plan picture's own pixels (kit/map.json's plan: x = (X - x0) * k, y = (z0 - Z) * k). Uses the page's S-readers
   (leaderPos, roomId), kitMap, kitUrl, arrow, T, LS and shownLba. */
(function (G) {
'use strict';
const LEVELS = [['WHOLE ROOM', 1], ['NEAR', 2], ['CLOSE UP', 3.5]];
const GLIDE = 150, BACK_AFTER = 4000, BACK_MS = 600, DRAG_PX = 8, DEAD = .2, FRAME = 30;
const now = () => performance.now(), main = () => document.getElementById('main');
let lvl = Math.max(0, Math.min(LEVELS.length - 1, Math.floor(+LS.get('zoom', '0')) || 0));
let svg = null, big = false, room = null, P = null, u = 1, way = [];
let me = null, from = null, to = null, t0 = 0;     /* the arrow: as drawn, and the glide it's on ({x, y, a in degrees}) */
let view = null, drag = null, free = false, back = null, backT = 0;   /* the middle of the view; free: looking round, not following */
let raf = 0, drew = 0;

const zoom = () => big ? LEVELS[lvl][1] : 1;
/* the view's size in plan pixels, and its limits: the plan and its margin fill the box at WHOLE ROOM */
function frame() {
  const m = 12 * u, bw = P.w + 2 * m, bh = P.h + 2 * m, cw = svg.clientWidth || bw, ch = svg.clientHeight || bh, k = Math.min(cw / bw, ch / bh) * zoom();
  return {m, bw, bh, k, w: cw / k, h: ch / k};
}
const hold = (v, half, lo, hi) => hi - lo <= 2 * half ? (lo + hi) / 2 : Math.max(lo + half, Math.min(hi - half, v));
function clampView(f) { view.x = hold(view.x, f.w / 2, -f.m, P.w + f.m); view.y = hold(view.y, f.h / 2, -f.m, P.h + f.m); }

const attr = (e, k, v) => { if (e.getAttribute(k) !== v) e.setAttribute(k, v); }, seen = (e, on) => { const d = on ? '' : 'none'; if (e.style.display !== d) e.style.display = d; };
function draw() {
  drew = now();
  if (!svg || !P) return;
  const g = svg.querySelector('.me'), l = svg.querySelector('.way line');
  if (to) {
    const f = Math.min(1, (drew - t0) / GLIDE);
    me = {x: from.x + (to.x - from.x) * f, y: from.y + (to.y - from.y) * f, a: from.a + (to.a - from.a) * f};
    if (f >= 1) to = null;
  }
  if (g) { if (me) attr(g, 'transform', 'translate(' + me.x.toFixed(2) + ' ' + me.y.toFixed(2) + ') rotate(' + me.a.toFixed(1) + ')' + (zoom() === 1 ? '' : ' scale(' + (lvl === 1 ? .75 : .55) + ')')); seen(g, !!me); }
  if (l) {
    /* the line to the nearest of the ways out: from clear of the arrow to clear of the mark */
    let b = null, bd = 1e9; if (me) for (const w of way) { const d = Math.hypot(w[0] - me.x, w[1] - me.y); if (d < bd) { bd = d; b = w; } }
    if (b && bd > 26 * u) { const sx = (b[0] - me.x) / bd, sy = (b[1] - me.y) / bd;
      attr(l, 'x1', (me.x + sx * 13 * u).toFixed(2)); attr(l, 'y1', (me.y + sy * 13 * u).toFixed(2)); attr(l, 'x2', (b[0] - sx * 10 * u).toFixed(2)); attr(l, 'y2', (b[1] - sy * 10 * u).toFixed(2)); }
    seen(l, !!b && bd > 26 * u);
  }
  if (zoom() === 1) { view = null; setBox([-12 * u, -12 * u, P.w + 24 * u, P.h + 24 * u]); return; }
  const f = frame();
  if (!view) { view = me ? {x: me.x, y: me.y} : {x: P.w / 2, y: P.h / 2}; }
  if (back) {
    const q = Math.min(1, (drew - back.t) / BACK_MS), e = q * q * (3 - 2 * q), c = me ? {x: hold(me.x, f.w / 2, -f.m, P.w + f.m), y: hold(me.y, f.h / 2, -f.m, P.h + f.m)} : back;
    view.x = back.x + (c.x - back.x) * e; view.y = back.y + (c.y - back.y) * e; if (q >= 1) { back = null; free = false; }
  } else if (!free && me) {
    const dx = me.x - view.x, dy = me.y - view.y, lx = DEAD * f.w, ly = DEAD * f.h;
    if (Math.abs(dx) > lx) view.x += dx - Math.sign(dx) * lx;
    if (Math.abs(dy) > ly) view.y += dy - Math.sign(dy) * ly;
  }
  clampView(f);
  setBox([view.x - f.w / 2, view.y - f.h / 2, f.w, f.h]);
}
function setBox(b) { attr(svg, 'viewBox', b.map(n => +n.toFixed(2)).join(' ')); }
/* only while something moves, at most 30 times a second */
function run() { if (raf) return; const step = () => { raf = 0; if (!svg || !svg.isConnected) return; if (now() - drew >= FRAME) draw(); if (to || back) raf = requestAnimationFrame(step); }; raf = requestAnimationFrame(step); }

/* after each draw of the page with the MAP open. ways: the plan spots of the exits to take ([x, y]) */
function live(s, ways) {
  const el = document.querySelector('#main svg.plansvg'); if (!el) { svg = null; view = null; me = to = null; return; }
  const id = roomId(s), M = kitMap(), R = M && M.rooms[id]; if (!R || !R.plan) { svg = null; return; }
  const cam = document.querySelector('#main img.camv');
  if (cam) { const src = kitUrl('cam/' + shownLba); if (src && cam.getAttribute('src') !== src) cam.setAttribute('src', src); }   /* in place: the old picture stays until the new one is in */
  const isBig = !!el.closest('.mapbox'), newRoom = id !== room, fresh = el !== svg; if (newRoom || isBig !== big) { view = null; free = false; back = null; clearTimeout(backT); }
  svg = el; big = isBig; room = id; P = R.plan; u = Math.max(P.w, P.h) / 200; way = ways || [];
  if (fresh) { const b = el.closest('.mapbox'), z = big ? lvl : 0; if (b) b.classList.toggle('near', z > 0); el.classList.toggle('z1', z === 1); el.classList.toggle('z2', z === 2); }   /* marks stay about their own size closer in */
  const g = el.querySelector('.me'); if (g && !g.firstChild) g.innerHTML = arrow({x: 0, z: 0, f: 0}, 7 * u, u);
  const p = leaderPos(s);
  if (!p) { me = to = null; draw(); return; }
  const n = {x: (p.x - P.x0) * P.k, y: (P.z0 - p.z) * P.k, a: p.f * 360 / 4096}, idle = PANEL && !railIsOpen;
  if (!me || newRoom || idle || Math.hypot(n.x - me.x, n.y - me.y) > Math.max(P.w, P.h) / 4) { me = n; to = null; draw(); return; }
  const goal = to || me; let a = n.a; a = me.a + ((a - me.a) % 360 + 540) % 360 - 180;   /* the short way round */
  if (Math.abs(n.x - goal.x) < .01 && Math.abs(n.y - goal.y) < .01 && Math.abs(((a - goal.a) % 360 + 540) % 360 - 180) < .05) { if (fresh || !to) draw(); return; }
  from = {x: me.x, y: me.y, a: me.a}; to = {x: n.x, y: n.y, a}; t0 = now(); if (fresh) draw(); run();
}

/* ---- the tag in the corner ---- */
function tag() { return '<span class="ztag" role="button" aria-label="MAP SIZE, ' + LEVELS[lvl][0] + '" onclick="KDMapLive.next(event)">' + T(LEVELS[lvl][0], 'y', 1) + '</span>'; }
function next(e) { if (e) e.stopPropagation(); lvl = (lvl + 1) % LEVELS.length; LS.set('zoom', String(lvl)); view = null; free = false; back = null; clearTimeout(backT); render(); draw(); }

/* ---- looking round ---- (the page's #main outlives its redraws, so a drag isn't lost to one) */
function start() {
  const m = main();
  m.addEventListener('pointerdown', e => {
    if (drag || !svg || !big || zoom() === 1 || !view || !e.target.closest || !e.target.closest('.mapbox') || e.target.closest('.ztag,.foetab')) return;
    drag = {id: e.pointerId, x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, on: false};
  });
  m.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id || !svg || !view) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.on) { if (Math.hypot(dx, dy) < DRAG_PX) return; drag.on = true; drag.vx = view.x; drag.vy = view.y; free = true; back = null; clearTimeout(backT); try { m.setPointerCapture(drag.id); } catch (x) {} }   /* its click then belongs to #main: no swap */
    const f = frame(); view.x = drag.vx - dx / f.k; view.y = drag.vy - dy / f.k; clampView(f); draw();
  });
  const up = e => { if (!drag || e.pointerId !== drag.id) return; const was = drag.on; drag = null; if (was) { clearTimeout(backT); backT = setTimeout(() => { if (view) { back = {t: now(), x: view.x, y: view.y}; run(); } else free = false; }, BACK_AFTER); } };
  m.addEventListener('pointerup', up); m.addEventListener('pointercancel', up);
  addEventListener('resize', () => { if (svg) draw(); });
}
G.KDMapLive = {LEVELS, start, live, tag, next, state: () => ({level: LEVELS[lvl][0], zoom: zoom(), me, view, free, drift: !!back, gliding: !!to, box: svg && svg.getAttribute('viewBox')})};
})(window);
