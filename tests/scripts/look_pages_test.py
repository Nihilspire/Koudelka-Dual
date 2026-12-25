#!/usr/bin/env python3
"""SCREEN LOOK on the menu and on Link's page (0.14: app/assets/menu/screen.js; Dual Playbook 05 "Screen look"), from Symphony of the Night
Dual's screen_look.py: the row's four steps by real taps through the overlay, off again the same to the pixel, the light with each look
against without, a line for each of the page's pixels, black corners on CRT CURVED only, a change while Link is open, and on one screen
nothing outside Link's panel. The game's own picture is tests/look.
  python3 look_pages_test.py [device ...]   (link_kit.py's DEVICES; the four screens and two panels by default). KD_SHOTS=folder keeps the pictures (the player's names: local only)."""
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import menu_mock
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs, OUT = Checks(), [], os.environ.get('KD_SHOTS')
NAMES, STEPS = ('off', 'lcd', 'crt curved', 'crt flat'), ('OFF', 'LCD GRID', 'CRT CURVED', 'CRT FLAT')
light = lambda a: (a ** 2).mean()


def pic(pg, name=None):
    b = pg.screenshot()
    if OUT and name: os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, name + '.png'), 'wb').write(b)
    return (np.array(Image.open(io.BytesIO(b)).convert('RGB')).astype(float) / 255)[:-2, :-2]   # the page is whole CSS pixels, so the last row and column can be part of one


def folded(a, off, n):
    """the light of each device row of a page pixel, against the same page without the look"""
    r = (a ** 2).mean((1, 2)) / np.maximum((off ** 2).mean((1, 2)), 1e-4); return r[:len(r) // n * n].reshape(-1, n).mean(0)


def menu(b, dev):
    w, h, d, _ = DEVICES[dev]; M = menu_mock.Menu(b, menu_mock.state(opts={'scene': False}, kit=menu_mock.kit(menu_mock.kit_dir())), (w, h, d), errs); pg = M.pg; t = lambda n, ok, i='': check('%s menu: %s' % (dev, n), ok, i)
    n = round(float(M.E("parseFloat(getComputedStyle(document.documentElement).fontSize)")) * d); shots = []
    M.go('s-settings', 's-picture'); print('     %s: a page pixel is %d device pixels' % (dev, n))
    for i, v in enumerate((0, 1, 2, 3, 0)):
        t('SCREEN LOOK: ' + STEPS[v], M.label('look') == 'SCREEN LOOK: ' + STEPS[v], M.label('look')); pic(pg, '%s picture %s' % (dev, NAMES[v]))
        # the row's own words differ from step to step, so the light is compared on the launcher
        M.E('openLauncher()'); M.wait(120); M.E("document.activeElement&&document.activeElement.blur()"); M.wait(120); shots.append(pic(pg, '%s launcher %s' % (dev, NAMES[v]))); M.go('s-settings', 's-picture')
        if i < 4:
            q = M._q('look', "(e.scrollIntoView({block:'nearest'}),(r=>[r.left+r.width/2,r.top+r.height/2])(e.getBoundingClientRect()))"); M.E('__calls.length=0'); pg.touchscreen.tap(*q); M.wait(200)
            t('a tap through it reaches the row', ['setInt', 'screen', (v + 1) % 4] in M.calls(), M.calls())
    t('off again is off to the pixel', shots[0].shape == shots[4].shape and (shots[0] == shots[4]).all())
    for v in (1, 2, 3):
        a = shots[v]; H = a.shape[0]; mid = slice(H // 4, 3 * H // 4); r = light(a[mid]) / light(shots[0][mid]); t('%s: the light %.2f' % (NAMES[v], r), .8 <= r <= 1.15)
        if n >= 3:   # at 2 the two halves of a line are as bright as each other: only the colours are left (Playbook 05: it fades out below 3)
            f = folded(a[mid], shots[0][mid], n); want = .88; t('%s: a line for each of the page\'s pixels' % NAMES[v], f.min() < want * f.max(), ' '.join('%.2f' % x for x in f))
        k = a[:3, :3].max(); t('%s: the corner %s' % (NAMES[v], 'black' if v == 2 else 'not cut'), k < .02 if v == 2 else (k > .02 or shots[0][:3, :3].max() < .06), '%.3f (off %.3f)' % (k, shots[0][:3, :3].max()))
    M.close()


FREEZE = "for(let i=1;i<9999;i++){clearInterval(i);clearTimeout(i)}Date.now=()=>1766600000000;performance.now=()=>1e6"


def link(b, dev, K, R):
    L = {}; panel = DEVICES[dev][3]; t = lambda n, ok, i='': check('%s Link: %s' % (dev, n), ok, i)
    for v in (0, 1, 2, 3):
        p = Link(b, R, dev, K, errs, wait=900, extra='window.__look=%d;' % v); p.E("setTab('map')"); p.wait(500); p.E(FREEZE)
        if panel: p.E('railOpen(true)'); p.wait(500)
        p.wait(150); L[v] = pic(p.pg, '%s link %s' % (dev, NAMES[v]))
        if v == 0: t('off: nothing laid over the page', p.E("document.querySelectorAll('.look').length") == 0)
        if v == 3: p.E('lookIs(0)'); p.wait(150); x = np.abs(pic(p.pg) - L[0]).max(-1).astype(bool).mean(); t('turned off while open: as off from the start', x < .001, x); p.E('lookIs(1)'); p.wait(150); x = np.abs(pic(p.pg) - L[1]).max(-1).astype(bool).mean(); t('and another one: as that one from the start', x < .001, x)
        if v == 2: q = p.box('#gearbtn span'); p.tapat(q[0] + q[2] / 2, q[1] + q[3] / 2); p.wait(200); t('a tap through it reaches the page', p.E("document.getElementById('set').className") == 'show', p.E("document.getElementById('set').className"))
        a = p.box('#app'); p.close()
    x0 = max(0, int(a[0] * p.d) + 4)
    for v in (1, 2, 3):
        r = light(L[v][:, x0:]) / light(L[0][:, x0:]); t('%s: the light %.2f' % (NAMES[v], r), .75 <= r <= 1.15)
        if panel: c = (L[v] != L[0]).any(-1)[:, :x0 - round(48 * p.d) - 8]; t('%s leaves the game\'s side alone' % NAMES[v], c.shape[1] > 20 and not c.any(), (c.shape, np.argwhere(c)[:3].tolist()))


if __name__ == '__main__':
    R = Ram('field').play(); K = make_kit([R.cam])
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for dev in sys.argv[1:] or ('duo-top', 'duo-bottom', 'thor-bottom', 'portrait', 'konkr-panel', 'duo-panel'): menu(b, dev); link(b, dev, K, R)
        b.close()
    sys.exit(check.end(errs))
