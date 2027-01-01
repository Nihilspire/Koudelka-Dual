#!/usr/bin/env python3
"""APP TOUR on Link's page (0.14, Dual Playbook 14), with a made-up kit and real touches.
  python3 link_tour_test.py [device ...]   every step at link_kit.py's shapes: the card on the page and clear of its frame, the frame round what
      the step is about, its tab showing, buttons of 48 px, no word cut or over another, letters big enough to read, taps reaching the card only
  python3 link_tour_test.py start    starting by itself after 3 s of calm play and only then, hiding and coming back at the same step, the ending's card
  python3 link_tour_test.py through  tapped through to the end, a reload, APP TOUR in the settings (over a game menu and from a fight), SKIP
  python3 link_tour_test.py panel    on one screen; and with no disc pictures yet
  python3 link_tour_test.py words    the steps' words, to read"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
# the game's frame counter going up, as it does while the game runs
RUN = """window.__run=setInterval(()=>{const a=0xA4540,v=(parseInt(__RAM.substr(a*2,8).match(/../g).reverse().join(''),16)+6)>>>0;__poke(a,[0,8,16,24].map(i=>('0'+(v>>>i&255).toString(16)).slice(-2)).join(''))},100);0"""
STATE = "()=>_linkTour()"
SMALL = "()=>Math.min(...[...document.querySelectorAll('#tour .twd .g')].map(e=>e.getBoundingClientRect().height))"
TOUR = '#tour .tbn[aria-label="%s"]'


def faults(p, n):
    """what is wrong with step n as it stands"""
    p.E('n=>_linkTourGo(n)', n); p.wait(330); s = p.E(STATE); c = s['card']; o = []
    if not (s['on'] and s['shown'] and c): return ['step %d not shown' % n], None, s
    t = c['title']; W, H = c['size']; x, y, w, h = c['card']
    if x < -.6 or y < -.6 or x + w > W + .6 or y + h > H + .6: o.append('%s: the card runs off the page %s' % (t, [round(v) for v in (x, y, x + w, y + h, W, H)]))
    f = c['frame']
    if c['part'] and not f: o.append(t + ': no frame round ' + c['part'])
    if f and min(x + w, f[0] + f[2] + 3) - max(x, f[0] - 3) > 0 and min(y + h, f[1] + f[3] + 3) - max(y, f[1] - 3) > 0: o.append(t + ': the card lies over its frame')
    if f:   # the frame is round the part itself
        b = p.box(c['part']); a = p.box('#app')
        cut = c['pos'].startswith('at the')      # no room anywhere: the frame goes round what shows of the part past the card, most of it
        if b[0] - a[0] < f[0] - 4 and b[0] - a[0] > 3 or abs(min(W - 3, b[0] - a[0] + b[2]) - f[0] - f[2]) > 1.5 or (abs(max(3, b[1] - a[1]) - f[1]) > 1.5 if not cut else f[3] < .6 * b[3] or f[1] < b[1] - a[1] - 1.5 or f[1] + f[3] > b[1] - a[1] + b[3] + 1.5):
            o.append('%s: the frame is not round %s' % (t, c['part']))
    if len(c['buttons']) != 2: o.append(t + ': %d buttons' % len(c['buttons']))
    for l, bx, by, bw, bh in c['buttons']:
        if bw < 47.5 or bh < 47.5: o.append('%s: %s is %.0f x %.0f' % (t, l, bw, bh))
        if bx < x or by < y or bx + bw > x + w or by + bh > y + h: o.append('%s: %s runs out of the card' % (t, l))
    q = c['wordsBox']
    if q[0] < x or q[1] < y or q[0] + q[2] > x + w + .6 or q[1] + q[3] > y + h: o.append(t + ': the words run out of the card')
    z = p.clipped('#tour') + p.over('#tour')
    if z: o.append('%s: %s' % (t, z[:3]))
    m = p.E(SMALL)
    if m < 6: o.append('%s: letters %.1f px high' % (t, m))
    if s['steps'][n][2] and s['tab'] != s['steps'][n][2]: o.append('%s: on %s' % (t, s['tab']))
    return o, m, s


def shapes(b, R, kit, dev):
    p = Link(b, R, dev, kit, errs, wait=700); p.E(RUN)
    if p.panel: p.E('railToggle()'); p.wait(600)
    room = p.E('()=>{const s=S();for(let i=1;i<92;i++)if(KDStory.lives(s,i).length>2)return i;return 0}'); p.poke(R.P + 0x14C, room); p.wait(400)   # a room with monsters, for WHAT LIVES HERE
    p.E('_linkTourGo(0)'); p.wait(200); n = len(p.E(STATE)['steps']); bad, small, places = [], 99, {}
    for i in range(n):
        o, m, s = faults(p, i); bad += o
        if m: small = min(small, m); places[s['card']['pos']] = places.get(s['card']['pos'], 0) + 1
    check(dev + ': every kind of step is among them', {'MAP SIZE', 'THE VIEW', 'WHAT LIVES HERE', 'NEXT', 'NEXT BATTLE'} <= {x[0] for x in s['steps']} and ('BACK TO GAME' in [x[0] for x in s['steps']]) == bool(p.panel), [x[0] for x in s['steps']])
    check('%s: %d steps, each card whole, clear of its frame, its words readable (smallest letter %.1f px high; %s)' % (dev, n, small, ', '.join('%d %s' % (v, k) for k, v in places.items())), not bad, bad[:6])
    # taps beside the card: on another tab, the gear, the middle of the page's top; none goes through
    p.E('_linkTourGo(2)'); p.wait(300); s = p.E(STATE); c = s['card']['card']; a = p.box('#app'); sent = p.E('__sends.length'); spots, gone = [], []
    for sel in ('#bot .btn:nth-child(2)', '#bot .ff', '#gearbtn', '#main .summary', '#main .skbtn'):
        q = p.box(sel)
        if not q: gone.append(sel); continue
        x, y = q[0] + q[2] / 2, q[1] + q[3] / 2
        if a[0] + c[0] <= x <= a[0] + c[0] + c[2] and a[1] + c[1] <= y <= a[1] + c[1] + c[3]: continue
        p.tapat(x, y); p.wait(120); spots.append(sel)
    e = p.E(STATE); check(dev + ': taps beside the card do nothing (%d places)' % len(spots), not gone and len(spots) > 1 and e['i'] == 2 and e['tab'] == s['tab'] and p.E('__sends.length') == sent and not p.seen('#set.show'), (gone, spots, e['i'], e['tab']))
    p.E('_linkTourGo(-1)'); p.close()


def st(p): return p.E(STATE)
def soon(p, f):
    """whether it comes to that within three seconds: on a busy PC a page's turn can take longer than its usual half a second"""
    for _ in range(30):
        if f(): return True
        p.wait(100)
    return f()


def start(b, R, kit):
    p = Link(b, R, 'duo-bottom', kit, errs, seen=False, wait=700, store={'kd_tab': 'items'})
    p.wait(3600); check('nothing while the game stands still (paused, or its picture not coming)', not st(p)['on'])
    p.poke(0x800AE630, 1, 1); p.E(RUN); p.wait(3800); check('nor with a menu of the game open', not st(p)['on'])
    p.poke(0x800AE630, 0, 1); p.wait(1500); early = st(p)['on']; p.wait(2300); s = st(p); check('by itself after 3 s of calm play', not early and s['on'] and s['shown'] and s['i'] == 0, (early, s['on']))
    p.tap(TOUR % 'NEXT'); p.tap(TOUR % 'NEXT'); s = st(p); check('NEXT, twice: PARTY on its own tab', s['i'] == 2 and s['tab'] == 'party' and s['card']['title'] == 'PARTY', s['card'])
    p.tap(TOUR % 'BACK'); s = st(p); check('BACK: a step back', s['i'] == 1)
    p.tap(TOUR % 'NEXT'); p.poke(R.A + 0x368, 2); soon(p, lambda: not p.seen('#tour')); s = st(p); hid = s['on'] and not s['shown'] and not p.seen('#tour'); p.poke(R.A + 0x368, 1); soon(p, lambda: p.seen('#tour')); s = st(p); check('a fight hides it, and it comes back at the same step', hid and s['shown'] and s['i'] == 2, (hid, s['i']))
    p.poke(0x800AE630, 1, 1); a = soon(p, lambda: not p.seen('#tour')); p.poke(0x800AE630, 0, 1); p.poke(R.A + 0x398, 1); p.wait(700); c = not p.seen('#tour'); p.poke(R.A + 0x398, 2); e = soon(p, lambda: p.seen('#tour')); check('so does a menu, and a room loading', a and c and e, (a, c, e))
    p.poke(R.A + 0x368, 3); p.poke(R.A + 0x334, 20); p.wait(600); a = p.seen('#tour'), p.E('KDEnd.shown()'); check('the ending\'s card goes over it', a == (False, True) or a == [False, True], a)
    p.close()


def through(b, R, kit):
    p = Link(b, R, 'duo-bottom', kit, errs, seen=False, wait=700, store={'kd_tab': 'items'}); p.E(RUN)
    p.E('_linkTourGo(0)'); p.wait(250); n = len(st(p)['steps']); titles = []
    for i in range(n):
        s = st(p); titles.append(s['card']['title'] if s['card'] else None); p.tap(TOUR % ('DONE' if i == n - 1 else 'NEXT'), wait=260)
    s = st(p); check('tapped through to DONE: %d steps, all different' % n, len(set(titles)) == n and None not in titles, titles); check('the end: seen, and your own tab back', not s['on'] and s['seen'] and s['tab'] == 'items' and p.E("localStorage.getItem('kd_tab')") == 'items', (s['on'], s['seen'], s['tab']))
    p.pg.reload(); p.wait(700); p.E(RUN); p.wait(3900); check('never again by itself after a reload', not st(p)['on'])
    p.E('openSet()'); p.wait(200); p.tap('#setin .chip:has([data-t="APP TOUR"])'); s = st(p); check('SET > APP TOUR: at once, from the first step, the settings shut', s['on'] and s['shown'] and s['i'] == 0 and not p.seen('#set.show'), s['i'])
    p.tap(TOUR % 'SKIP'); check('SKIP ends it', not st(p)['on'] and st(p)['seen'])
    p.poke(0x800AE630, 1, 1); p.wait(400); p.E('KDTour.again()'); p.wait(400); check('asked for with a menu of the game open: it shows', st(p)['shown']); p.E('_linkTourGo(-1)'); p.poke(0x800AE630, 0, 1); p.wait(300)
    p.poke(R.A + 0x368, 2); p.wait(400); p.E('KDTour.again()'); p.wait(300); a = p.said('#top'), p.seen('#tour'); p.poke(R.A + 0x368, 1); p.wait(600); check('asked for in a fight: the top bar says so, and it starts after it', 'AFTER THE FIGHT' in a[0] and not a[1] and st(p)['shown'], a); p.close()


def panel(b, R, kit):
    # only with it out, and gone with it
    p = Link(b, R, 'konkr-panel', kit, errs, seen=False, wait=700); p.E(RUN); p.wait(4000); shut = st(p)['on']; p.E('railToggle()'); p.wait(3900); s = st(p); check('on one screen: only with the panel out', not shut and s['on'] and s['shown'], (shut, s['on']))
    p.tap(TOUR % 'NEXT'); p.E('railToggle()'); p.wait(500); a = st(p); p.E('railToggle()'); p.wait(900); s = st(p); check('the panel in hides it, and out again it is where it was', a['on'] and not a['shown'] and s['shown'] and s['i'] == 1, (a['shown'], s['i'])); p.close()
    # no kit yet (the pictures still being made): the steps that need them are left out, and MAP says where they come from
    p = Link(b, R, 'duo-bottom', None, errs, wait=700); p.E(RUN); p.E('_linkTourGo(0)'); p.wait(300); s = st(p); names = [x[0] for x in s['steps']]; bad = []
    for i in range(len(names)): bad += faults(p, i)[0]
    check('without the disc pictures: no steps about them, the rest whole', not {'MAP SIZE', 'THE VIEW', 'WHAT LIVES HERE'} & set(names) and not bad, (names, bad[:4])); p.close()


def main():
    R = Ram('late').play(); kit = make_kit((R.cam,)); what = sys.argv[1:] or list(DEVICES) + ['start', 'through', 'panel']
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-gpu', '--allow-file-access-from-files'])
        for w in what:
            if w in ('start', 'through', 'panel'): globals()[w](b, R, kit)
            elif w == 'words':
                p = Link(b, R, 'duo-bottom', kit, errs, wait=700)
                for t in p.E('KDTour.steps()'): print('%-16s %s' % (t[0], t[1]))
                l = [t for t in p.E('KDTour.steps()') if any(x in t[1].lower() for x in ('emulator', 'retroarch', 'ram', 'poll'))]; check('no word about how it works inside', not l, l); p.close()
            else: shapes(b, R, kit, w)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
