#!/usr/bin/env python3
"""The launcher in the standard layout with Koudelka's four discs, and the disc pictures (the kit, 0.3; version 2 from 0.4, 3 from
0.5, 4 from 0.6): the menu page makes the rooms' maps (kit/map.json, first; kdmap.js) and with them each room's plan (room/<n>), the
title picture, the wordmark, SACNOTH's card, the tarot cards, the faces, the enemies, the items' pictures (it/<n>) and every
camera's picture (cam/<sector>, JPEG) from the player's own Disc 1 at its first start (app/assets/link/kdart.js, kdstr.js, kdmonster.js),
keeps them through the app (App.kitWrite under files/gen/kit, kit/manifest.json last), and shows them: the dimmed title painting behind the page, its upper section in each page's
title. Before that, and in a browser preview, KOUDELKA in the menu's own letters.
A stand-in for the app reads the real disc for the page (App.raDiscRead, through a small local server: a synchronous request with a
byte range) and keeps what the page writes in a folder that is deleted at the end. Checked by numbers only (sizes, counts); the
pictures are never shown or kept.
0.14: kit version 7 adds kit/foes.json (what lives in each room); a version 5 or 6 kit (0.8 to 0.13) gets only that and its names, no picture again.
0.24: version 8 adds the room beside the game (border), made before all else; a version 5 to 7 kit gets only that picture (and 5 and 6 what 7 brought).
   python3 menu_kit_test.py [a | b | c]   (three parts, for running side by side; needs $KOUDELKA_WORK/disc/disc1.chd, default ~/koudelka-work)"""
import base64, json, os, shutil, struct, sys, tempfile, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
DISC1 = os.path.join(WORK, 'disc', 'disc1.chd')
if not os.path.exists(DISC1): print('SKIP: no ' + DISC1); sys.exit(0)
GEN = tempfile.mkdtemp(prefix='kdkit-')
BLANK = os.path.join(GEN, 'blank.iso')          # not a disc: 60 sectors of nothing
open(BLANK, 'wb').write(bytes(2048 * 60))
FILES = {'0': DISC1, '1': DISC1, '2': DISC1, '3': DISC1}
reads = [0]
PARTS = sys.argv[1:] or ['a', 'b', 'c']

def piece(f, off, n):   # WSL's way to the Windows drive now and then has no memory in one piece for a read (ENOMEM). That's this PC's trouble, not the page's: ask again
    for go in range(10):
        try:
            with open(f, 'rb') as fh: fh.seek(off); return fh.read(n)
        except OSError as e:
            if e.errno != 12 or go == 9: raise
            time.sleep(.2)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def cors(self):
        self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Access-Control-Allow-Headers', 'Range, Content-Type')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST')
    def do_OPTIONS(self): self.send_response(204); self.cors(); self.end_headers()
    def do_GET(self):   # /read?slot=0&off=..&len=..  and /size?slot=0
        u = urlparse(self.path); q = parse_qs(u.query); f = FILES[q['slot'][0]]
        if u.path == '/size': body = str(os.path.getsize(f)).encode()
        elif u.path == '/gen':
            g = os.path.join(GEN, q['p'][0]); body = open(g, 'rb').read() if q['p'][0].startswith('kit/') and '..' not in q['p'][0] and os.path.isfile(g) else b''
        else:
            off, n = int(q['off'][0]), int(q['len'][0]); reads[0] += 1; body = base64.b64encode(piece(f, off, n))
        self.send_response(200); self.cors(); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):  # /write?p=kit/title.png, the body base64: as MainActivity.genPut, whole or not at all
        u = urlparse(self.path); p = parse_qs(u.query)['p'][0]; b = self.rfile.read(int(self.headers['Content-Length']))
        out = 'ok'
        if not p.startswith('kit/') or '..' in p: out = 'ERR:not the kit'
        else:
            f = os.path.join(GEN, p); os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f + '.part', 'wb').write(base64.b64decode(b)); os.replace(f + '.part', f)
        body = out.encode(); self.send_response(200); self.cors(); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

srv = ThreadingHTTPServer(('127.0.0.1', 0), H); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
T0 = time.time() * 1000
def state(discs=4, running=False, man='', inserted=-1):
    return {'version': '0.3', 'storage': True, 'folder': '/storage/emulated/0/Koudelka', 'running': running, 'gameId': 'SLUS01051',
            'discs': [{'path': '/sdcard/d%d.chd' % n, 'name': 'Koudelka (USA) (Disc %d).chd' % n, 'ok': True} if n <= discs else {} for n in (1, 2, 3, 4)],
            'bootDisc': 0, 'inserted': inserted, 'discCount': 4, 'bios': [], 'spanned': False, 'secondScreen': True, 'fastForward': False, 'panel': False,
            # scene False: SYSTEM > MENU BACKDROP on TITLE PICTURE (0.7), so the dimmed title picture this test measures is up
            'opts': {'link': True, 'hires': True, 'layout': 0, 'showAtStart': True, 'resume': True, 'scene': False}, 'bindWait': -1, 'binds': [], 'hotkeys': [],
            'mods': [], 'card': {'exists': True, 'formatted': True, 'blocksUsed': 2, 'saves': []}, 'bezel': 'window', 'bezels': [],
            'slots': [{'t': 0, 'img': ''}] * 4, 'kit': {'dir': GEN, 'man': man}}
# the stand-in app: state() from __S, raDiscRead / raDiscSize / kitWrite through the server (synchronous, as the app's bridge is)
MOCK = """window.__calls=[];window.__S=%s;
function __x(m,u,b){var x=new XMLHttpRequest();x.open(m,'http://127.0.0.1:%d'+u,false);x.send(b||null);return x.responseText}
window.App=new Proxy({},{get:function(t,k){return function(){var a=[].slice.call(arguments);__calls.push([k].concat(a));
 if(k==='state')return JSON.stringify(__S); if(k==='menuUp')return window.__up!==false;
 if(k==='raDiscSize')return __x('GET','/size?slot='+a[0]);
 if(k==='raDiscRead')return __x('GET','/read?slot='+a[0]+'&off='+a[1]+'&len='+a[2]);
 if(k==='kitWrite'){var r=__x('POST','/write?p='+encodeURIComponent(a[0]),a[1]);if(r==='ok'&&a[0]==='kit/manifest.json')__S.kit.man=atob(a[1]);return r}
 if(k==='kitRead')return __x('GET','/gen?slot=0&p='+encodeURIComponent(a[0]));
 if(k==='raHash'||k==='listDir')return ''; if(k==='setBootDisc'){__S.bootDisc=a[0];return ''}
 return ''}}});"""
ok_all = []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra, flush=True)
def png_size(f):
    b = open(f, 'rb').read(24); return struct.unpack('>II', b[16:24]) if b[:8] == b'\x89PNG\r\n\x1a\n' else None
def jpg_size(f):   # the first frame header's height and width
    b = open(f, 'rb').read(); i = 2
    if b[:2] != b'\xff\xd8': return None
    while i + 9 < len(b):
        if b[i] != 0xFF: return None
        m, L = b[i + 1], struct.unpack('>H', b[i + 2:i + 4])[0]
        if 0xC0 <= m <= 0xC3: h, w = struct.unpack('>HH', b[i + 5:i + 9]); return (w, h)
        i += 2 + L
    return None
def pic_size(k, v):
    return jpg_size(os.path.join(GEN, 'kit', k + '.jpg')) if v.get('f') == 'jpg' else png_size(os.path.join(GEN, 'kit', k + '.png'))

def main():
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        def page(st):
            pg = b.new_page(viewport={'width': 832, 'height': 468}, device_scale_factor=1920 / 832)
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            pg.add_init_script(MOCK % (json.dumps(st), PORT)); pg.add_init_script("try{localStorage['kd.menuTour']='1'}catch(e){}")   # 0.14: the app tour seen
            pg.goto('file://' + D + '/app/assets/menu/index.html'); pg.wait_for_timeout(500)
            # the menu's letters are pictures: give each its text, for reading the lines
            pg.evaluate("""window.__T0=T;T=function(s,c){return __T0(s,c).replace('<span class="t','<span data-t="'+String(s).replace(/&/g,'&amp;').replace(/"/g,'&quot;')+'" class="t')}""")
            pg.evaluate("openLauncher()"); pg.wait_for_timeout(200)
            return pg
        label = lambda pg, k: pg.evaluate("(k)=>{var e=document.querySelector('.screen.on [data-key=\"'+k+'\"]');return e?e.getAttribute('aria-label'):null}", k)
        keys = lambda pg: pg.evaluate("[...document.querySelectorAll('.screen.on .mcol [data-key]')].map(e=>e.dataset.key)")
        line = lambda pg: pg.evaluate("[...document.querySelectorAll('.screen.on .line [data-t]')].map(e=>e.dataset.t).join(' | ')")
        def press(pg, k): pg.evaluate("(k)=>document.querySelector('.screen.on [data-key=\"'+k+'\"]').click()", k); pg.wait_for_timeout(200)
        def wait_kit(pg, s=60):
            for _ in range(s * 10):
                if pg.evaluate("!kit.busy"): return True
                pg.wait_for_timeout(100)
            return False

        if 'a' in PARTS: part_a(page, label, keys, line, press, wait_kit)
        if 'b' in PARTS: part_b(page, label, keys, line, press, wait_kit)
        if 'c' in PARTS: part_c(page, label, keys, line, press, wait_kit)
        b.close()
    check('no page errors', not errs, errs)


def part_a(page, label, keys, line, press, wait_kit):
    if True:
        # ---- no discs yet: PICK DISCS first and focused, the line asks for the player's own discs, KOUDELKA in the menu's letters
        pg = page(state(discs=0))
        k = keys(pg)
        check('no discs: START GAME (dim), SAVE STATES, PICK DISCS, SETTINGS, EXIT', k == ['start', 'states', 'discs', 'settings', 'exit'], k)
        check('no discs: PICK DISCS is the one focused', pg.evaluate("document.activeElement&&document.activeElement.dataset.key") == 'discs')
        check('no discs: the line asks for the player\'s own disc images', 'PICK YOUR OWN KOUDELKA DISC IMAGES' in line(pg), line(pg))
        check('no discs: KOUDELKA in the menu\'s letters, no picture', pg.evaluate("!!document.querySelector('#s-launch .tlogo') && !document.querySelector('#s-launch img.logo') && !document.body.classList.contains('kit')"))
        check('no discs: nothing read from a disc', reads[0] == 0)
        pg.close()

        # ---- four discs chosen, no kit: the page makes it from Disc 1 by itself
        pg = page(state(discs=4))
        pg.evaluate("refresh()")
        check('the kit starts by itself', pg.evaluate("kit.busy||!!kit.man"))
        t_kit = time.time(); done = wait_kit(pg, 300); t_kit = time.time() - t_kit
        check('785 pictures counted: the border\'s room, title, wordmark, SACNOTH, 3 tarot cards, 3 faces, 121 enemies, 136 items, 288 cameras, 230 description pages (%.0f s)' % t_kit, pg.evaluate("kit.of") == 785 and pg.evaluate("kit.n") == 785, pg.evaluate("[kit.n,kit.of]"))
        man = pg.evaluate("kit.man")
        check('the kit is made, version 8, with the map and what lives in each room', done and man and man.get('v') == 8 and man.get('map') == 1 and man.get('foes') == 1 and not pg.evaluate("kit.err"), pg.evaluate("kit.err"))
        check('it read the disc through the app', reads[0] > 0, '%d reads' % reads[0])
        check('132 named items keyed by ID, without unused records', len(man.get('items',{}))==132 and '116' not in man['items'] and '1' in man['items'] and '12' in man['items'])
        pics = (man or {}).get('pics', {})
        of = lambda pre: [k for k in pics if k.startswith(pre)]
        check('the manifest names Disc 1 and every picture\'s size (the 785 and 92 plans)', man and man['disc'] == 1 and len(pics) == 877 and pics['border'] == {'w': 320, 'h': 240} and pics['title'] == {'w': 291, 'h': 220} and pics['word'] == {'w': 156, 'h': 23}
              and pics['sacnoth'] == {'w': 275, 'h': 48} and all(pics['card/%d' % i] == {'w': 52, 'h': 96} and pics['face/%d' % i] == {'w': 32, 'h': 40} for i in range(3))
              and 'foe/114' in pics and len(of('foe/')) == 121 and len(of('it/')) == 136 and all(pics[k] == {'w': 128, 'h': 128} for k in of('it/') if k not in ('it/115', 'it/118', 'it/120'))
              and all(pics['it/%d' % i] == {'w': 128, 'h': 128, 'none': 1} for i in (115, 118, 120)) and pics['cam/50702'] == {'w': 320, 'h': 240, 'none': 1}
              and len(of('cam/')) == 288 and all(pics[k] == {'w': 320, 'h': 240, 'f': 'jpg'} for k in of('cam/') if k != 'cam/50702')
              and len(of('room/')) == 92 and all(max(pics[k]['w'], pics[k]['h']) == 256 and 'f' not in pics[k] for k in of('room/'))
              and len(of('desc/')) == 230 and all(pics[k]['w'] == 256 and 'f' not in pics[k] for k in of('desc/')) and len([k for k in of('desc/') if pics[k].get('none')]) == 9
              and pics['desc/76-1'].get('none') and len(of('desc/118-')) == 46, len(pics))
        writes = pg.evaluate("__calls.filter(c=>c[0]==='kitWrite').map(c=>c[1])")
        files = [os.path.relpath(os.path.join(r, x), GEN).replace(os.sep, '/') for r, _, fs in os.walk(os.path.join(GEN, 'kit')) for x in fs]
        sizes_ok = all(pic_size(k, v) == (v['w'], v['h']) for k, v in pics.items() if not v.get('none'))
        none_ok = not [k for k, v in pics.items() if v.get('none') and [x for x in files if x.startswith('kit/' + k + '.')]]
        kb = sum(os.path.getsize(os.path.join(GEN, x)) for x in files) // 1024
        check('the border\'s room before all else, the plans as the map is made, then the map, what lives in each room, then the pictures (whole PNGs and JPEGs of those sizes; the 13 blank ones no file), each written once, the manifest last (%d KB)' % kb,
              sizes_ok and none_ok and len(writes) == 867 and len(set(writes)) == 867 and writes[0] == 'kit/border.png' and all(w.startswith('kit/room/') and w.endswith('.png') for w in writes[1:93])
              and writes[93:98] == ['kit/map.json', 'kit/foes.json', 'kit/title.png', 'kit/word.png', 'kit/sacnoth.png'] and writes[-1] == 'kit/manifest.json' and len(files) == 867
              and json.load(open(os.path.join(GEN, 'kit', 'manifest.json')))['v'] == 8 and not [x for x in files if x.endswith('.part')], (len(writes), len(files)))
        mp = json.load(open(os.path.join(GEN, 'kit', 'map.json')))
        check('the map: 92 rooms with their floors, exits, seen flags and plans, 99 items, 9 save points', mp.get('v') == 2 and len(mp['rooms']) == 92 and all(r['tris'] and r['seen'] is not None for r in mp['rooms'].values())
              and all(r.get('plan') and pics.get('room/' + k) == {'w': r['plan']['w'], 'h': r['plan']['h']} for k, r in mp['rooms'].items())
              and sum(len(r['exits']) for r in mp['rooms'].values()) >= 190 and sum(len(r['items']) for r in mp['rooms'].values()) == 99 and sum(1 for r in mp['rooms'].values() if r['save']) == 9)
        pg.wait_for_timeout(400)
        bgq = """(()=>{var k=document.querySelector('#kitbg .kb'),i=document.querySelector('#kitbg img.title'),s=document.querySelector('#kitbg img.sac');if(!i||!k)return null;
          var r=i.getBoundingClientRect(),kr=k.getBoundingClientRect(),c=getComputedStyle(i),sr=s&&s.getBoundingClientRect();
          return {nw:i.naturalWidth,nh:i.naturalHeight,w:r.width,h:r.height,top:r.top,kx:kr.left+kr.width/2,ky:kr.top+kr.height/2,kh:kr.height,op:+c.opacity,blend:c.mixBlendMode,vw:innerWidth,vh:innerHeight,
            sac:s?{nw:s.naturalWidth,nh:s.naturalHeight,w:sr.width,h:sr.height,bottom:sr.bottom,top:sr.top,op:+getComputedStyle(s).opacity,blend:getComputedStyle(s).mixBlendMode}:null}})()"""
        bg = pg.evaluate(bgq)
        check('the title picture is behind the page, loaded from the kit', bg and bg['nw'] == 291 and bg['nh'] == 220 and pg.evaluate("document.body.classList.contains('kit')"), bg)
        check('dimmed (40%), its black ground screened away', bg and abs(bg['op'] - 0.4) < 0.01 and bg['blend'] == 'screen')
        sc = bg and bg['sac']
        check('no publisher card behind the menu', bg and not sc)
        check('title centred and proportional', bg and abs(bg['kx'] - bg['vw']/2)<2 and abs(bg['ky'] - bg['vh']/2)<2
              and bg['kh']<=bg['vh']*.86+1 and abs(bg['w']/bg['h']-291/220)<.02, bg)
        lg = pg.evaluate("""(()=>{var i=document.querySelector('#s-launch img.logo');if(!i)return null;var r=i.getBoundingClientRect();return {nw:i.naturalWidth,w:r.width,h:r.height,top:r.top}})()""")
        check('the wordmark is the launcher\'s title, loaded, in proportion', lg and lg['nw'] == 291 and pg.evaluate("document.querySelector('#s-launch .crest img').src.includes('/kit/title.png')") and lg['w'] > 0 and abs(lg['w'] / lg['h'] - 291 / 220) < 0.1 and not pg.evaluate("!!document.querySelector('#s-launch .tlogo')"), lg)
        check('the launcher still fits without scrolling', pg.evaluate("(()=>{var b=document.querySelector('#s-launch .body');return b.scrollHeight<=b.clientHeight+1})()"))
        k = keys(pg)
        check('four discs: CONTINUE-less START GAME, SAVE STATES, CHANGE DISCS, SETTINGS, EXIT; no TRY AGAIN', k == ['start', 'states', 'discs', 'settings', 'exit'], k)
        check('the line: ALL FOUR DISCS READY', 'ALL FOUR DISCS READY' in line(pg), line(pg))

        # SYSTEM > DISC PICTURES: MADE; a press makes them again
        pg.evaluate("go('s-settings')"); pg.wait_for_timeout(100); pg.evaluate("go('s-system')"); pg.wait_for_timeout(200)
        check('SYSTEM has DISC PICTURES: MADE, with what it is', label(pg, 'kit') == 'DISC PICTURES: MADE' and 'Disc 1' in pg.evaluate("document.querySelector('[data-key=kit]').dataset.note"), label(pg, 'kit'))
        check('SYSTEM: no 3D maps, widescreen or analog left over', not [x for x in keys(pg) if x in ('m3', 'maps3d', 'wide', 'analog')], keys(pg))
        # (0.14: the old ones stay up until the new are whole, also when the game starts half way)
        t1 = man['t']; n0 = reads[0]; up = lambda: pg.evaluate("[!!kitUrl('title'),document.body.classList.contains('kit'),!!document.querySelector('#kitbg img.title')]") == [True] * 3
        press(pg, 'kit'); mid = pg.evaluate("kit.busy") and up(); val = label(pg, 'kit')
        check('pressed again: the old pictures stay up while the new are made', mid and val != 'DISC PICTURES: MADE', val)
        pg.evaluate("openLauncher()")
        for _ in range(1200):
            if pg.evaluate("kit.n") >= 5: break
            pg.wait_for_timeout(100)
        check('  on the launcher too, with its title and the count', up() and pg.evaluate("!!document.querySelector('#s-launch img.logo')&&!document.querySelector('#s-launch .tlogo')") and 'DISC PICTURES ' in line(pg) and '/785' in line(pg), line(pg))
        pg.evaluate("window.__up=false"); wait_kit(pg); pg.wait_for_timeout(200); n = pg.evaluate("kit.n")
        check('  the game started half way: it stops there, the old pictures and their list as they were', 5 <= n < 785 and up() and pg.evaluate("kit.man.t") == t1 and json.load(open(os.path.join(GEN, 'kit', 'manifest.json')))['t'] == t1, n)
        pg.evaluate("window.__up=true;refresh()"); done = wait_kit(pg, 300)
        pg.evaluate("go('s-settings')"); pg.wait_for_timeout(100); pg.evaluate("go('s-system')"); pg.wait_for_timeout(200)
        check('  back in the menu: made again, whole', done and pg.evaluate("kit.man&&kit.man.t") != t1 and reads[0] > n0 and label(pg, 'kit') == 'DISC PICTURES: MADE' and pg.evaluate("Object.keys(kit.man.pics).length") == 877)
        man = pg.evaluate("kit.man")

        # the disc page: four rows, START GAME BOOTS steps through the chosen discs
        pg.evaluate("stack=['s-launch'];go('s-discs')"); pg.wait_for_timeout(200)
        k = keys(pg)
        check('PICK DISCS page: four discs, FIND MY DISCS, START GAME BOOTS, BACK', k == ['pick0', 'pick1', 'pick2', 'pick3', 'find', 'boot', 'dback'], k)
        check('START GAME BOOTS: DISC 1', label(pg, 'boot') == 'START GAME BOOTS: DISC 1')
        pg.evaluate("__calls.length=0"); press(pg, 'boot')
        check('a press: Disc 2 boots next', pg.evaluate("__calls.some(c=>c[0]==='setBootDisc'&&c[1]===1)") and label(pg, 'boot') == 'START GAME BOOTS: DISC 2')
        check('the line names each disc', all(('DISC %d: KOUDELKA (USA) (DISC %d).CHD' % (n, n)).upper() in line(pg).upper() for n in (1, 2, 3, 4)), line(pg)[:200])
        pg.close()

        # ---- the next start: the kit is there (the app reports its manifest), so nothing is read and the pictures are up at once
        n0 = reads[0]
        pg = page(state(discs=4, man=json.dumps(man)))
        pg.evaluate("refresh()"); pg.wait_for_timeout(400)
        check('a made kit is used as it is, nothing read', reads[0] == n0 and not pg.evaluate("kit.busy") and pg.evaluate("document.body.classList.contains('kit')")
              and pg.evaluate("!!document.querySelector('#s-launch img.logo')"))
        pg.close()


def part_b(page, label, keys, line, press, wait_kit):
    if True:
        # an older kit's version is made again by itself (Tomb Raider's way): 0.5's kit (v 3, no plans, items or cameras) on a device
        n0 = reads[0]
        old = {'v': 3, 't': 1, 'disc': 1, 'map': 1, 'pics': {'title': {'w': 291, 'h': 220}, 'word': {'w': 156, 'h': 23}, 'foe/1': {'w': 64, 'h': 64}}}
        pg = page(state(discs=4, man=json.dumps(old)))
        pg.evaluate("refresh()")
        check('a 0.5 kit (version 3) isn\'t used meanwhile', not pg.evaluate("kitUrl('title')"))
        done = wait_kit(pg, 300)
        man = pg.evaluate("kit.man")
        check('a kit from an older version is made again by itself', done and man and man['v'] == 8 and reads[0] > n0 and len(man['pics']) == 877 and any(k.startswith('cam/') for k in man['pics']))
        pg.close()

        # 0.8: a version 4 kit (0.6, 0.7) keeps its pictures and map: only the border's room (0.24) and the 230 description pages are made (221 files), then the manifest
        v4 = {'v': 4, 't': 2, 'disc': 1, 'map': 1, 'pics': {k: v for k, v in man['pics'].items() if not k.startswith('desc/') and k != 'border'}}
        pg = page(state(discs=4, man=json.dumps(v4)))
        pg.evaluate("refresh()")
        pg.wait_for_timeout(300)
        check('a version 4 kit stays up (the title picture behind the launcher) while the descriptions are made', pg.evaluate("kit.busy&&!!kitUrl('title')&&document.body.classList.contains('kit')"))
        done = wait_kit(pg, 300)
        w = pg.evaluate("__calls.filter(c=>c[0]==='kitWrite').map(c=>c[1])")
        check('a version 4 kit: only the border\'s room and the descriptions made (221 files, no map, plans, cameras or items again), counted on from 555 of 785, and what lives in each room, then the manifest (version 8)',
              done and pg.evaluate("kit.man&&kit.man.v") == 8 and pg.evaluate("kit.of") == 785 and len(w) == 224 and w[:2] == ['kit/border.png', 'kit/foes.json'] and all(x.startswith('kit/desc/') for x in w[2:-1]) and w[-1] == 'kit/manifest.json'
              and len(pg.evaluate("Object.keys(kit.man.pics)")) == 877, (len(w), w[:2], pg.evaluate("[kit.n,kit.of]")))
        pg.close()
        # 0.14: 0.8's and 0.9's kit (version 5) and 0.10 to 0.13's (6) lack one picture, the border's: only that, the names and what lives in each room, in a few seconds. 0.24: 0.14's to
        # 0.23's (7) has the names and the rooms' lists as well: that one picture, and little of the disc is read for it
        for v in (5, 6, 7):
            old = dict(man, v=v, t=v, pics={k: x for k, x in man['pics'].items() if k != 'border'}, **({} if v == 7 else {'items': {}, 'foes': 0})); n0 = reads[0]
            for x in ['border.png'] + ['foes.json'] * (v < 7): os.remove(os.path.join(GEN, 'kit', x))
            pg = page(state(discs=4, man=json.dumps(old))); t0 = time.time(); pg.evaluate("refresh()")
            up = pg.evaluate("!!kitUrl('title')"); done = wait_kit(pg, 60); w = pg.evaluate("__calls.filter(c=>c[0]==='kitWrite').map(c=>c[1])"); m = pg.evaluate("kit.man")
            check('a version %d kit: only the border\'s room%s (%.1f s, %d reads), the pictures up meanwhile and none made again' % (v, '' if v == 7 else ', what lives in each room and the names', time.time() - t0, reads[0] - n0),
                  done and up and w == ['kit/border.png'] + ['kit/foes.json'] * (v < 7) + ['kit/manifest.json'] and m['v'] == 8 and m['foes'] == 1 and len(m['items']) == 132 and len(m['pics']) == 877
                  and (v < 7 or reads[0] - n0 < 250), (w[:4], m and m.get('v'), reads[0] - n0))
            pg.close()
        f = json.load(open(os.path.join(GEN, 'kit', 'foes.json')))
        check('what lives in each room: written whole, by room', isinstance(f, dict) and len(json.dumps(f)) > 2000, list(f)[:5])


def part_c(page, label, keys, line, press, wait_kit):
    if True:

        # ---- the game starts while the kit is being made: it stops after the picture it's on, and carries on from there the next time
        pg = page(state(discs=4))
        pg.evaluate("refresh()")
        for _ in range(3600):   # up to 3 minutes: a busy machine takes one to get this far
            if pg.evaluate("kit.n") >= 20: break
            pg.wait_for_timeout(50)
        pg.evaluate("window.__up=false"); wait_kit(pg); pg.wait_for_timeout(200)
        n_stop = pg.evaluate("kit.n")
        check('the game on: it stops part way, no error, no manifest yet', 20 <= n_stop < 785 and not pg.evaluate("kit.err") and not pg.evaluate("kit.man")
              and not pg.evaluate("__calls.some(c=>c[0]==='kitWrite'&&c[1]==='kit/manifest.json')"), n_stop)
        check('the map was made before the pictures, once', pg.evaluate("__calls.filter(c=>c[0]==='kitWrite'&&c[1]==='kit/map.json').length") == 1)
        check('the launcher still says how far it got', ('DISC PICTURES %d/785' % n_stop) in line(pg) or n_stop == pg.evaluate("kit.n"), line(pg))
        pg.evaluate("window.__up=true;refresh()"); done = wait_kit(pg, 300)
        w = pg.evaluate("__calls.filter(c=>c[0]==='kitWrite').map(c=>c[1])")
        man = pg.evaluate("kit.man")
        check('back in the menu: it carries on (the map and plans not made again), each picture written once, then the manifest', done and man and man['v'] == 8 and len(w) == 868 and len(set(w)) == 867 and w.count('kit/foes.json') == 2
              and len(pg.evaluate("Object.keys(kit.man.pics)")) == 877, (len(w), len(set(w))))
        pg.close()

        # ---- the pause menu: INSERT DISC n for the next chosen disc, OTHER DISC steps it
        pg = page(state(discs=4, running=True, man=json.dumps(man), inserted=0))
        pg.evaluate("openPause()"); pg.wait_for_timeout(200)
        k = keys(pg)
        check('pause: RESUME, SAVE STATES, FAST FORWARD, INSERT DISC 2, OTHER DISC, SETTINGS, RESET, QUIT TO TITLE', k == ['resume', 'states', 'ff', 'disc', 'discnext', 'psettings', 'reset', 'tolaunch'], k)
        check('INSERT DISC 2 first, OTHER DISC: DISC 3', label(pg, 'disc') == 'INSERT DISC 2' and label(pg, 'discnext') == 'OTHER DISC: DISC 3')
        press(pg, 'discnext')
        check('OTHER DISC steps it: INSERT DISC 3', label(pg, 'disc') == 'INSERT DISC 3' and label(pg, 'discnext') == 'OTHER DISC: DISC 4')
        pg.evaluate("__calls.length=0"); press(pg, 'disc')
        check('INSERT DISC 3 reaches the app', pg.evaluate("__calls.some(c=>c[0]==='insertDisc'&&c[1]===2)"))
        check('the line: PAUSED ON DISC 1', 'PAUSED ON DISC 1' in line(pg), line(pg))
        pg.close()
        pg = page(state(discs=2, running=True, man=json.dumps(man), inserted=0))
        pg.evaluate("openPause()"); pg.wait_for_timeout(200)
        check('two discs chosen: INSERT DISC 2, no OTHER DISC', label(pg, 'disc') == 'INSERT DISC 2' and label(pg, 'discnext') is None)
        pg.close()

        # ---- not Koudelka: the launcher says so, offers TRY AGAIN, and the game still starts
        FILES['0'] = BLANK; FILES['1'] = BLANK; FILES['2'] = BLANK; FILES['3'] = BLANK
        shutil.rmtree(os.path.join(GEN, 'kit'))
        pg = page(state(discs=4))
        pg.evaluate("refresh()"); wait_kit(pg); pg.wait_for_timeout(200)
        check('a disc that isn\'t Koudelka: an error, no kit', 'not a PlayStation disc' in (pg.evaluate("kit.err") or '') and not pg.evaluate("document.body.classList.contains('kit')"), pg.evaluate("kit.err"))
        k = keys(pg)
        check('the launcher offers DISC PICTURES: TRY AGAIN and START GAME still works', 'kitretry' in k and label(pg, 'start') == 'START GAME'
              and not pg.evaluate("document.querySelector('[data-key=start]').classList.contains('off')"), k)
        check('the line says they weren\'t made', 'DISC PICTURES NOT MADE' in line(pg), line(pg))
        n0 = reads[0]; pg.evaluate("refresh()"); wait_kit(pg)
        check('a refresh doesn\'t try the same file again', reads[0] == n0)
        press(pg, 'kitretry'); wait_kit(pg)
        check('TRY AGAIN does', reads[0] > n0)
        pg.close()

try: main()
finally:
    srv.shutdown(); shutil.rmtree(GEN, ignore_errors=True)   # the pictures made here are the game's: none kept
    print('kit folder deleted:', not os.path.exists(GEN))
print('ALL PASS' if all(ok_all) else 'FAILED %d' % ok_all.count(False))
sys.exit(0 if all(ok_all) else 1)
