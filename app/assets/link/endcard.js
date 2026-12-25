/* THE END's card (0.14, Dual Playbook 05 "End report" and "Tap to sign"): one run, drawn the same on Link's page while the ending plays
   (ending.js) and in the menu's SIGNED CARDS. Our own words and drawing; the wordmark and the tarot cards are the kit's, made on the
   device from the player's disc.
   A card: {ts: when it was signed (ms, 0 not yet), date: 'YYYY-MM-DD HH:MM:SS', at: when its ending began, v: which ending (the number of
   its movie, RAM-MAP: 17 the bell tower without the pendant, 19 the last fight won, 20 the last fight lost; -1 not known), t: play time
   in seconds, p: [[character id, name, level]...], n: {story, boss, items, rooms: [got, of] or null}, all: percent or null,
   areas: [[name, rooms seen, rooms, items taken, items]...], dev: 1 with playtest codes or mods, s: strokes, u: 1}. The strokes are lists of
   [x, y], both as shares of the big field's shorter side (u: 1), so the writing keeps its proportions wherever it's shown.
   Sizes are in rem (one of the page's pixels). html(card, T, where) wants the page's own T(text, colour): 'menu' letters are 8 rem wide,
   'link' (small ones) 7. The menu's page is shorter, so its card is the compact one: no bars, smaller pictures. */
(function (G) {
'use strict';
const ENDS = {17: ['THE DARK ENDING', 'Without the pendant'], 19: ['THE LAST FIGHT, WON', 'The bell tower\'s top'], 20: ['THE LAST FIGHT, LOST', 'The bell tower\'s top']};
const TINT = ['#6a3f86', '#35618c', '#7a6a32'], INK = '#f0e0b0';
/* the part-by-part list has two columns: 11 letters a name there (the STORY tab has the whole ones) */
const BRIEF = {'CARETAKERS\' HOUSE': 'CARETAKERS', 'PATRICK\'S HOUSE': 'PATRICK\'S', 'INNER GROUNDS': 'GROUNDS'};
const CSS = `
.kdcard{--pw:56rem;flex:none;display:flex;flex-direction:column;gap:4rem;width:100%;max-width:372rem;margin:0 auto;text-align:left}
.kdhd{flex:none;display:flex;align-items:center;gap:8rem;height:36rem;overflow:hidden}
.kdhd>img{height:32rem;width:auto;max-width:96rem;object-fit:contain;filter:brightness(1.4)}
.kdhd>div{display:flex;flex-direction:column;gap:2rem;min-width:0}
.kdhd .kbig{zoom:2;height:8rem;line-height:0}
.kdmid{flex:none;height:min(128rem,calc(100vh - 140rem));display:flex;gap:6rem}
.kdparty{flex:none;display:flex;gap:4rem}
.kdp{width:var(--pw);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2rem;overflow:hidden}
.kdp>img,.kdp>b{flex:0 1 104rem;min-height:0;width:var(--pw);object-fit:contain;image-rendering:pixelated}
.kdp>b{display:flex;align-items:center;justify-content:center;border:1rem solid #967a49}
.kdp>span{flex:none;display:block;height:8rem;line-height:0}
.kdtiles{flex:1;min-width:0;display:grid;grid-template-columns:1fr;grid-auto-rows:1fr;gap:2rem}
.kdt{display:flex;flex-direction:column;justify-content:center;gap:2rem;min-width:0;min-height:0;padding:0 4rem;border:1rem solid #6b5335;background:rgba(16,11,7,.8);overflow:hidden}
.kdt .r{display:flex;align-items:center;gap:3rem;height:8rem}
.kdt i.sp,.kdl i.sp{flex:1}
.kdt u{display:block;height:5rem;border:1rem solid #3a2c1a;background:#060604}
.kdt u>s{display:block;height:100%;background:linear-gradient(#e8c88a,#8a6a2c)}
.kdt.more{border-color:#d9b877;background:linear-gradient(rgba(84,58,30,.95),rgba(40,27,14,.95));cursor:pointer}
.kdt.more:active{background:#68442a}
.kdlist{flex:1;min-width:0;display:none;flex-direction:column;gap:3rem;border:1rem solid #6b5335;background:rgba(16,11,7,.8);padding:3rem}
.kdlist .kdlh{flex:none;display:flex;align-items:center;gap:5rem}
.kdlist .kdrows{flex:1;min-height:0;overflow-y:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(176rem,1fr));gap:1rem 6rem;align-content:start}
.kdl{display:flex;align-items:center;gap:2rem;min-height:11rem;border-bottom:1rem solid rgba(107,83,53,.45)}
.kdl .n{width:38rem;text-align:right;flex:none}
.kdback{display:inline-flex;align-items:center;justify-content:center;min-width:max(38rem,48px);height:max(16rem,32px);border:1rem solid #d9b877;background:#32140f;cursor:pointer}
.kdcard.list .kdparty,.kdcard.list .kdtiles{display:none}
.kdcard.list .kdlist{display:flex}
.kdsig{flex:none;display:flex;gap:6rem;height:max(70rem,82px)}
.kdbox{flex:1;min-width:0;position:relative;border:1rem solid #4f8a4f;background:#0f0c08}
.kdbox canvas{position:absolute;inset:0;width:100%;height:100%}
.kdside{flex:none;display:flex;flex-direction:column;justify-content:center;gap:4rem}
.kdcard.m{--pw:40rem;gap:3rem}
.kdcard.m .kdhd>img{max-width:80rem}
.kdcard.m .kdmid{height:76rem}
.kdcard.m .kdt u{display:none}
.kdcard.m .kdsig{height:44rem}
.kdcard.m .kdback{min-width:44rem;height:14rem}
.kdcard.m .kdl .n{width:41rem}
.kdcard .nav:focus,.kdcard .nav.sel{outline:2rem solid #ff5938;outline-offset:0}
`;
let styled = false, open = null;
function style() { if (styled) return; styled = true; const e = document.createElement('style'); e.textContent = CSS; document.head.appendChild(e); }
const p2 = n => (n < 10 ? '0' : '') + n;
function clock(t) { return t == null ? '-' : Math.floor(t / 3600) + ':' + p2(Math.floor(t / 60) % 60) + ':' + p2(Math.floor(t) % 60); }
function stamp(d) { return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()) + ' ' + p2(d.getHours()) + ':' + p2(d.getMinutes()) + ':' + p2(d.getSeconds()); }
const kit = n => { try { return typeof G.kitUrl === 'function' ? G.kitUrl(n) : ''; } catch (e) { return ''; } };
const idOf = c => c.ts || c.at || 0;

/* the card: without its signature row's insides ('link': ending.js fills .kdsig), or whole and read-only ('menu') */
function html(c, T, where) {
  style();
  const menu = where === 'menu', lw = menu ? 8 : 7, pw = menu ? 40 : 56, t = (s, k) => menu ? T(String(s), k || 'w') : T(String(s), k || 'w', 1);
  const e = ENDS[c.v] || ['THE STORY IS OVER', ''], n = c.n || {}, logo = kit('title'), parts = Array.isArray(c.areas) && c.areas.length > 0;
  /* a button: in the menu the controller can reach it too */
  const act = (cls, key, label) => (menu ? ' class="nav ' + cls + '" tabindex="0" data-nav data-key="' + key + '"' : ' class="' + cls + '"') + ' role="button" aria-label="' + label + '" onclick="KDCard.flip(this)"';
  let h = '<div class="kdcard' + (menu ? ' m' : '') + (parts && open === idOf(c) ? ' list' : '') + '" data-id="' + (+idOf(c)) + '" data-v="' + (+c.v) + '"><div class="kdhd">' + (logo ? '<img alt="" src="' + logo + '">' : '')
    + '<div><div class="kbig">' + t('THE END', 'y') + '</div><div>' + t(e[0], c.v === 17 ? 'r' : 'n') + '</div>' + (c.dev ? '<div class="kddev">' + t('CODES OR MODS USED', 'r') + '</div>' : e[1] ? '<div>' + t(e[1], 'g') + '</div>' : '') + '</div></div>';
  /* the party: their tarot cards (or a lettered one), names as wide as the card at most */
  h += '<div class="kdmid"><div class="kdparty">' + (c.p || []).slice(0, 3).map(m => { const id = +m[0] || 0, u = kit('card/' + id), nm = String(m[1]).slice(0, 12), k = Math.min(1, pw / (nm.length * lw));
    return '<div class="kdp">' + (u ? '<img alt="" src="' + u + '">' : '<b style="background:' + (TINT[id] || TINT[0]) + '">' + t(nm.charAt(0)) + '</b>')
      + '<span style="transform:scaleX(' + k.toFixed(3) + ')">' + t(nm, 'y') + '</span><span>' + t('LV ' + (+m[2] || 0), 'w') + '</span></div>'; }).join('') + '</div>';
  const tile = (label, v, k, more) => '<div' + (more ? act('kdt more', 'cdmore', label + ' ' + v + ', PART BY PART') : ' class="kdt"') + ' data-tile="' + label + '"><div class="r">' + t(label, 'o') + '<i class="sp"></i>' + t(v, more ? 'y' : 'w') + (more ? t('>', 'r') : '') + '</div>'
    + (k == null ? '' : '<u><s style="width:' + Math.max(0, Math.min(100, Math.round(k * 100))) + '%"></s></u>') + '</div>';
  const part = (label, a) => tile(label, a ? +a[0] + '/' + +a[1] : '-', a ? a[0] / Math.max(1, a[1]) : null);
  h += '<div class="kdtiles">' + tile('TIME', clock(c.t)) + part('STORY', n.story) + part('BOSSES', n.boss) + part('ITEMS', n.items) + part('ROOMS', n.rooms)
    + tile('COMPLETE', c.all == null ? '-' : +c.all + '%', c.all == null ? null : c.all / 100, parts) + '</div>';
  h += '<div class="kdlist"><div class="kdlh"><span' + act('kdback', 'cdless', 'BACK') + '>' + t('BACK', 'y') + '</span>' + t('ROOMS SEEN, ITEMS TAKEN', 'o') + '</div><div class="kdrows">'
    + (parts ? c.areas : []).map(a => '<div class="kdl">' + t(BRIEF[a[0]] || a[0], 'w') + '<i class="sp"></i><span class="n">' + t(+a[1] + '/' + +a[2], a[1] >= a[2] ? 'n' : 'g') + '</span><span class="n">' + (a[4] ? t(+a[3] + '/' + +a[4], a[3] >= a[4] ? 'n' : 'g') : '') + '</span></div>').join('') + '</div></div></div>';
  h += '<div class="kdsig">' + (menu ? '<div class="kdbox"><canvas class="kdink"></canvas></div><div class="kdside">' + String(c.date || '').split(' ').map(x => '<div>' + t(x, 'n') + '</div>').join('') + '</div>' : '') + '</div></div>';
  return h;
}
/* COMPLETE and BACK: the tiles and the part-by-part list change places; the signature row stays where it is */
function flip(el) {
  const c = el.closest('.kdcard'), on = !c.classList.contains('list'); open = on ? +c.dataset.id : null; c.classList.toggle('list', on);
  const f = c.querySelector(on ? '.kdback' : '.more'); if (f && f.tabIndex >= 0) f.focus({preventScroll: true});
}
/* the pad on the list: true while the list is up */
function scroll(root, d) { const l = root.querySelector('.kdcard.list .kdrows'); if (!l) return false; l.scrollTop += d * l.clientHeight * .6; return true; }

/* ---- the writing ---- */
function draw(g, strokes, ox, oy, k, width) {
  g.strokeStyle = INK; g.lineWidth = width; g.lineCap = g.lineJoin = 'round';
  for (const st of strokes) { if (!st.length) continue; g.beginPath();
    st.forEach((p, i) => { if (i) g.lineTo(ox + p[0] * k, oy + p[1] * k); else g.moveTo(ox + p[0] * k, oy + p[1] * k); });
    if (st.length === 1) g.lineTo(ox + st[0][0] * k + .5, oy + st[0][1] * k);
    g.stroke(); }
}
/* as large as fits, centred, never past 1.6 times the target's width a unit, so a dot stays a dot */
function fit(g, strokes, w, h, width) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; const m = width * 2;
  for (const st of strokes) for (const p of st) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  if (x1 < x0) return;
  const k = Math.min((w - 2 * m) / Math.max(.004, x1 - x0), (h - 2 * m) / Math.max(.004, y1 - y0), (w - 2 * m) * 1.6);
  draw(g, strokes, w / 2 - (x0 + x1) / 2 * k, h / 2 - (y0 + y1) / 2 * k, k, width);
}
/* a canvas at the screen's own pixels, wiped */
function size(c) { const d = G.devicePixelRatio || 1, w = Math.max(1, Math.round(c.clientWidth * d)), h = Math.max(1, Math.round(c.clientHeight * d));
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } const g = c.getContext('2d'); g.clearRect(0, 0, w, h); return g; }
function pen(c) { return Math.max(1.5, Math.min(3, c.clientWidth / 140)) * (G.devicePixelRatio || 1); }
function ink(root, card) { const c = root.querySelector('canvas.kdink'); if (!c) return; const g = size(c); if (card && Array.isArray(card.s)) fit(g, card.s, c.width, c.height, pen(c)); }
/* the strokes to keep: four decimals are finer than a finger, and points closer than 1/500 of the field to the last one say nothing */
function short(s) { return (s || []).map(st => { const o = [];
  st.forEach((p, i) => { const q = [+(+p[0]).toFixed(4), +(+p[1]).toFixed(4)], l = o[o.length - 1]; if (!l || i === st.length - 1 || Math.hypot(q[0] - l[0], q[1] - l[1]) >= .002) o.push(q); });
  return o; }).filter(st => st.length); }

G.KDCard = {html, flip, scroll, ink, draw, fit, size, pen, short, clock, stamp, ENDS, style};
})(window);
