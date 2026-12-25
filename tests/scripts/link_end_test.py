#!/usr/bin/env python3
"""THE END's card and its signing on Link's page (0.14: ending.js, endcard.js; Dual Playbook 05 "End report", "Tap to sign", "Single screen: the
end card shrinks after it's signed"), with real touches at each device's real size, on the user's slot 1 with the ending's scenes poked in: in the
order the game played all three endings in the driver (RAM-MAP "Scenes"), and with the room or the title in between, which it must stand too.
  python3 link_end_test.py [device ...]   (link_kit.py's DEVICES; "rules" for the endings and what's kept; all by default)
Pictures only with KD_SHOTS=folder (made-up pictures, but the player's names: keep them out of anything shared)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs, OUT = Checks(), [], os.environ.get('KD_SHOTS')
# the ink's bounds on a canvas, page pixels: x, y, w, h, and the canvas
INK = """s=>{const c=document.querySelector(s),g=c.getContext('2d'),d=g.getImageData(0,0,c.width,c.height).data;let a=1e9,b=1e9,x=-1,y=-1;
for(let j=0;j<c.height;j++)for(let i=0;i<c.width;i++)if(d[(j*c.width+i)*4+3]>80){a=Math.min(a,i);x=Math.max(x,i);b=Math.min(b,j);y=Math.max(y,j)}
const k=c.clientWidth/c.width;return x<0?null:[a*k,b*k,(x-a+1)*k,(y-b+1)*k,c.clientWidth,c.clientHeight]}"""
ST = """()=>{const e=KDEnd.state();return {pad:KDEnd.pad(),full:(window.__full||[]).slice(-1)[0]||false,n:e?e.card.s.length:-1,saved:!!(e&&e.saved),closed:!!(e&&e.closed),live:!!(e&&e.live),shown:KDEnd.shown(),
  compact:!!(e&&e.compact),open:PANEL?railIsOpen:true,cards:Object.keys(window.__cards||{}).length,v:e?e.card.v:null}}"""
CARD, PAD = '#sigbtn', '#padbtn'
def btn(where, act): return '%s .echip[data-do="%s"]' % (where, act)


def scene(p, R, n, a334=None, a338=None, wait=500):
    if a334 is not None: p.poke(R.A + 0x334, a334)
    if a338 is not None: p.poke(R.A + 0x338, a338)
    p.poke(R.A + 0x368, n); p.wait(wait)


def write(p):
    b = p.box('#padbox canvas'); cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2; p.touch('touchStart', [(cx - 100, cy)])
    for i in range(1, 41): p.touch('touchMove', [(cx - 100 + i * 5, cy + (22 if i % 4 < 2 else -22))])
    p.touch('touchEnd', []); p.wait(80)


def shot(p, n):
    if OUT: os.makedirs(OUT, exist_ok=True); p.pg.screenshot(path=os.path.join(OUT, n + '.png'))


def run(b, name, K, R):
    p = Link(b, R, name, K, errs, wait=1500); t = lambda n, ok, i='': check(name + ': ' + n, ok, i); panel = p.panel; st = lambda: p.E(ST)
    t('in play: no card', not st()['shown'] and st()['v'] is None, st())
    scene(p, R, 3, 20, wait=900); a = st(); t('the last movie: the card, by itself' + (', and the panel out' if panel else ''), a['shown'] and a['v'] == 19 and a['open'], a)
    if panel: p.wait(300)
    o = p.E("""()=>{const e=document.getElementById('endc'),A=e.getBoundingClientRect(),q=s=>document.querySelector(s).getBoundingClientRect(),inn=r=>r.width>0&&r.left>=A.left-.5&&r.right<=A.right+.5&&r.top>=A.top-.5&&r.bottom<=Math.min(innerHeight,A.bottom)+.5;
      return {scroll:e.scrollHeight-e.clientHeight,box:inn(q('#sigbox')),date:inn(q('#sigts')),btn:inn(q('#sigbtn')),msg:inn(q('#endmsg')),tiles:document.querySelectorAll('#endcard .kdt').length}}""")
    t('the card, its date, its box and buttons in view with no scrolling', o['scroll'] <= 1 and o['box'] and o['date'] and o['btn'] and o['msg'] and o['tiles'] == 6, o)
    c = p.clipped('#endcard', '#endc') + p.over('#endcard'); t('no word on it runs out or lies over another', not c, c[:4]); w = p.said('#endcard')
    t('its words: THE END, which ending, the three with their levels, the numbers', all(x in w for x in ('THE END', 'THE LAST FIGHT, WON', 'TIME', 'STORY', 'BOSSES', 'ITEMS', 'ROOMS', 'COMPLETE', '%')) and w.count('LV ') == 3 and 'CODES OR MODS' not in w, w)
    small = p.box('#sigbox'); shot(p, name + ' 1 card')
    p.tap('#sigbox'); a = st(); t('a tap on the box opens the field over the whole screen; nothing drawn', a['pad'] and a['full'] and a['n'] == 0, a)
    q = p.box('#padbox'); c = p.box(PAD + ' .echip'); t('the field %d x %d of %d x %d dp (%d x %d on the card), its buttons %.0f dp tall, on the screen' % (q[2], q[3], p.W, p.H, small[2], small[3], c[3]),
      q[2] > .95 * p.W and q[3] > .75 * p.H and q[2] >= 200 and q[3] >= 80 and c[3] >= min(47.9, .159 * p.H) and c[1] + c[3] <= p.H, (q, c))
    shot(p, name + ' 2 field'); p.tap(btn(PAD, 'save')); t('SAVE with nothing written does nothing', st()['pad'] and st()['cards'] == 0, st())
    write(p); k = p.E(INK, '#padbox canvas'); t('the ink under the finger (%d x %d dp for 200 x 44)' % (k[2], k[3]), abs(k[2] - 204) < 8 and abs(k[3] - 48) < 8 and abs(k[0] + k[2] / 2 - k[4] / 2) < 4, k); shot(p, name + ' 3 ink')
    # a palm: another touch while the finger writes neither draws nor presses CLEAR, nor does it on lifting
    x, y = p.mid(btn(PAD, 'clear')); f = (q[0] + 60, q[1] + 40, 0); palm = (x, y, 1)
    p.touch('touchStart', [f]); p.touch('touchStart', [f, palm]); p.touch('touchMove', [(f[0] + 30, f[1] + 20, 0), palm]); p.touch('touchEnd', [f]); p.touch('touchEnd', []); p.wait(120)
    t('a palm on CLEAR while writing does nothing', st()['n'] == 2 and st()['pad'], st())
    p.touch('touchStart', [palm]); p.touch('touchStart', [palm, f]); p.touch('touchMove', [palm, (f[0] + 30, f[1] + 20, 0)]); p.touch('touchEnd', [palm]); p.touch('touchEnd', []); p.wait(120)
    t('nor one that was down first', st()['n'] == 3 and st()['pad'], st()); p.E("KDEnd.state().card.s.splice(1,2)"); p.wait(260)
    p.tap(btn(PAD, 'back')); a = st(); t('BACK: the card, the ink kept, not saved', not a['pad'] and not a['full'] and a['n'] == 1 and not a['saved'] and a['shown'], a)
    i = p.E(INK, '#sigbox canvas'); grow = 1.6 * 200 / min(q[2], q[3])   # endcard.js's fit: never past 1.6 times
    t('the same proportions on the card, filling its box or as large as it may be', abs(i[2] / i[3] / (k[2] / k[3]) - 1) < .15 and (i[2] > .7 * i[4] or i[3] > .7 * i[5] or abs(i[2] / i[4] - grow) < .06), ([round(v) for v in i], round(grow, 2))); shot(p, name + ' 4 written')
    t('the card\'s button reads SAVE', p.words(btn(CARD, 'save')) == ['SAVE'], p.words(CARD))
    x, y = p.mid('#sigbox'); p.touch('touchStart', [(x, y)]); p.touch('touchMove', [(x + 20, y)]); p.touch('touchMove', [(x + 40, y + 10)]); was = st()['pad']; p.touch('touchEnd', []); p.wait(320)
    t('a stroke begun on the box opens the field as it lifts', not was and st()['pad'] and st()['n'] == 1, (was, st()))
    p.E('onPadShut()'); p.wait(320); t('folded by the app (Back): the card, the ink kept', not st()['pad'] and st()['n'] == 1, st())
    if panel:
        p.tap('#sigbox'); p.E('railToggle()'); a = st(); t('the panel shut from the field: both gone', not a['pad'] and not a['open'], a); p.wait(400)
        p.E('railToggle()'); p.wait(500); a = st(); t('opened again: the card, the ink kept', a['open'] and a['shown'] and a['n'] == 1, a)
        p.tap(btn(CARD, 'close'), wait=600); t('CLOSE: the panel shut, and it stays shut while the credits run', not st()['shown'] and not st()['open'], st()); p.E('railToggle()'); p.wait(500)
        a = st(); t('opened again: the card is back', a['shown'] and a['open'] and a['n'] == 1, a)
    p.tap('#sigbox'); p.tap(btn(PAD, 'save'), 2); a = st(); t('twice on the field\'s SAVE: saved once, nothing closed' + (', and straight to the small box' if panel else ''), a['saved'] and a['cards'] == 1 and not a['pad'] and a['shown'] and a['compact'] == bool(panel), a); shot(p, name + ' 5 saved')
    e = p.E("(()=>{const c=JSON.parse(Native.cards())[0];return [c.u,c.s.length,c.v,c.t>0,c.p.length,/^\\d{4}-\\d\\d-\\d\\d \\d\\d:\\d\\d:\\d\\d$/.test(c.date),c.dev,c.areas.length]})()"); t('what the app gets: the strokes, the ending, the time, the party, the date, the areas', e == [1, 1, 19, True, 3, True, 0, 14], e)
    if panel:
        m = p.box('#endmini'); t('the small box: at the right edge, a third of the width at most, 4:3', abs(m[0] + m[2] - p.W) < 3 and m[2] <= p.W / 3 + 3 and abs(m[2] / m[3] - 4 / 3) < .12, m)
        z = p.clipped('#endmini', '#endmini'); mi = p.E(INK, '#endmini canvas'); t('its words inside it, and the signature', not z and mi and mi[2] > .3 * mi[4], (z, mi))
        p.tap('#endmini', 2); a = st(); t('twice on the box: the whole card, nothing on it pressed', a['shown'] and not a['compact'] and a['open'] and not a['pad'], a)
    d0 = p.said('#sigts'); p.wait(1100); t('the date and time stand still once it is signed', p.said('#sigts') == d0, d0)
    p.tap(btn(CARD, 'sign'), 2); a = st(); t('twice on SIGN AGAIN: the field, the ink not wiped', a['pad'] and a['n'] == 1 and a['saved'], a)
    write(p); p.tap(btn(PAD, 'save')); a = st(); t('signed again: the same card, not a second', a['cards'] == 1 and a['saved'] and p.E("JSON.parse(Native.cards())[0].s.length") == 2, a)
    if panel: p.tap('#endmini')
    # the page changes shape under a stroke (a layout change): the stroke ends, nothing jumps, the field still fits
    p.tap(btn(CARD, 'sign')); b_ = p.box('#padbox canvas'); p.touch('touchStart', [(b_[0] + 40, b_[1] + 40)]); p.touch('touchMove', [(b_[0] + 60, b_[1] + 50)]); p.pg.set_viewport_size({'width': p.H if p.H > 350 else p.W - 60, 'height': p.W if p.H > 350 else p.H})
    p.wait(250); p.touch('touchMove', [(b_[0] + 90, b_[1] + 50)]); p.touch('touchEnd', []); p.wait(100); a = st(); q = p.box('#padbox'); t('turned under a stroke: the stroke ends there, the field fits the new shape', a['n'] == 3 and p.E("KDEnd.state().card.s[2].length") == 2 and q[0] + q[2] <= p.E('innerWidth') and a['pad'], (a, q))
    p.pg.set_viewport_size({'width': p.W, 'height': p.H}); p.wait(200); p.E("KDEnd.state().card.s.pop()"); p.tap(btn(PAD, 'save')); a = st()
    # the room for a moment, story scene 22, the end, the title: the card stays all through
    if panel: p.tap('#endmini')
    ok = []
    for sc, x, y, z in ((1, None, None, 400), (4, 22, None, 700), (1, None, None, 400), (5, None, 1, 900), (0, None, None, 1200)): scene(p, R, sc, x, y, z); a = st(); ok.append(a['shown'] and a['saved'])
    t('it stays through the room, the last scene, the credits and the title', all(ok) and not st()['live'], (ok, st()))
    p.tap(btn(CARD, 'close'), wait=600); a = st(); t('CLOSE on the title: gone, and the quiet screen is back', not a['shown'] and a['v'] is None and p.E("document.getElementById('app').classList.contains('quiet')"), a)
    p.close()


def rules(b, K, R):
    """which ending, what is no ending, and what's kept when it isn't signed, when the app can't take it, and over a restart"""
    t = lambda n, ok, i='': check('rules: ' + n, ok, i)
    def fresh(**kw): p = Link(b, R, 'duo-bottom', K, errs, wait=1300, **kw); return p, lambda: p.E(ST)
    p, st = fresh()
    for sc, x, y, what in ((3, 6, None, 'movie 5'), (3, 19, None, 'movie 18, before the last fight'), (4, 7, None, 'story scene 7'), (5, None, 0, 'a game over')):
        scene(p, R, 1, wait=200); scene(p, R, sc, x, y, 700); t(what + ': no card', not st()['shown'] and st()['v'] is None, st())
    scene(p, R, 1, 0, 0, 300); p.poke(R.A + 0x334, 20); p.poke(R.A + 0x368, 3); p.wait(60); p.poke(R.A + 0x368, 1); p.wait(500); t('a glimpse of one poll is not an ending', st()['v'] is None or st()['v'] == 19, st()); p.close()
    p, st = fresh(); scene(p, R, 3, 18, wait=800); w = p.said('#endcard'); t('movie 17: THE DARK ENDING, without the pendant', st()['v'] == 17 and 'THE DARK ENDING' in w and 'Without the pendant' in w, w)
    scene(p, R, 5, None, 0, 700); t('and it stays through the end that follows it', st()['shown'] and st()['v'] == 17 and st()['live'], st()); p.close()
    # the endings as the game plays them (the driver, 24 Dec 2026: won, lost and without the pendant, from the room to the last screen)
    for what, v, steps in (('the last fight won', 19, ((1, 17, 0, 0), (3, 19, 0, 0), (2, 19, 0, 0), (3, 20, 0, 19), (4, 22, 0, 19), (5, 22, 1, 19))),
                           ('the last fight lost', 20, ((3, 19, 0, 0), (2, 19, 0, 0), (3, 21, 0, 20), (4, 22, 0, 20), (5, 22, 1, 20))),
                           ('without the pendant', 17, ((1, 0, 0, 0), (1, 18, 0, 0), (3, 18, 0, 17), (5, 18, 0, 17))),
                           ('movie 16, the pendant in hand: the story goes on', None, ((1, 17, 0, 0), (3, 17, 0, 0), (1, 17, 0, 0), (2, 17, 0, 0), (1, 17, 0, 0)))):
        p, st = fresh(); got = []
        for sc, n, e, want in steps: scene(p, R, sc, n, e, 620); a = st(); got.append((a['v'] if a['shown'] else 0) or 0)
        t('in the game\'s own order, %s' % what, got == [q[3] for q in steps] and st()['v'] == v, got); p.close()
    p, st = fresh(); scene(p, R, 3, 21, wait=800); w = p.said('#endcard'); t('movie 20: THE LAST FIGHT, LOST', st()['v'] == 20 and 'THE LAST FIGHT, LOST' in w, w); p.close()
    p, st = fresh(); scene(p, R, 5, None, 1, 800); t('only the end seen (a state loaded in the credits): THE STORY IS OVER', st()['v'] == -1 and 'THE STORY IS OVER' in p.said('#endcard'), p.said('#endcard')); p.close()
    p, st = fresh(extra="window.__devUsed=true;"); scene(p, R, 3, 20, wait=800); t('with codes used: CODES OR MODS USED', 'CODES OR MODS USED' in p.said('#endcard')); p.close()
    # PART BY PART on the card
    p, st = fresh(); scene(p, R, 3, 20, wait=900); p.tap('#endcard .kdt.more'); w = p.said('#endcard .kdrows'); t('COMPLETE opens the list of the monastery\'s parts', p.seen('#endcard .kdlist') and p.E("document.querySelectorAll('#endcard .kdl').length") == 14 and '/' in w, w[:80])
    c = p.clipped('#endcard .kdlist', '#endcard .kdlist') + p.over('#endcard .kdlist'); t('its words inside it, none over another', not c, c[:3]); p.tap('#endcard .kdback'); t('BACK: the tiles again', not p.seen('#endcard .kdlist') and p.seen('#endcard .kdtiles'))
    # not signed, closed in the credits: held; then LAST ENDING on the quiet screen, and in SET once the game is played
    p.tap(btn(CARD, 'close'), wait=500); t('CLOSE, not signed: gone while the ending plays on', not st()['shown'] and st()['closed'], st()); scene(p, R, 5, None, 1, 500); scene(p, R, 0, wait=900)
    t('the title: LAST ENDING on the quiet screen', p.seen('#lastend') and p.said('#lastend') == 'LAST ENDING', p.said('#app')); p.tap('#lastend'); t('a tap brings the card back', st()['shown'], st()); p.tap(btn(CARD, 'close'), wait=500)
    scene(p, R, 1, wait=7600); t('the game played again: no card and no button over it', not st()['shown'] and not p.seen('#lastend'), st()); p.E('openSet()'); p.wait(250); w = p.said('#set'); t('SETTINGS has LAST ENDING, NOT SIGNED YET', 'LAST ENDING' in w and 'NOT SIGNED YET' in w, w[:200])
    p.E("KDEnd.reopen()"); p.E('closeSet()'); p.wait(300); t('SHOW IT: the card over the game', st()['shown'], st())
    p.tap('#sigbox'); write(p); p.wait(900); t('written on in play: the field stays up', st()['pad'] and st()['shown'], st())
    # the app can't take it: it waits here, and the next start hands it over
    p.E("window.__cardFail=1"); p.tap(btn(PAD, 'save')); q = p.E("JSON.parse(localStorage.getItem('kd_cards')).length"); t('the app not taking it: kept here, and it says so', st()['saved'] and q == 1 and 'SAVED HERE' in p.said('#endmsg'), (st(), q, p.said('#endmsg')))
    p.pg.reload(); p.wait(1500); t('the next start hands it over', st()['cards'] == 1 and p.E("localStorage.getItem('kd_cards')") == '[]', (st(), p.E("localStorage.getItem('kd_cards')"))); p.close()
    # a reload in the credits: the card is back with its ink; signed, then the game played: gone by itself
    p, st = fresh(); scene(p, R, 3, 20, wait=900); p.tap('#sigbox'); write(p); p.tap(btn(PAD, 'back')); p.pg.reload(); p.wait(1300)
    t('the page made anew in play: its ink kept, not over the game until the game has answered', st()['n'] == 1, st()); scene(p, R, 5, None, 1, 900); t('and in the credits it is back', st()['shown'] and st()['n'] == 1, st())
    p.tap(btn(CARD, 'save'), wait=500); t('SAVE on the card itself', st()['saved'] and st()['cards'] == 1 and 'SIGNED CARDS IN THE MENU' in p.said('#endmsg'), p.said('#endmsg')); scene(p, R, 0, wait=700); scene(p, R, 1, wait=7600); t('the game played again: a signed card goes by itself', not st()['shown'] and st()['v'] is None, st())
    # the playtest codes' SHOW THE END CARD, in play
    p.E('endView()'); p.wait(300); t('SHOW THE END CARD: over the game, marked as made with codes', st()['shown'] and 'CODES OR MODS USED' in p.said('#endcard'), st()); p.tap(btn(CARD, 'close'), wait=400); t('and CLOSE puts it away', not st()['shown'], st()); p.close()


def main():
    which = sys.argv[1:] or ['rules'] + list(DEVICES); R = Ram('field').play(); K = make_kit([R.cam])
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-gpu'])
        for n in which: rules(b, K, R) if n == 'rules' else run(b, n, K, R)
        b.close()
    sys.exit(check.end(errs))


if __name__ == '__main__': main()
