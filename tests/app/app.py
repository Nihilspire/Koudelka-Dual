"""tests/app (0.14): the real app on the PC. MainActivity and everything it uses runs as it is in the APK, on the PC's Java over a small phone
(fake/Phone.java), with the real libkoudelkalink.so and the test core playing the real discs; the menu's and Link's pages are the real ones, in
Chromium, talking to the app's own bridges. A test presses keys, taps the screen, plugs displays and controllers in and out, and looks at what the
app, its files and its pages did. Build first: bash tests/app/build.sh. What it can't show: Android itself, the picture on a real screen, sound,
speed. Pictures of the game are measured here, never kept."""
import atexit, json, os, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, KDROOT + '/tests/scripts')
from menu_mock import Checks, WORDS  # noqa: E402
OUT = os.environ.get('KD_APPDIR') or os.path.expanduser('~/.cache/kd-app'); APP = os.environ.get('KD_SRC') or KDROOT + '/app'
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
JAVA = '/usr/lib/jvm/java-17-openjdk-amd64/bin/java'
# the screens: the Retroid Pocket Duo's two, the AYN Thor's two, the Konkr's one, the AYANEO Pocket S's one, a 4:3 tablet; each in device pixels
SCREENS = {'duo': [(1920, 1080, 1920 / 832), (1280, 960, 2)], 'thor': [(1920, 1080, 3), (1240, 1080, 3)], 'konkr': [(960, 640, 1.5)], 'pocket-s': [(2560, 1440, 3)], 'tablet': [(1024, 768, 1)]}
PAD = {'id': 7, 'name': 'Test Pad', 'axes': {'X': [-1, 1], 'Y': [-1, 1], 'Z': [-1, 1], 'RZ': [-1, 1], 'HAT_X': [-1, 1], 'HAT_Y': [-1, 1]}}

BRIDGE = r"""(function(){if(window.__kd)return;window.__kd=1;var B='http://127.0.0.1:%d',V=%d,J=%s;
function call(i,m,a){var x=new XMLHttpRequest();x.open('POST',B+'/js/'+V+'/'+i+'/'+m,false);x.send(JSON.stringify(a,function(k,v){return v===undefined?{undefined:1}:v}));
 if(x.status!==200)throw new Error(i+'.'+m+': '+x.responseText);var r=JSON.parse(x.responseText);return r.u?undefined:r.v}
Object.keys(J).forEach(function(i){var o={};J[i].forEach(function(m){o[m]=function(){return call(i,m,[].slice.call(arguments))}});window[i]=o});
function next(){fetch(B+'/ev/'+V).then(function(r){return r.text().then(function(t){return[r.status,t]})}).then(function(q){if(q[0]!==200||q[1]==='null')return;
 JSON.parse(q[1]).forEach(function(s){try{(0,eval)(s)}catch(e){setTimeout(function(){throw e})}});next()}).catch(function(){setTimeout(next,300)})}
next()})();"""


def storage(h):
    """storage as a device has it (0.17): its own is storage/emulated/0, sdcard leads there, and nobody may list the folder above it"""
    p = h + '/storage/emulated'; os.makedirs(p + '/0', exist_ok=True)
    if not os.path.lexists(h + '/sdcard'): os.symlink('storage/emulated/0', h + '/sdcard')
    os.chmod(p, 0o311)
def gone(h):
    """a home folder taken away, with the folders nobody may list"""
    if os.path.isdir(h + '/storage'):
        os.chmod(h + '/storage', 0o755)
        for v in os.listdir(h + '/storage'): os.chmod(h + '/storage/' + v, 0o755)
    shutil.rmtree(h, True)


class Page:
    """one of the app's WebViews, open in Chromium"""
    def __init__(s, app, w):
        s.app, s.id, s.gen, s.size, s.w = app, w['id'], -1, None, w
        s.name = 'menu' if 'App' in w['js'] else 'link'
        s.pg = app.ctx.new_page(); s.cdp = app.ctx.new_cdp_session(s.pg)
        s.pg.on('pageerror', lambda e: s.bad('%s: %s' % (s.name, str(e)[:400])))
        s.pg.on('console', lambda m: s.bad('%s console: %s' % (s.name, m.text[:400])) if m.type == 'error' else None)
        s.pg.add_init_script(BRIDGE % (app.port, s.id, json.dumps(w['js'])))
        if app.seen: s.pg.add_init_script("try{localStorage['kd.menuTour']='1';localStorage['kd_tour']='1'}catch(e){}")
        s.E, s.late = s.pg.evaluate, []

    def bad(s, m): s.late.append((time.time(), m))
    def fit(s, w):
        z = (w['w'], w['h'], w['density'])
        s.w = w
        if z != s.size and w['w'] > 0 and w['h'] > 0:
            s.size = z
            s.cdp.send('Emulation.setDeviceMetricsOverride', {'width': round(w['w'] / w['density']), 'height': round(w['h'] / w['density']), 'deviceScaleFactor': w['density'], 'mobile': False})
    def go(s, w):
        s.gen = w['gen']
        u = w['url'].replace('file:///android_asset/', 'file://' + s.app.src + '/assets/')
        s.pg.goto(u.replace(' ', '%20'))
        if s.name == 'menu': s.pg.wait_for_function('window.fontReady'); s.E(WORDS.replace('refresh()', 'window.refresh&&refresh()'))

    # ---- the menu's rows (data-key), as tests/scripts/menu_mock.py's
    def cur(s): return s.E('cur()')
    def keys(s): return s.E("[...document.querySelectorAll('.screen.on .mcol [data-key], .screen.on .kbar [data-key]')].map(e=>e.dataset.key)")
    def _q(s, k, js): return s.E("([k])=>{var e=document.querySelector('.screen.on [data-key=\"'+k+'\"]');return e?(%s):null}" % js, [k])
    def label(s, k): return s._q(k, "e.getAttribute('aria-label')")
    def off(s, k): return s._q(k, "e.classList.contains('off')")
    def focus(s): return s.E("document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.key||null:null")
    def line(s): return s.E("[...document.querySelectorAll('.screen.on .line [data-t]')].map(e=>e.dataset.t).join(' ')")
    def words(s, sel='.screen.on'): return s.E("(q)=>[...document.querySelectorAll(q+' [data-t]')].map(e=>e.dataset.t)", sel)
    def at(s, k):
        """the middle of a row, scrolled into view, in the page's pixels"""
        return s._q(k, "(e.scrollIntoView({block:'nearest'}),(r=>[r.x+r.width/2,r.y+r.height/2])(e.getBoundingClientRect()))")


class App:
    def __init__(s, device='duo', pads=True, prefs=None, discs=(1, 2, 3, 4), home=None, bios=False, card=None, states=None, kit=False, tours=False, rig=None, src=None, **cfg):
        """rig, src: another version's build (build.sh with KD_APPDIR) and its app/ folder. bios: with a PlayStation's BIOS file; without one, as most devices are, from 0.22
        on (KD_BIOS=1: with it everywhere, as up to 0.21)"""
        bios = bios or bool(os.environ.get('KD_BIOS'))
        s.old, s.pages, s.seen, s.src = [], {}, not tours, src or APP; rig = rig or OUT
        s.home = home or tempfile.mkdtemp(prefix='run-', dir=OUT); s.own = home is None; storage(s.home)
        s.sd = s.home + '/sdcard/Koudelka'
        for d in ('saves', 'states'): os.makedirs(s.sd + '/' + d, exist_ok=True)
        for d in ('files/system', 'prefs'): os.makedirs(s.home + '/' + d, exist_ok=True)
        for n in discs:
            to = '%s/Koudelka (USA) (Disc %d).chd' % (s.sd, n)
            if not os.path.lexists(to): os.symlink(os.path.realpath(WORK + '/disc/disc%d.chd' % n), to)
        if bios: shutil.copyfile(WORK + '/host/sys/scph5501.bin', s.home + '/files/system/scph5501.bin')
        if card: shutil.copyfile(card, s.sd + '/saves/Koudelka.srm')
        for n, f in (states or {}).items(): shutil.copyfile(f, '%s/states/Koudelka.%s.state' % (s.sd, n))
        if kit and os.path.isdir(OUT + '/kit') and not os.path.isdir(s.home + '/files/gen'): os.makedirs(s.home + '/files/gen'); os.symlink(OUT + '/kit', s.home + '/files/gen/kit')
        if prefs is not None: json.dump({k: ['v', v] for k, v in prefs.items()}, open(s.home + '/prefs/koudelka.json', 'w'))
        c = {'home': s.home, 'assets': s.src + '/assets', 'package': 'com.jack.koudelka', 'activity': 'com.jack.koudelka.MainActivity', 'versionName': '0.27', 'versionCode': 27,
             'displays': [{'id': i, 'w': w, 'h': h, 'density': d, 'hz': 60, 'name': 'Screen %d' % i} for i, (w, h, d) in enumerate(SCREENS[device] if isinstance(device, str) else device)],
             'pads': [PAD] if pads is True else (pads or [])}
        c.update(cfg); json.dump(c, open(s.home + '/config.json', 'w'))
        s.err = open(s.home + '/stderr.txt', 'a')
        # no network: any address but this PC's own goes to a closed port
        s.p = subprocess.Popen([JAVA, '-Xmx700m', '-Djava.awt.headless=true', '-Dsun.net.httpserver.nodelay=true', '-Djava.library.path=' + rig + '/lib', '-Dhttp.proxyHost=127.0.0.1', '-Dhttp.proxyPort=9', '-Dhttps.proxyHost=127.0.0.1',
                                '-Dhttps.proxyPort=9', '-Dhttp.nonProxyHosts=127.0.0.1|localhost', '-cp', ':'.join(rig + x for x in ('/phone', '/app', '/sdk.jar')), 'fake.Server', s.home + '/config.json'],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=s.err, text=True)
        l = s.p.stdout.readline()
        if not l.startswith('READY'): s.p.kill(); raise RuntimeError('the app did not start: ' + l + open(s.home + '/stderr.txt').read()[-3000:])
        s.port = int(l.split()[1]); atexit.register(s.close)
        s.sync()

    # ---- the phone
    def cmd(s, c, **k):
        k['c'] = c
        try: return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/do' % s.port, json.dumps(k).encode()), timeout=70).read())['v']
        except urllib.error.HTTPError as e: raise RuntimeError(c + ': ' + e.read().decode())
    def get(s, f): return s.cmd('get', f=f)
    def ram(s, a, n=4): h = s.cmd('ram', a=a, n=n); return bytes.fromhex(h) if h else None
    def u(s, a, n=4): b = s.ram(a, n); return int.from_bytes(b, 'little') if b else -1
    def poke(s, a, v, n=4): return s.cmd('poke', a=a, h=(v if isinstance(v, bytes) else (v & (1 << 8 * n) - 1).to_bytes(n, 'little')).hex())

    # ---- the pages follow the app's WebViews
    B = P = None
    @property
    def errors(s): return s.old + [m for p in s.pages.values() for _, m in p.late]
    @property
    def ctx(s):
        if App.B is None:
            from playwright.sync_api import sync_playwright
            App.P = sync_playwright().start()
            App.B = App.P.chromium.launch(args=['--allow-file-access-from-files', '--disable-web-security', '--autoplay-policy=no-user-gesture-required', '--disable-features=LocalNetworkAccessChecks'])
            atexit.register(App._bye)
        if not hasattr(s, '_ctx'): s._ctx = App.B.new_context(no_viewport=True, has_touch=True)
        return s._ctx
    @staticmethod
    def _bye():
        try: App.B.close(); App.P.stop()
        except Exception: pass
    def sync(s):
        ws = s.cmd('webs')
        for i in [i for i in s.pages if i not in [w['id'] for w in ws]]:
            # closed by the app: on Android its scripts stop at once, here only now, so what its last second said is dropped
            p = s.pages.pop(i); s.old += [m for w, m in p.late if w < time.time() - 1.5]; p.pg.close()
        for w in ws:
            p = s.pages.get(w['id'])
            if p is None: p = s.pages[w['id']] = Page(s, w)
            p.fit(w)
            if p.gen != w['gen']: p.go(w)
        return ws
    def page(s, name):
        for p in s.pages.values():
            if p.name == name: return p
    @property
    def menu(s): return s.page('menu')
    @property
    def link(s): return s.page('link')
    def pause(s, ms):
        end = time.time() + ms / 1000
        while True:
            left = (end - time.time()) * 1000
            if left <= 0: return
            p = next(iter(s.pages.values()), None)
            if p: p.pg.wait_for_timeout(min(left, 100))
            else: time.sleep(min(left, 100) / 1000)
            s.sync()
    def until(s, cond, ms=15000, step=40):
        """waits for cond() to be true, the pages kept up; its value, or None when the time is up"""
        end = time.time() + ms / 1000
        while True:
            s.sync()
            try: v = cond()
            except Exception as e: v = None; s.last = e
            if v: return v
            if time.time() > end: return None
            s.pause(step)

    # ---- hands
    def key(s, k, ms=70, wait=120): s.cmd('key', k=k); s.pause(ms); s.cmd('key', k=k, down=False); s.pause(wait)
    def down(s, *ks):
        for k in ks: s.cmd('key', k=k)
    def up(s, *ks):
        for k in ks: s.cmd('key', k=k, down=False)
    def repeat(s, k, n=1): s.cmd('key', k=k, repeat=n)
    def axes(s, **to): return s.cmd('axes', to=to)
    def touch(s, x, y, display=0, wait=120):
        """a tap on a screen, in its own pixels: through the app's views, and on into the page it reaches"""
        r = s.cmd('touch', t='down', p=[[0, x, y]], display=display); w = r['web']
        s.pause(40); s.cmd('touch', t='up', p=[[0, x, y]], display=display)
        if w: s.pages[w['web']].pg.touchscreen.tap(w['x'], w['y'])
        s.pause(wait); return r
    def fingers(s, t, *p, i=0, display=0):
        """several fingers on a screen at once: t down, down2 (finger i joins), move, up2 (finger i lifts), up; p the fingers' (id, x, y)"""
        return s.cmd('touch', t=t, i=i, p=[list(q) for q in p], display=display)
    def stroke(s, page, pts):
        """a finger drawn from point to point over a page, in the page's pixels: through the app's views as on the screen, and on into the page"""
        w = next(w for w in s.sync() if w['id'] == page.id); on = lambda q: [0, w['x'] + q[0] * w['density'], w['y'] + q[1] * w['density']]; hit = False
        for k, q in enumerate(pts):
            r = s.fingers('move' if k else 'down', on(q), display=w['display'])
            if not k: hit = bool(r['web'] and r['web']['web'] == page.id)
            if hit: page.cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove' if k else 'touchStart', 'touchPoints': [{'x': q[0], 'y': q[1]}]})
        s.fingers('up', on(pts[-1]), display=w['display'])
        if hit: page.cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        s.pause(120); return hit
    def tap(s, page, x, y, wait=150):
        """a tap at a place in a page, as the finger on the screen it's on"""
        w = next(w for w in s.sync() if w['id'] == page.id)
        return s.touch(w['x'] + x * w['density'], w['y'] + y * w['density'], w['display'], wait)
    def press(s, *rows, wait=150):
        """taps the menu's rows one after another"""
        for k in rows:
            want = 's-launch' if s.get('running') else 's-pause'      # the first page the menu can't be on now: it may still be on its way out
            s.until(lambda: s.menu.cur() != want, 3000, 30); xy = s.until(lambda: s.menu.at(k), 4000)
            if not xy: raise RuntimeError('no row %s on %s: %s' % (k, s.menu.cur(), s.menu.keys()))
            r = s.tap(s.menu, *xy, wait=wait)
            if not r['web'] or r['web']['web'] != s.menu.id: raise RuntimeError('the tap on %s went elsewhere: %s' % (k, r))
    def on(s, sel, wait=200):
        """taps something on Link's page (a CSS selector)"""
        p = s.link; r = p.E("(q)=>{var e=document.querySelector(q);if(!e)return null;e.scrollIntoView({block:'nearest'});var r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)
        if not r: raise RuntimeError('nothing like %s on Link' % sel)
        return s.tap(p, *r, wait=wait)

    # ---- what a test asks most
    def playing(s): return s.get('running') and not s.get('menuVisible')
    def frames(s): return s.get('emu.frameCount')
    def toasts(s, clear=True): return s.cmd('toasts', clear=clear)
    def past(s, clear=True): return s.cmd('past', clear=clear)
    def osd(s):
        """the line over the game, or '' """
        def find(o):
            if o.get('c') == 'TextView' and o['on'] and 'FPS' not in o.get('text', ''): return o.get('text', '')
            for k in o.get('kids', ()):
                r = find(k)
                if r: return r
            return ''
        return next((t for t in (find(w['root']) for w in s.cmd('tree')) if t), '')
    def files(s, sub): d = s.sd + '/' + sub; return sorted(os.listdir(d)) if os.path.isdir(d) else []
    def trail(s):
        try: return open(s.home + '/files/crash/trail.txt', errors='replace').read()
        except OSError: return ''
    def close(s, keep=False):
        if s.p.poll() is None:
            try: s.cmd('exit')
            except Exception: pass
            try: s.p.wait(5)
            except subprocess.TimeoutExpired: s.p.kill()
        if hasattr(s, '_ctx'):
            try: s._ctx.close()
            except Exception: pass
            del s._ctx
        s.pages = {}
        if s.own and not keep and not os.environ.get('KD_KEEP'): gone(s.home)
