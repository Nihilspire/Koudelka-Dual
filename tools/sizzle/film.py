"""tools/sizzle: films the real app. tests/app's phone runs MainActivity, the native library, the player's own discs and the real pages; here its
time is stopped (patch_rig.py) and moved on 1/30 s a film frame, with the pages' timers and their CSS motion moved on as much, so a take runs at
the game's own speed however long its pictures take to save. A film frame is the game's own picture (what the core handed to GL), a screenshot of
each page on show, the line the app has over the game, and where a finger is. compose.py lays them out.
   KDROOT, KD_APPDIR: the studio setup.sh made. KD_SHOOT: where takes, states and clips go (~/kd-sizzle). They hold the game's art: never in the
   source, never online. With KD_FAKE=1 (made-up pictures) takes and clips go to KD_SHOOT/fake."""
import base64, datetime, hashlib, json, os, pickle, shutil, sys, tempfile, time
os.environ.setdefault('KDROOT', os.path.expanduser('~/.cache/koudelka-dual-sizzle')); os.environ.setdefault('KD_APPDIR', os.path.expanduser('~/.cache/kd-sizzle-app'))
KDROOT = os.environ['KDROOT']; SHOOT = os.environ.get('KD_SHOOT') or os.path.expanduser('~/kd-sizzle'); REEL = SHOOT + ('/fake' if os.environ.get('KD_FAKE') else '')
sys.path[:0] = [KDROOT + '/tests/app', KDROOT + '/tests/scripts']
import app, kd_walk                                                                                    # noqa: E402
from app import App, WORK                                                                              # noqa: E402
STATES = WORK + '/states'
MS = 100 / 3                                                                                           # a film frame: two refreshes, one of the game's 30 pictures a second
BITS = ['BUTTON_A', 'BUTTON_X', 'BUTTON_SELECT', 'BUTTON_START', 'DPAD_UP', 'DPAD_DOWN', 'DPAD_LEFT', 'DPAD_RIGHT', 'BUTTON_B', 'BUTTON_Y', 'BUTTON_L1', 'BUTTON_R1']   # kd.py's bits on the app's own buttons
CROSS, SQUARE, SELECT, START, UP, DOWN, LEFT, RIGHT, CIRCLE, TRIANGLE, L1, R1 = (1 << i for i in range(12))
A = 0x800AF470
# the pages' CSS motion, by hand: each animation stopped where it began and moved on with the film
MOVE = """(ms)=>{var n=0;for(const a of document.getAnimations()){if(a.kd===undefined){a.kd=0;try{a.pause()}catch(e){continue}}else a.kd+=ms;
 var t=a.effect.getComputedTiming(),end=t.endTime;n++;if(end!==Infinity&&a.kd>=end){try{a.finish()}catch(e){}}else a.currentTime=a.kd}return n}"""
SOAK = "Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.addEventListener('load',r);i.addEventListener('error',r)})))"
app.BRIDGE = app.BRIDGE.replace('JSON.parse(q[1]).forEach(function(s){', 'JSON.parse(q[1]).forEach(function(s){window.__kdn=(window.__kdn||0)+1;')
assert '__kdn' in app.BRIDGE


class Sheet(app.Page):
    """a page at the film's own scale: the app and the page's layout are the device's, only the dots are fewer (app.shrink)"""
    def fit(s, w):
        z = (w['w'], w['h'], w['density']); s.w = w
        if z != s.size and w['w'] > 0 and w['h'] > 0:
            s.size = z; s.cdp.send('Emulation.setDeviceMetricsOverride', {'width': round(w['w'] / w['density']), 'height': round(w['h'] / w['density']), 'deviceScaleFactor': w['density'] * s.app.shrink.get(s.name, 1), 'mobile': False})
    def shot(s):
        if s.app.clear.get(s.name) and not getattr(s, 'thin', 0): s.thin = 1; s.cdp.send('Emulation.setDefaultBackgroundColorOverride', {'color': {'r': 0, 'g': 0, 'b': 0, 'a': 0}})
        return base64.b64decode(s.cdp.send('Page.captureScreenshot', {'format': 'png', 'optimizeForSpeed': True})['data'])
    def breathe(s):
        """a real frame of the page's (its own requestAnimationFrame stands still with its clock), so that a finger's last move is in the page before its picture is taken: Chromium hands
        a waiting move over with the picture's frame, at another scale, and the point lands at 3/4 of its place"""
        if not hasattr(s, 'world'): s.world = s.cdp.send('Page.createIsolatedWorld', {'frameId': s.cdp.send('Page.getFrameTree')['frameTree']['frame']['id'], 'worldName': 'film'})['executionContextId']
        s.cdp.send('Runtime.evaluate', {'contextId': s.world, 'expression': 'new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))', 'awaitPromise': True})
app.Page = Sheet


class Film(App):
    def __init__(s, device='duo', shrink=None, clear=(), kitdir=None, **kw):
        s.shrink = shrink or ({'menu': 1 / 2, 'link': 2 / 3} if device == 'duo' else {}); s.clear = {k: 1 for k in clear}
        s.rolling = False; s.mask = 0; s.ms = s.done = 0.; s.takes = None; s.had = -1; s.fingers_on = []; s.vs = 0; s.log = []; s.base = {}; s.mem = {}; s.mute = False
        kw.setdefault('prefs', {}); own = 0
        if kitdir:                                                                                     # another kit: the made-up pictures, for looking at a layout
            h = kw.setdefault('home', tempfile.mkdtemp(prefix='run-', dir=app.OUT)); os.makedirs(h + '/files/gen'); os.symlink(kitdir, h + '/files/gen/kit'); kw['kit'] = False; own = 1
        kw.setdefault('kit', True); super().__init__(device, **kw); s.own = s.own or own
    @property
    def ctx(s):
        if App.B is None:
            from playwright.sync_api import sync_playwright
            import atexit
            App.P = sync_playwright().start()
            App.B = App.P.chromium.launch(args=['--allow-file-access-from-files', '--disable-web-security', '--autoplay-policy=no-user-gesture-required', '--disable-features=LocalNetworkAccessChecks', '--disable-checker-imaging', '--force-color-profile=srgb', '--hide-scrollbars'])
            atexit.register(App._bye)
        if not hasattr(s, '_ctx'): s._ctx = App.B.new_context(no_viewport=True, has_touch=True); s._ctx.clock.install()
        return s._ctx

    # ---- time
    def roll(s):
        """stops the clocks: the app's, the game's, the pages'"""
        s.sync()
        for p in s.pages.values(): p.E(SOAK)
        same = 0; s.base = {}
        for k in range(120):                                                                           # words an earlier page of the same view had: counted while nothing is on its way
            q = s.cmd('quiet'); m = {p.id: q[str(p.id)][0] - p.E('window.__kdn||0') for p in s.pages.values()}
            if s.cmd('quiet') != q: same = 0; continue
            same = same + 1 if m == s.base else 0; s.base = m
            if same >= 3: break
            time.sleep(.015)
        s.cmd('film'); now = max(p.E('Date.now()') for p in s.pages.values()); s._ctx.clock.pause_at(datetime.datetime.fromtimestamp(now / 1000 + 1.5)); s.rolling = True; s.quiet()
    def quiet(s, most=2.):
        """every poll is answered and every word the app said is in the page"""
        end = time.time() + most
        while True:
            q = s.cmd('quiet'); late = [p.name for p in s.pages.values() if str(p.id) in q and (q[str(p.id)][2] < q[str(p.id)][1] or p.E('window.__kdn||0') + s.base.get(p.id, 0) < q[str(p.id)][0])]
            if not late: return True
            if time.time() > end: print('   not quiet:', late, q, flush=True); return False
            time.sleep(.002)
    def pages_on(s, ms):
        s.ms += ms; d = round(s.ms - s.done); s.done += d
        if d: s._ctx.clock.run_for(d)
        for p in s.pages.values(): p.E(MOVE, ms)
        s.quiet(); s.still()
    def still(s):
        """motion that has only just begun (a poll's answer, a tap) waits at its start: else it runs in real time until the picture is taken, and jumps back after it"""
        for p in s.pages.values(): p.E(MOVE, 0)
    def run(s, n):
        """n refreshes, the pages kept up, nothing saved"""
        if not s.rolling: raise RuntimeError('roll first')
        s.cmd('step', n=n); s.vs += n; s.pages_on(n * MS / 2)
    def dry(s, n): s.cmd('step', n=n); s.vs += n                                                      # the game alone

    # ---- hands
    def pad(s, mask):
        for i, k in enumerate(BITS):
            if (s.mask ^ mask) >> i & 1: s.cmd('key', k=k, down=bool(mask >> i & 1))
        if mask != s.mask: s.log.append((s.vs, mask))
        s.mask = mask
    def finger(s, page, x, y):
        """a tap in a page while filming: down now, up after three film frames; the disc over it is drawn by compose.py"""
        w = next(w for w in s.cmd('webs') if w['id'] == page.id); X, Y = w['x'] + x * w['density'], w['y'] + y * w['density']
        r = s.cmd('touch', t='down', p=[[0, X, Y]], display=w['display']); s.fingers_on.append({'page': page.name, 'x': x, 'y': y, 'X': X, 'Y': Y, 'd': w['display'], 'age': 0, 'web': bool(r['web'] and r['web']['web'] == page.id)})
        if not s.fingers_on[-1]['web']: print('   the finger went past the page', r, flush=True)
    def drag(s, page, pts, per=1, size=21):
        """a finger put down on a page at the first point and drawn along the others, `per` of them a film frame, then lifted; its disc (of that size) goes with it"""
        w = next(w for w in s.cmd('webs') if w['id'] == page.id); on = lambda q: [0, w['x'] + q[0] * w['density'], w['y'] + q[1] * w['density']]; q = pts[0]
        r = s.cmd('touch', t='down', p=[on(q)], display=w['display']); hit = bool(r['web'] and r['web']['web'] == page.id)
        s.fingers_on.append({'page': page.name, 'x': q[0], 'y': q[1], 'd': w['display'], 'age': 1, 'web': hit, 'way': list(pts[1:]), 'per': per, 'on': on, 'size': size})
        if hit: page.cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': q[0], 'y': q[1]}]})
        else: print('   the finger went past the page', r, flush=True)
    def _along(s, q):
        """a drawn finger's next film frame: on through the app's views and into the page, or up"""
        p = s.page(q['page'])
        if q['way']:
            for x, y in q['way'][:q['per']]:
                s.cmd('touch', t='move', p=[q['on']((x, y))], display=q['d'])
                if q['web']: p.cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
            del q['way'][:q['per']]; q['x'], q['y'] = x, y
        else:
            s.cmd('touch', t='up', p=[q['on']((q['x'], q['y']))], display=q['d']); q['way'] = None; q['age'] = 3
            if q['web']: p.cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        p.breathe(); s.quiet(); s.still()
    def spot(s, sel, page=None, i=0):
        """the middle of something on Link's page, in the page's pixels"""
        r = (page or s.link).E("([q,i])=>{var e=document.querySelectorAll(q)[i];if(!e)return null;e.scrollIntoView({block:'nearest'});var r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", [sel, i])
        if not r: raise RuntimeError('nothing like %s (%d)' % (sel, i))
        return r

    # ---- the camera
    def shoot(s, n=1, do=None, note=None):
        """n film frames; do(i) is called before each"""
        if s.takes is None: s.takes = {'g': [], 'p': [], 'f': []}; s._seen = {}
        T = s.takes
        for i in range(n):
            if do: do(i)
            if s.mute:                                                                                 # a rehearsal: the game alone, no pictures
                s.cmd('step', n=2); s.vs += 2; s.mem.clear(); f = {'g': -1, 'osd': '', 'taps': [], 'vs': s.vs}
                if note: f['note'] = note(s)
                T['f'].append(f); continue
            s.cmd('step', n=2); s.vs += 2; s.pages_on(MS)
            for q in s.fingers_on:
                if q.get('way') is not None: s._along(q); continue
                q['age'] += 1
                if q['age'] == 3 and 'way' not in q:
                    s.cmd('touch', t='up', p=[[0, q['X'], q['Y']]], display=q['d'])
                    if q['web']: s.page(q['page']).pg.touchscreen.tap(q['x'], q['y'])
                    s.quiet(); s.still()
            g = s.cmd('pic', had=s.had)
            if g.get('d'): T['g'].append((g['w'], g['h'], base64.b64decode(g['d']))); s.had = g['n']
            f = {'g': len(T['g']) - 1, 'osd': s.osd(), 'taps': [(q['page'], q['x'], q['y'], q['age']) + ((q['size'],) if 'size' in q else ()) for q in s.fingers_on], 'vs': s.vs}
            for w in s.cmd('webs'):
                p = s.pages.get(w['id'])
                if p is None or not w['seen']: continue
                b = p.shot(); h = hashlib.md5(b).digest()
                if h not in s._seen: s._seen[h] = len(T['p']); T['p'].append(b)
                f[p.name] = s._seen[h]
            if note: f['note'] = note(s)
            s.fingers_on = [q for q in s.fingers_on if q['age'] < 14]; T['f'].append(f)
        return T
    def wrap(s, name, **info):
        """keeps the take"""
        T = s.takes; T['info'] = dict(info, rect=s.cmd('rect'), errors=s.errors, faults=s.cmd('faults')); s.takes = None; s.had = -1
        os.makedirs(REEL + '/takes', exist_ok=True); f = '%s/takes/%s.take' % (REEL, name); pickle.dump(T, open(f, 'wb')); return f

    # ---- the game
    def scene(s): p = s.u(A); return s.u(p + 0x368) if p > 0x80000000 else -1
    def loading(s): p = s.u(A); return s.u(p + 0x398) == 1 if p > 0x80000000 else True
    def begin(s):
        """from the launcher into the game, as a player would, in real time"""
        s.pause(600); s.press('start'); return s.until(s.playing, 20000)
    def put(s, state, slot=1, boot=None, disc=None):
        """a copy of a state in a slot, with its note"""
        f = '%s/states/Koudelka.slot%d' % (s.sd, slot); shutil.copyfile(state, f + '.state')
        if boot is not None: json.dump({'boot': boot, 'disc': disc}, open(f + '.json', 'w'), separators=(',', ':'))
    def combo(s, *ks, hold=6):
        for k in ks: s.cmd('key', k=k); s.cmd('step', n=1)
        s.cmd('step', n=hold)
        for k in reversed(ks): s.cmd('key', k=k, down=False)
        s.cmd('step', n=2)


class Feet(kd_walk.Walk):
    """kd_walk.py's walker on the app's own pad and memory. cam=True films its steps"""
    def __init__(s, film, cam=False): s.f, s.cam_on, s.up, s.rooms, s.floors = film, cam, {}, kd_walk.rooms(), {}
    def c(s, cmd):
        w = cmd.split()
        if w[0] == 'btn': s.f.pad(int(w[1], 16)); return ''
        if w[0] == 'read':                                                                             # whole 4 KB pages, kept until the game moves on
            at, n = int(w[1], 16) & 0x1FFFFF, int(w[2]); C = s.f.mem
            if C.get('vs') != s.f.vs: C.clear(); C['vs'] = s.f.vs
            for q in range(at >> 12, (at + max(n, 1) - 1 >> 12) + 1):
                if q not in C: C[q] = s.f.ram(0x80000000 + (q << 12), 4096) or b''
            b = b''.join(C[q] for q in range(at >> 12, (at + max(n, 1) - 1 >> 12) + 1)); return b[at & 4095:(at & 4095) + n].hex()
        if w[0] == 'poke': s.f.mem.clear(); s.f.poke(int(w[1], 16), bytes.fromhex(w[2])); return ''
        if w[0] == 'run':
            n = int(w[1])
            if s.cam_on: s.f.shoot((n + 1) // 2)
            else: s.f.dry(n)
            return ''
        raise ValueError(cmd)
    def __del__(s): pass
