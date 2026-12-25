/* APP TOUR on Link's page (0.14, Dual Playbook 14; the launcher's is in the menu page). One step at a time: a gold frame round the part the step is
   about, the rest dimmed, and a card that says what it is and what a tap on it does, never over its own frame.
   - It starts by itself once, after 3 s of calm play: walking about, the game running, nothing of Link's open, and on one screen only with the
     panel out. SET > APP TOUR shows it again, with a menu of the game open or the game paused too.
   - A battle, a menu, a movie, a popup, the ending's card or the panel going in hides it; it comes back at the same step.
   - A step shows its own tab; the player's comes back at the end, and none the tour showed is kept.
   - Taps reach only the card's two buttons. DONE or SKIP marks it seen (kd_tour).
   The steps are made from what the game and the kit have now, not from what was drawn last. Hooks for tests: _linkTour(), _linkTourGo(n) (-1 shuts
   it unseen), _linkTourReset(). Uses the page's globals (T, LS, CFG, PANEL, railIsOpen, tab, last, render, inPlay, u32, ROOT, ...). */
(function (G) {
'use strict';
const CSS = `
#tour{position:absolute;inset:0;z-index:12;display:none;overflow:hidden;touch-action:none}
#tour.on{display:block}
#tour .tdim{position:absolute;inset:0;background:rgba(0,0,0,.62)}
#tour .tfr{position:absolute;border:2px solid #ffd23c;box-shadow:0 0 0 9999px rgba(0,0,0,.62);pointer-events:none}
#tour .tcard{position:absolute;display:flex;flex-direction:column;gap:4rem;padding:6rem 8rem;border:1rem solid #edce87;box-shadow:0 0 0 1rem #000,0 0 6rem #000;background:linear-gradient(115deg,#2e2a1c,#15140f 55%,#241f15)}
#tour .thd{display:flex;align-items:center;min-height:10rem;gap:4rem}
#tour .twd{display:flex;flex-wrap:wrap;gap:2rem 6rem;align-items:flex-start}
#tour .tbtns{display:flex;justify-content:space-between;gap:6rem;margin-top:2rem}
#tour .tbn{display:flex;align-items:center;justify-content:center;min-width:max(44rem,48px);min-height:max(18rem,48px);padding:0 6rem;border:1rem solid #967a49;background:linear-gradient(115deg,#292619,#141410 55%,#211d14);cursor:pointer}
#tour .tbn.go{border-color:#edce87;background:linear-gradient(#63301e,#32140f)}
#tour .tbn:active{background:#523521}
`;
const CALM_MS = 3000, now = () => performance.now(), $ = id => document.getElementById(id);
let on = false, step = '', at = 0, list = [], tabWas = null, asked = false, hand = false, calm = 0, frames = null, ran = -1e9, shown = false, drawn = '', info = null, railAt = -1e9;

const seen = () => LS.get('tour', '') === '1';
/* [title, words, what it frames (a selector), the tab it's on] */
function steps(s) {
  const id = roomId(s), M = kitMap(), R = M && id != null && M.rooms[id], plan = !!(R && R.plan && kitUrl('room/' + id)), l = [];
  l.push(['KOUDELKA LINK', 'This is Link. It reads the running game and shows what you would have to look up in its menus, and more. It changes nothing in the game.', null, null]);
  l.push(['THE TABS', 'Tap one of these to choose what Link shows.', '#bot', null]);
  l.push(['PARTY', 'Who is with you: their health and magic, the way to the next level, and the weapon in hand with the uses it has left. Tap a card for the rest.', '#main .summary', 'party']);
  l.push(['SKILLS', 'Tap here for how good each of them is with every weapon and spell. The line under a skill fills as they use it, up to its next level. The PARTY tab brings you back.', '#main .skbtn', 'party']);
  l.push(['ITEMS', 'Everything in the bag. Tap an item to read what the game says about it.', '#main .it', 'items']);
  l.push(['MAP', plan ? 'The room you are in, with you as the blue arrow. A red square is a door that is shut, a diamond is an item still here, and the green ring is where you can save.'
    : 'The room you are in, with you as the blue arrow. The rooms\' maps come with the disc pictures, which the menu makes from your disc.', '#main .mapbox', 'map']);
  if (plan) l.push(['MAP SIZE', 'Tap this for a closer look. Closer in, the map follows you, and you can drag it to look round.', '#main .ztag', 'map']);
  if (plan && CFG.camview && camNow(s)) l.push(['THE VIEW', 'What the game\'s camera sees. Tap it to swap it with the map.', '#main .thumb', 'map']);
  if (plan && CFG.lives && KDStory.lives(s, id).length) l.push(['WHAT LIVES HERE', 'What can attack you in this room. Tap it for their pictures and what they may leave behind.', '#main .foetab', 'map']);
  if (CFG.next) l.push(['NEXT', 'Where the story goes from here. The door that leads there has a ring on the map. Tap here when you want the hint itself.', '#main .next', 'map']);
  l.push(['STORY', (CFG.next ? 'The hint again, and what you can still go back for. ' : '') + 'PROGRESS counts the story, the bosses, the items and the rooms.' + (M ? ' Tap it to see each part of the monastery.' : ''), '#main .prog', 'story']);
  if (CFG.nextbat) l.push(['NEXT BATTLE', 'How far you can still walk before the next fight. It only runs down while you walk.', '#loc', null]);
  l.push(['IN A FIGHT', 'Link changes over by itself: the enemies with their health and weak points, where everyone stands, and whose turn is next.', null, null]);
  l.push(['FF', 'Fast forward, on and off.', '#bot .ff', null]);
  if (PANEL) l.push(['BACK TO GAME', 'Slides this panel away. The arrow at the edge of the screen brings it back.', '#backbtn span', null]);
  l.push(['SET', 'Four save states with their pictures, what Link shows, and PAUSE GAME. APP TOUR in there shows this again.', '#gearbtn span', null]);
  return l;
}

/* at the end of each draw. clear: a tab is showing and nothing of Link's is over it */
function tick(s, clear) {
  const t = now(), f = u32(ROOT.FRAMES); if (f !== frames) { frames = f; ran = t; }
  const ok = clear && (hand || inPlay(s)) && (!PANEL || railIsOpen && t - railAt > 350);
  if (!on) {
    if (!ok || t - ran > 800) calm = 0; else if (!calm) calm = t;
    if (DUAL && !asked && !seen() && calm && t - calm > CALM_MS) begin();
    return;
  }
  if (!ok) { hide(); return; }
  draw(s);
}
function rail() { railAt = now(); }
function begin(byHand) { asked = on = true; hand = !!byHand; step = ''; at = 0; tabWas = tab; drawn = ''; show(S()); }
/* the step's tab first, then its frame: from the page's next draw */
function show(s) {
  list = steps(s); let i = step ? list.findIndex(x => x[0] === step) : at; if (i < 0) i = at; at = Math.max(0, Math.min(list.length - 1, i)); step = list[at][0];
  const want = list[at][3]; if (want && tab !== want) { tab = want; last = {}; poll(); }
  drawn = ''; render();
}
function hide() { if (!shown) return; shown = false; drawn = ''; const e = $('tour'); if (e) { e.classList.remove('on'); e.innerHTML = ''; } info = null; }
function end(mark) { if (!on) return; on = false; if (mark) LS.set('tour', '1'); hide(); if (tabWas && tab !== tabWas) { tab = tabWas; last = {}; poll(); } tabWas = null; calm = 0; render(); }
function next() { if (!on) return; if (at >= list.length - 1) { end(true); return; } at++; step = list[at][0]; show(S()); }
function back() { if (!on) return; if (at === 0) { end(true); return; } at--; step = list[at][0]; show(S()); }
/* SET > APP TOUR: at once, over a menu of the game too; from a fight, as soon as it's over, which the top bar says */
function again() { closeSet(); if (S().scene === 2) { said = 'THE TOUR STARTS AFTER THE FIGHT'; saidTill = Date.now() + 3500; } hand = true; if (on) { step = ''; at = 0; show(S()); } else begin(true); }

function draw(s) {
  list = steps(s); let i = list.findIndex(x => x[0] === step); if (i < 0) i = Math.min(at, list.length - 1); at = i; step = list[i][0];
  const [title, text, part, want] = list[i]; if (want && tab !== want) { tab = want; last = {}; setTimeout(render, 0); return; }
  const app = $('app'); let el = $('tour'); if (!el) { el = document.createElement('div'); el.id = 'tour'; el.addEventListener('click', e => e.stopPropagation()); app.appendChild(el); }
  /* the part, clamped 3 px inside the page; frames are in the page's own box (on one screen that's the panel) */
  const o = app.getBoundingClientRect(), W = o.width, H = o.height, g = 6, pe = part ? document.querySelector(part) : null; let fr = null;
  if (pe) { const q = pe.getBoundingClientRect(), x0 = Math.max(3, q.left - o.left), y0 = Math.max(3, q.top - o.top), x1 = Math.min(W - 3, q.right - o.left), y1 = Math.min(H - 3, q.bottom - o.top);
    if (x1 > x0 + 2 && y1 > y0 + 2) fr = [x0, y0, x1 - x0, y1 - y0]; }
  const key = [step, i, list.length, W, H, fr && fr.map(Math.round).join()].join('|'); if (key === drawn) return; drawn = key; shown = true;
  const rem = parseFloat(document.documentElement.style.fontSize) || 1, btn = (label, js, cls) => '<span class="tbn' + cls + '" role="button" aria-label="' + label + '" onclick="KDTour.' + js + '()">' + T(label, cls ? 'y' : 'w') + '</span>';
  el.classList.add('on');
  const body = () => { el.innerHTML = '<div class="tdim"></div><div class="tcard" style="width:' + Math.min(W / rem - 12, 290) + 'rem"><div class="thd">' + T(title, 'y') + '<span class="sp"></span>' + T((i + 1) + '/' + list.length, 'g', 1) + '</div><div class="twd">' +
    text.split(' ').map(w => T(w, 'w')).join('') + '</div><div class="tbtns">' + btn(i ? 'BACK' : 'SKIP', 'back', '') + btn(i === list.length - 1 ? 'DONE' : 'NEXT', 'next', ' go') + '</div></div>'; return el.querySelector('.tcard'); };
  let card = body(), wd = card.querySelector('.twd'), ch = card.offsetHeight, cw = card.offsetWidth, pos = 'middle', left = (W - cw) / 2, top = (H - ch) / 2;
  if (fr) {
    /* the bigger space above or below the frame, clear of its gold line; else the other; else beside it, as narrow as that is; smaller words where it
       still doesn't fit. A part that leaves no room anywhere (the map on a small screen) keeps its frame round as much of it as shows past the card at
       the page's edge, if that's most of it; else the middle and no frame */
    const sp = [['above', 2, fr[1] - g], ['below', fr[1] + fr[3] + g, H - 2]].sort((a, b) => (b[2] - b[1]) - (a[2] - a[1]));
    let to = sp.find(q => q[2] - q[1] >= ch);
    for (const z of [.85, .72]) { if (to) break; wd.style.zoom = z; ch = card.offsetHeight; to = sp.find(q => q[2] - q[1] >= ch); }
    if (to) { pos = to[0]; top = (to[1] + to[2]) / 2 - ch / 2; left = Math.max(2, Math.min(W - 2 - cw, fr[0] + fr[2] / 2 - cw / 2)); }
    else {
      wd.style.zoom = ''; const sd = [['right', fr[0] + fr[2] + g, W - 2], ['left', 2, fr[0] - g]].sort((a, b) => (b[2] - b[1]) - (a[2] - a[1]))[0], room = Math.floor(sd[2] - sd[1]);
      if (cw > room) card.style.width = room + 'px'; ch = card.offsetHeight; cw = card.offsetWidth;
      for (const z of [.85, .72, .6]) { if (ch <= H - 4 && card.scrollWidth <= cw + 1) break; wd.style.zoom = z; ch = card.offsetHeight; }
      if (room >= 140 && ch <= H - 4 && card.scrollWidth <= cw + 1) { pos = sd[0]; left = (sd[1] + sd[2]) / 2 - cw / 2; top = Math.max(2, Math.min(H - 2 - ch, fr[1] + fr[3] / 2 - ch / 2)); }
      else {
        card = body(); wd = card.querySelector('.twd'); cw = card.offsetWidth; const low = sp[0][0] === 'below'; let cut = null;
        for (const z of [1, .85, .72]) { wd.style.zoom = z === 1 ? '' : z; ch = card.offsetHeight; const y0 = low ? fr[1] : 2 + ch + g, y1 = low ? H - 2 - ch - g : fr[1] + fr[3];
          if (y1 - y0 >= Math.max(60, fr[3] * .6)) { cut = [fr[0], y0, fr[2], y1 - y0]; break; } }
        fr = cut; if (cut) { pos = low ? 'at the foot' : 'at the top'; top = low ? H - 2 - ch : 2; left = Math.max(2, Math.min(W - 2 - cw, cut[0] + cut[2] / 2 - cw / 2)); }
        else { card = body(); wd = card.querySelector('.twd'); }
      }
    }
  }
  if (!fr) { ch = card.offsetHeight; cw = card.offsetWidth; for (const z of [.85, .72, .6]) { if (ch <= H - 4) break; wd.style.zoom = z; ch = card.offsetHeight; } pos = 'middle'; left = (W - cw) / 2; top = Math.max(2, (H - ch) / 2); }
  else { el.querySelector('.tdim').remove(); const f = document.createElement('div'); f.className = 'tfr'; f.style.cssText = 'left:' + (fr[0] - 4) + 'px;top:' + (fr[1] - 4) + 'px;width:' + (fr[2] + 8) + 'px;height:' + (fr[3] + 8) + 'px'; el.insertBefore(f, el.firstChild); }
  card.style.left = Math.round(left) + 'px'; card.style.top = Math.round(top) + 'px';
  const b4 = r => [r.left - o.left, r.top - o.top, r.width, r.height];
  info = {step: i, title, words: text, part, tab, frame: fr, card: b4(card.getBoundingClientRect()), wordsBox: b4(wd.getBoundingClientRect()), pos, size: [W, H],
    buttons: [...card.querySelectorAll('.tbn')].map(b => [b.getAttribute('aria-label')].concat(b4(b.getBoundingClientRect())))};
}

function start() { const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st); }
G.KDTour = {start, tick, next, back, again, rail, on: () => on, steps: () => steps(S())};
G._linkTour = () => ({on, shown, i: at, steps: list.map(x => [x[0], x[2], x[3]]), card: info, seen: seen(), tab, tabWas});
G._linkTourGo = n => { if (n < 0) { end(false); return; } if (!on) { asked = on = true; tabWas = tab; } list = steps(S()); at = Math.min(n, list.length - 1); step = list[at][0]; show(S()); };
G._linkTourReset = () => { try { localStorage.removeItem('kd_tour'); } catch (e) {} asked = false; calm = 0; };
})(window);
