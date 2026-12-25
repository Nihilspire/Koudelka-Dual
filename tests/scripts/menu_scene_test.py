#!/usr/bin/env python3
"""The launcher's backdrop (0.7, app/assets/menu/scene.js: Nemeton Monastery over the sea at night) in headless Chromium, on the real
menu page with a stand-in app (four discs, no kit, so the title is KOUDELKA in the menu's own letters: nothing from the game, and the
pictures are safe to look at and share).

    cd ~/.cache/koudelka-dual-build; export KDROOT=$PWD; python3 tests/scripts/menu_scene_test.py

At the Retroid Pocket Duo's top screen (1920 x 1080) and lower screen (1240 x 1080), the Konkr Pocket Advance (960 x 640 at 1.5), the
AYN Thor's top screen (1080 x 640 at 1.6875), 640 x 480, 413 x 360 and a 20:9 phone at 2, it checks:
  - the canvas: the body's first child, fixed at the top left behind the menu (z-index 0), not taking taps, scaled with
    image-rendering: pixelated, 224 lines: each scene pixel s = round(device height / 224) device pixels, covering the screen with
    less than one scene pixel over; the pages see-through over it, the dimmed title picture's box hidden;
  - PlayStation limits: every CLUT at most 16 colours, 5 bits a channel; every pixel of the canvas a 15-bit colour (channels
    multiples of 8, opaque) and the one the frame says; every pixel of the still layer and of whole frames (8 moments) only what
    its layer may show: its CLUT's colours, or ones blended over allowed colours by the GPU's semi-transparency as scene.js's rules
    say (B/2+F/2, B+F, B-F, B+F/4, per 5-bit channel, clamped; worked out here, not taken from the page);
  - laid out round the launcher: the boxes it uses are the menu's own (its column, measured here); the monastery right of the column,
    clear of the title, on the screen, its tower standing on the headland; the moon and its halo left of the column and the title,
    whole (nothing over it); things on the ground (the tree, crosses, headstones, railing posts) standing on it;
  - it moves (frames differ), sceneSleep() stops the timer and the tick, sceneWake() starts them, a hidden page
    (visibilitychange) stops it and showing it again starts it, unless asleep;
  - no page errors.
Then SYSTEM > MENU BACKDROP: NIGHT SCENE, a press turns it to TITLE PICTURE (the app told, the scene hidden and stopped, the title
picture's box back) and back again; a start with the setting off shows no scene; another page leaves the scene where it was; a start
while the game is up (App.menuUp() false) leaves it asleep.
Pictures in shots/scene/: <size>.png (the launcher over the scene), <size>_scene.png (the scene alone), <size>_zoom.png (its pixels
at 3x)."""
import base64, json, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
URL = 'file://' + KDROOT + '/app/assets/menu/index.html'
OUT = os.path.join('shots', 'scene'); os.makedirs(OUT, exist_ok=True)
SIZES = ((832, 468, 1920 / 832, 'duo_top'), (537, 468, 1920 / 832, 'duo_bottom'), (640, 427, 1.5, 'konkr'), (640, 379, 1.6875, 'thor_top'),
         (640, 480, 1, '640x480'), (413, 360, 1, '413x360'), (1200, 540, 2, 'phone_20x9'))
TICKS = (0, 40, 41, 137, 290, 777, 1500, 4321)
fails, npass = [], 0


def check(ok, msg):
    global npass
    if ok: npass += 1; print('PASS', msg, flush=True)
    else: fails.append(msg); print('FAIL', msg, flush=True)


def state(scene=None):
    o = {'link': True, 'layout': 0, 'showAtStart': True, 'resume': True}
    if scene is not None: o['scene'] = scene
    return {'version': '0.7', 'storage': True, 'folder': '/storage/emulated/0/Koudelka', 'running': False,
            'discs': [{'path': '/sdcard/d%d.chd' % n, 'name': 'Koudelka (Disc %d).chd' % n, 'ok': True} for n in (1, 2, 3, 4)],
            'bootDisc': 0, 'discCount': 4, 'bios': [], 'spanned': False, 'secondScreen': True, 'panel': False, 'opts': o, 'bindWait': -1,
            'binds': [], 'hotkeys': [], 'mods': [], 'card': {'exists': True, 'formatted': True, 'saves': []}, 'slots': [{'t': 0, 'img': ''}] * 4,
            'kit': {'dir': '/nowhere', 'man': ''}}


MOCK = ("window.__calls=[];window.__S=%s;window.__up=%s;window.App=new Proxy({},{get:function(t,k){return function(){var a=[].slice.call(arguments);"
        "__calls.push([k].concat(a));if(k==='state')return JSON.stringify(__S);if(k==='menuUp')return window.__up;"
        "if(k==='setBool'||k==='setInt'){__S.opts[a[0]]=a[1];return ''}return ''}}});")


# ---------------------------------------------------------------- the PlayStation's colour maths, done here
def blend(m, b, f):
    if m == 0: return tuple((x + y) >> 1 for x, y in zip(b, f))
    if m == 1: return tuple(min(31, x + y) for x, y in zip(b, f))
    if m == 2: return tuple(max(0, x - y) for x, y in zip(b, f))
    return tuple(min(31, x + (y >> 2)) for x, y in zip(b, f))


def p15(c): return c[0] | c[1] << 5 | c[2] << 10


def allowed_sets(lim):
    """Each layer's allowed colours (15-bit ints) from scene.js's CLUTs and rules, closed under its blends."""
    clut = {n: [tuple(c) for c in v] for n, v in lim['clut'].items()}
    rules, memo = lim['rules'], {}

    def get(name, stack=()):
        if name in memo: return memo[name]
        r, base = rules[name], set()
        for b in r['base']:
            if b == '@*':
                for other in rules:
                    if other != name and '@*' not in rules[other]['base'] and other not in stack: base |= get(other, stack + (name,))
            elif b.startswith('@'): base |= get(b[1:], stack + (name,))
            elif ':' in b:
                n, idx = b.split(':'); base |= {clut[n][int(i)] for i in idx.split(',')}
            else: base |= set(clut[b])
        cur = set(base)
        for _ in range(r.get('depth', 0)):
            nxt = set(cur)
            for m, n, i in r.get('blends', []): nxt |= {blend(m, c, clut[n][i]) for c in cur}
            cur = nxt
        memo[name] = cur
        return cur
    return {n: {p15(c) for c in get(n)} for n in rules}


def u16(b): return memoryview(base64.b64decode(b)).cast('H')
def u8(b): return base64.b64decode(b)


def layer_check(vals, whats, allowed, names):
    bad = {}
    for i in range(len(vals)):
        ln = names[whats[i]]
        if ln == '':
            e = bad.setdefault('(nothing drawn)', [0, []]); e[0] += 1; continue
        if vals[i] not in allowed[ln]:
            e = bad.setdefault(ln, [0, []]); e[0] += 1
            if len(e[1]) < 3: c = vals[i]; e[1].append((i, (c & 31, c >> 5 & 31, c >> 10 & 31)))
    return bad


CANVAS = """() => { var c = document.getElementById('scene'), r = c.getBoundingClientRect(), cs = getComputedStyle(c);
  return { first: document.body.firstElementChild === c, pos: cs.position, z: cs.zIndex, ir: cs.imageRendering, pe: cs.pointerEvents, disp: cs.display,
           left: r.left, top: r.top, w: r.width, h: r.height, cw: c.width, ch: c.height,
           kscene: document.documentElement.classList.contains('kscene'), kitbg: getComputedStyle(document.getElementById('kitbg')).display,
           bg: getComputedStyle(document.getElementById('s-launch')).backgroundImage }; }"""
MENUBOX = """(s) => { var d = devicePixelRatio, X = v => Math.round(v * d / s), r = document.querySelector('#s-launch .mcol').getBoundingClientRect();
  return [X(r.left), X(r.right)]; }"""
HIDE = """(h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: function () { return h; } });
  document.dispatchEvent(new Event('visibilitychange')); }"""


def open_page(br, vw, vh, dpr, st, up=True):
    pg = br.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=dpr)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.add_init_script(MOCK % (json.dumps(st), 'true' if up else 'false')); pg.add_init_script("try{localStorage['kd.menuTour']='1'}catch(e){}")   # 0.14: the app tour seen
    pg.goto(URL); pg.wait_for_timeout(700)
    return pg, errs


with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--disable-gpu', '--allow-file-access-from-files'])
    allowed = names = None
    for vw, vh, dpr, name in SIZES:
        pg, errs = open_page(br, vw, vh, dpr, state())
        if allowed is None:
            lim = pg.evaluate('KScene.limits()'); names = lim['layers']
            sizes = {n: len(v) for n, v in lim['clut'].items()}
            check(all(1 <= len(v) <= 16 for v in lim['clut'].values()), 'every CLUT 16 colours or fewer %s' % sizes)
            check(all(len(c) == 3 and all(0 <= x <= 31 and int(x) == x for x in c) for v in lim['clut'].values() for c in v), 'every CLUT colour 5 bits a channel')
            allowed = allowed_sets(lim)
            print('      allowed colours per layer:', {n: len(v) for n, v in allowed.items()})
        c = pg.evaluate(CANVAS)
        dev_h = round(vh * dpr); s = max(1, round(dev_h / 224)); k = c['w'] * dpr / c['cw']
        check(c['first'] and c['pos'] == 'fixed' and c['z'] == '0' and c['ir'] == 'pixelated' and c['pe'] == 'none' and c['disp'] == 'block',
              '%s: the canvas is the body\'s first child, fixed, z-index 0, pixelated, no taps' % name)
        check(abs(k - s) < 1e-3 and abs(c['h'] * dpr / c['ch'] - s) < 1e-3 and c['left'] == 0 and c['top'] == 0
              and 0 <= c['w'] - vw < s / dpr + 1e-6 and 0 <= c['h'] - vh < s / dpr + 1e-6,
              '%s: %d x %d scene pixels, each %g device pixels (s = round(%d / 224) = %d), covering the screen' % (name, c['cw'], c['ch'], k, dev_h, s))
        check(c['kscene'] and c['kitbg'] == 'none' and c['bg'] == 'none', '%s: the pages see-through over it, the title picture\'s box hidden' % name)
        pl = pg.evaluate('KScene._plan()'); W, H, bx = pl['W'], pl['H'], pl['box']
        print('      %s: W %d H %d s %d k %.2f; column %d-%d, title %d-%d to row %d; moon (%d, %d) r %d; tower %s; abbey %s; tree %s; %d lit windows, %d stars'
              % (name, W, H, pl['s'], pl['k'], bx['c0'], bx['c1'], bx['hx0'], bx['hx1'], bx['hy'], pl['mx'], pl['my'], pl['R'], pl['tower'], pl['abbey'], pl['tree'], pl['windows'], pl['stars']))
        mc = pg.evaluate(MENUBOX, s)
        check(abs(mc[0] - bx['c0']) <= 1 and abs(mc[1] - bx['c1']) <= 1, '%s: laid out round the menu\'s own column (%s, measured %s)' % (name, [bx['c0'], bx['c1']], mc))
        # the PlayStation's limits, pixel by pixel
        pg.evaluate('sceneSleep()')
        frames, still_done = {}, False
        for t in TICKS:
            pg.evaluate('KScene.tick(%d)' % t)
            d = pg.evaluate('KScene._dump()')
            fr, wh, rgba = u16(d['frame']), u8(d['what']), u8(d['rgba'])
            frames[t] = (base64.b64decode(d['frame']), d)
            if not still_done:
                bad = layer_check(u16(d['still']), u8(d['stillWhat']), allowed, names)
                check(not bad, '%s: the still layer: every pixel its layer\'s CLUT or a GPU blend over allowed colours %s' % (name, bad))
                still_done = True
            bad = layer_check(fr, wh, allowed, names)
            check(not bad, '%s t=%d: every pixel of the frame its layer\'s colours %s' % (name, t, bad))
            n15 = nmis = 0
            for i in range(W * H):
                r, g, b_, a = rgba[4 * i], rgba[4 * i + 1], rgba[4 * i + 2], rgba[4 * i + 3]
                if r & 7 or g & 7 or b_ & 7 or a != 255: n15 += 1
                v = fr[i]
                if r != (v & 31) << 3 or g != (v >> 5 & 31) << 3 or b_ != (v >> 10 & 31) << 3: nmis += 1
            check(n15 == 0 and nmis == 0, '%s t=%d: every canvas pixel 15-bit and opaque (%d not) and the frame\'s colour (%d not)' % (name, t, n15, nmis))
        sw = u8(frames[0][1]['stillWhat']); lid = {n: i for i, n in enumerate(names)}
        L = lambda x, y: names[sw[y * W + x]] if 0 <= x < W and 0 <= y < H else None
        # where things are
        tw = pl['tower']; ab = pl['abbey']; R, mx, my = pl['R'], pl['mx'], pl['my']
        check(tw[0] > bx['c1'] + 1 and (tw[0] > bx['hx1'] or tw[1] > bx['hy']) and tw[2] <= W and tw[1] >= 0,
              '%s: the monastery right of the column (tower %d-%d from row %d; column to %d), clear of the title (to %d, row %d), on the screen' % (name, tw[0], tw[2], tw[1], bx['c1'], bx['hx1'], bx['hy']))
        under = [L(x, pl['yc'] + 1) for x in range(tw[0], tw[2])]; base_row = [L(x, pl['yc']) for x in range(tw[0], tw[2])]
        check(set(under) == {'abbey'} and set(base_row) == {'abbey'} and all(L(x, tw[1] - 1) in ('sky', 'halo', 'star') for x in range(tw[0], tw[2])),
              '%s: the tower stands on the headland, against the sky above it (%s, %s)' % (name, set(under), set(base_row)))
        left = min(bx['c0'], bx['hx0'])
        disc = [L(x, y) for y in range(my - R + 1, my + R) for x in range(mx - R + 1, mx + R) if (x + 0.5 - mx) ** 2 + (y + 0.5 - my) ** 2 <= (R - 1) ** 2]
        ring = [L(x, y) for y in range(my - R - 6, my + R + 7) for x in range(mx - R - 6, mx + R + 7) if R + 1 < ((x + 0.5 - mx) ** 2 + (y + 0.5 - my) ** 2) ** 0.5 <= R + 6]
        check(mx + R + 7 < left and my - R >= 0 and set(disc) == {'moon'} and set(ring) <= {'halo'},
              '%s: the moon (%d, %d) r %d and its halo left of the column and the title (from %d), whole, nothing over them (%s, %s)' % (name, mx, my, R, left, set(disc), set(ring)))
        gY = pl['gY']; floating = []
        for x, y, kd in pl['feet']:
            if L(x, y) != 'front' or y + 1 != gY[x]: floating.append((kd, x, y, L(x, y), gY[x]))
        kinds = sorted({f[2] for f in pl['feet']})
        # headstones too where the knoll has room (70 scene pixels or more left of the column and the title); else the big cross alone
        check(not floating and len(pl['feet']) >= 4 and ({'tree', 'cross', 'stone', 'post'} if left >= 70 else {'tree', 'cross', 'post'}) <= set(kinds),
              '%s: %d things on the ground (%s) stand on it %s' % (name, len(pl['feet']), ', '.join(kinds), floating[:4]))
        check(pl['windows'] >= 3, '%s: %d lit windows' % (name, pl['windows']))
        # moving
        a, b2, a3 = frames[40][0], frames[41][0], frames[137][0]
        moved = sum(1 for i in range(0, len(a), 2) if a[i:i + 2] != b2[i:i + 2])
        moved2 = sum(1 for i in range(0, len(a), 2) if a[i:i + 2] != a3[i:i + 2])
        check(moved > 30 and moved2 > moved, '%s: it moves: %d pixels change in one frame, %d from t=40 to t=137' % (name, moved, moved2))
        # pictures: the launcher over it, the scene alone, the scene's pixels at 3x
        pg.evaluate('KScene.tick(137)'); pg.screenshot(path=os.path.join(OUT, name + '.png'))
        pg.evaluate("document.querySelectorAll('.screen').forEach(e=>e.style.visibility='hidden')"); pg.screenshot(path=os.path.join(OUT, name + '_scene.png'))
        pg.evaluate("document.querySelectorAll('.screen').forEach(e=>e.style.visibility='')")
        Image.frombytes('RGBA', (W, H), u8(frames[137][1]['rgba'])).convert('RGB').resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(OUT, name + '_zoom.png'))
        # sleeping and waking
        t0 = pg.evaluate('KScene.tick()'); pg.wait_for_timeout(450); t1 = pg.evaluate('KScene.tick()')
        check(t0 == t1 and not pg.evaluate('KScene.running()'), '%s: asleep after sceneSleep() (tick %d -> %d)' % (name, t0, t1))
        pg.evaluate('sceneWake()'); pg.wait_for_timeout(450); t2 = pg.evaluate('KScene.tick()')
        check(t2 >= t1 + 3 and pg.evaluate('KScene.running()'), '%s: awake after sceneWake() (tick %d -> %d)' % (name, t1, t2))
        pg.evaluate(HIDE, True); t3 = pg.evaluate('KScene.tick()'); pg.wait_for_timeout(450); t4 = pg.evaluate('KScene.tick()')
        check(t3 == t4 and not pg.evaluate('KScene.running()'), '%s: stopped while the page is hidden (tick %d -> %d)' % (name, t3, t4))
        pg.evaluate(HIDE, False); pg.wait_for_timeout(450); t5 = pg.evaluate('KScene.tick()')
        check(t5 >= t4 + 3 and pg.evaluate('KScene.running()'), '%s: going again when the page shows (tick %d -> %d)' % (name, t4, t5))
        pg.evaluate('sceneSleep()'); pg.evaluate(HIDE, True); pg.evaluate(HIDE, False); t6 = pg.evaluate('KScene.tick()'); pg.wait_for_timeout(350)
        check(pg.evaluate('KScene.tick()') == t6 and not pg.evaluate('KScene.running()'), '%s: asleep stays asleep when the page shows' % name)
        over = "(()=>{var b=document.querySelector('#s-launch .body');return [b.scrollHeight-b.clientHeight,b.scrollWidth-b.clientWidth]})()"
        o1 = pg.evaluate(over); pg.evaluate("S.opts.scene=false;sceneLook();render()"); pg.wait_for_timeout(100)
        o0 = pg.evaluate(over); pg.evaluate("S.opts.scene=true;sceneLook();render()"); pg.wait_for_timeout(100)
        check(o1 == o0, '%s: the launcher laid out as it is without the scene (overflow %s, without %s)' % (name, o1, o0))
        check(not errs, '%s: no page errors %s' % (name, errs[:3]))
        pg.close()

    # ---- SYSTEM > MENU BACKDROP, another page, a start with it off, a start while the game is up
    pg, errs = open_page(br, 832, 468, 1920 / 832, state())
    label = lambda k: pg.evaluate("(k)=>{var e=document.querySelector('.screen.on [data-key=\"'+k+'\"]');return e?e.getAttribute('aria-label'):null}", k)
    def press(k): pg.evaluate("__calls.length=0"); pg.evaluate("(k)=>document.querySelector('.screen.on [data-key=\"'+k+'\"]').click()", k); pg.wait_for_timeout(250)
    box0 = pg.evaluate('JSON.stringify(KScene.box())')
    pg.evaluate("go('s-settings')"); pg.wait_for_timeout(150)
    check(pg.evaluate('JSON.stringify(KScene.box())') == box0, 'another page (SETTINGS) leaves the scene where it was')
    pg.evaluate("go('s-system')"); pg.wait_for_timeout(200)
    check(label('scene') == 'MENU BACKDROP: NIGHT SCENE' and 'TITLE PICTURE' in pg.evaluate("document.querySelector('[data-key=scene]').dataset.note"),
          'SYSTEM has MENU BACKDROP: NIGHT SCENE, its note naming the other choice')
    press('scene')
    c = pg.evaluate(CANVAS)
    check(pg.evaluate("__calls.some(c=>c[0]==='setBool'&&c[1]==='scene'&&c[2]===false)") and label('scene') == 'MENU BACKDROP: TITLE PICTURE'
          and c['disp'] == 'none' and not c['kscene'] and c['kitbg'] != 'none' and not pg.evaluate('KScene.running()'),
          'a press: TITLE PICTURE, the app told, the scene hidden and stopped, the title picture\'s box back')
    press('scene'); pg.wait_for_timeout(300); c = pg.evaluate(CANVAS)
    check(pg.evaluate("__calls.some(c=>c[0]==='setBool'&&c[1]==='scene'&&c[2]===true)") and label('scene') == 'MENU BACKDROP: NIGHT SCENE'
          and c['disp'] == 'block' and c['kscene'] and c['kitbg'] == 'none' and pg.evaluate('KScene.running()'), 'and again: NIGHT SCENE, shown and going')
    check(not errs, 'MENU BACKDROP: no page errors %s' % errs[:3])
    pg.close()
    pg, errs = open_page(br, 832, 468, 1920 / 832, state(scene=False))
    c = pg.evaluate(CANVAS)
    check(c['disp'] == 'none' and not c['kscene'] and c['kitbg'] != 'none' and not pg.evaluate('KScene.running()') and c['bg'] != 'none',
          'a start with MENU BACKDROP on TITLE PICTURE: no scene, the night gradient as before')
    check(not errs, 'start with it off: no page errors %s' % errs[:3])
    pg.close()
    pg, errs = open_page(br, 832, 468, 1920 / 832, state(), up=False)
    t0 = pg.evaluate('KScene.tick()'); pg.wait_for_timeout(400)
    check(pg.evaluate('KScene.tick()') == t0 and not pg.evaluate('KScene.running()'), 'a start while the game is up (the menu hidden): the scene asleep')
    check(not errs, 'start with the menu hidden: no page errors %s' % errs[:3])
    pg.close()
    br.close()
print('ALL PASS (%d checks)' % npass if not fails else '%d of %d FAILED' % (len(fails), len(fails) + npass))
print('pictures in', OUT, '(drawn in code under the menu\'s own letters: nothing from the game)')
sys.exit(1 if fails else 0)
