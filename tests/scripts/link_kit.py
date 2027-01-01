"""For the Link page's 0.14 tests: a made-up kit, and the page open in headless Chromium at a device's real size with real touches.
make_kit() writes a folder like the app's files/gen: map.json and foes.json made from the player's own Disc 1 (node, kdmap.js: the rooms' shapes,
flags and the game's names, so a test's folder is deleted when it ends: drop_kits()), and every picture a plain coloured shape of its own size.
Link opens the page on RAM from ~/koudelka-work/ram with link_mock.py's bridge. Nothing is shown or kept."""
import atexit, colorsys, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_mock import MOCK
KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
PAGE = 'file://' + KDROOT + '/app/assets/link/index.html'
# name: page pixels, density, over the game (SINGLE SCREEN's panel)? The Pocket Duo's two screens and its top one alone, the AYN Thor's, the Konkr,
# half a Surface Duo, a phone upright, and the least the page can have: 384 x 288 of its pixels (a 640 x 480 lower screen at density 1.5)
DEVICES = {'duo-bottom': (640, 480, 2, 0), 'duo-top': (832, 468, 1920 / 832, 0), 'duo-panel': (832, 468, 1920 / 832, 1), 'thor-bottom': (413, 360, 3, 0), 'thor-top': (640, 360, 3, 0),
           'thor-panel': (640, 360, 3, 1), 'konkr-panel': (640, 427, 1.5, 1), 'pocket-s-panel': (853, 480, 3, 1), 'surface-half': (540, 720, 2.5, 0), 'portrait': (412, 915, 2.625, 0), '4x3-panel': (1024, 768, 2, 1),
           'least': (427, 320, 1.5, 0)}
_made = []


def drop_kits():
    while _made: shutil.rmtree(_made.pop(), ignore_errors=True)
atexit.register(drop_kits)

JS = ("const [R,disc,out]=process.argv.slice(1),fs=require('fs'),RH=require(R+'/app/assets/menu/rahash.js'),KD=require(R+'/app/assets/link/kdart.js'),KM=require(R+'/app/assets/link/kdmap.js');"
      "(async()=>{const fd=fs.openSync(disc,'r'),size=fs.fstatSync(fd).size,rd=async(o,l)=>{const b=Buffer.alloc(l),n=fs.readSync(fd,b,0,l,o);return new Uint8Array(b.buffer,b.byteOffset,n)};"
      "const d=await KD.iso((await RH.open(rd,size)).sec),m=await KM.build(d);fs.writeFileSync(out+'/map.json',JSON.stringify(m));fs.writeFileSync(out+'/foes.json',JSON.stringify(await KM.foes(d,m.rooms)))})()")


def _col(n, s=.45, v=.75): return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(n * .618 % 1, s, v))


def make_kit(cams=(), desc=True):
    from PIL import Image, ImageDraw
    g = tempfile.mkdtemp(prefix='kdlink-'); _made.append(g); k = os.path.join(g, 'kit'); pics = {}
    for d in ('room', 'cam', 'it', 'foe', 'card', 'face', 'desc'): os.makedirs(os.path.join(k, d))
    subprocess.run(['node', '-e', JS, KDROOT, os.path.join(WORK, 'disc', 'disc1.chd'), k], check=True)
    m, f = (json.load(open(os.path.join(k, n))) for n in ('map.json', 'foes.json'))
    def put(name, im, ext='png'):
        im.save(os.path.join(k, name + '.' + ext)); pics[name] = {'w': im.width, 'h': im.height}
        if ext != 'png': pics[name]['f'] = ext
    def blob(w, h, n):
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse((w * .08, h * .25, w * .92, h * .98), fill=_col(n) + (255,)); d.ellipse((w * .3, h * .03, w * .7, h * .4), fill=_col(n, .3, .9) + (255,)); return im
    for id_, r in m['rooms'].items():
        p = r['plan']; im = Image.new('RGBA', (p['w'], p['h']), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for t in r['tris']: d.polygon([((t[i] - p['x0']) * p['k'], (p['z0'] - t[i + 1]) * p['k']) for i in (0, 2, 4)], fill=(150, 156, 168, 255))
        put('room/' + id_, im)
    for i in range(1, 137):
        put('it/%d' % i, blob(128, 128, i))
        if desc: put('desc/%d-1' % i, Image.new('RGBA', (256, 40), (60, 40, 20, 255)))
    for t in f['kinds']: put('foe/%x' % int(t), blob(110 + int(t) % 40, 150, int(t)))
    for i in range(3): put('card/%d' % i, Image.new('RGBA', (52, 96), _col(i + 3) + (255,))); put('face/%d' % i, blob(32, 40, i + 3))
    im = Image.new('RGBA', (291, 220), (0, 0, 0, 0)); ImageDraw.Draw(im).rectangle((10, 90, 280, 130), fill=(150, 130, 90, 255)); put('title', im); put('word', im.resize((156, 23))); put('sacnoth', im.resize((275, 48)))
    for n in cams: put('cam/%d' % n, Image.new('RGB', (320, 240), _col(n, .4, .5)), 'jpg')
    names = {str(i): 'Made-up Thing %d' % i for i in range(1, 137)}
    json.dump({'v': 8, 't': 1766600000000, 'disc': 1, 'map': 1, 'foes': 1, 'items': names, 'pics': pics}, open(os.path.join(k, 'manifest.json'), 'w'))
    return Kit(g, m, f)


class Kit:
    def __init__(s, d, m, f): s.dir, s.map, s.foes = d, m, f
    def js(s, **files):
        """window.__GEN for link_mock.py; files: other text for map, foes or manifest ('' for none)"""
        t = {'kit/%s.json' % n: files[n] if n in files else open(os.path.join(s.dir, 'kit', n + '.json')).read() for n in ('manifest', 'map', 'foes')}
        return 'window.__GEN=%s;' % json.dumps({'dir': s.dir, 'files': {k: v for k, v in t.items() if v}})


class Ram:
    """the 2 MB of RAM of a dump, for the roots and for making another state of it"""
    def __init__(s, name): s.hex = open(os.path.join(WORK, 'ram', name + '.hex')).read().strip(); s.b = bytearray.fromhex(s.hex); s.roots()
    def roots(s): s.A = s.u32(0x800AF470); s.G = s.u32(0x800B4DD0); s.P = s.u32(s.A + 0x328); s.room = s.u32(s.P + 0x14C); s.cam = s.u32(s.P + 0x168)
    def u32(s, a): a &= 0x1FFFFF; return int.from_bytes(s.b[a:a + 4], 'little')
    def s32(s, a): v = s.u32(a); return v - (1 << 32) if v >> 31 else v
    def u16(s, a): a &= 0x1FFFFF; return s.b[a] | s.b[a + 1] << 8
    def u8(s, a): return s.b[a & 0x1FFFFF]
    def put(s, a, v, n=4): a &= 0x1FFFFF; s.b[a:a + n] = (v & (1 << 8 * n) - 1).to_bytes(n, 'little'); return s
    def flag(s, n): return bool(s.b[(s.G + 0x124 + (n >> 3)) & 0x1FFFFF] >> (n & 7) & 1)
    def setflag(s, n, on=True):
        a = (s.G + 0x124 + (n >> 3)) & 0x1FFFFF; s.b[a] = s.b[a] | 1 << (n & 7) if on else s.b[a] & ~(1 << (n & 7)) & 255; return s
    def text(s): return bytes(s.b).hex()
    def play(s):
        """walking about: no menu or message, no movie, no load (both dumps were taken with a message window up)"""
        s.b[0xAE630] = 0; s.put(s.A + 0x4C0, 0).put(s.P + 0x1A4, 0).put(0x800AC734, 0x00F00140); return s.put(s.A + 0x398, 2).put(s.A + 0x368, 1)


BOX = "s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"


class Link:
    """the page on a device, with a Ram; seen: its tour marked seen; extra: more script before the page's"""
    def __init__(s, b, ram, dev='duo-bottom', kit=None, errs=None, seen=True, extra='', wait=1200, store=None, ctx=None):
        w, h, d, s.panel = DEVICES[dev] if isinstance(dev, str) else dev; s.W, s.H, s.d = w, h, d
        s.ctx = ctx or b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=d, has_touch=True); s.pg = s.ctx.new_page(); s.errs = errs if errs is not None else []
        s.pg.on('pageerror', lambda e: s.errs.append(str(e)[:300])); s.cdp = s.ctx.new_cdp_session(s.pg); s.ram = ram
        if kit: s.pg.add_init_script(kit if isinstance(kit, str) else kit.js())
        s.pg.add_init_script(MOCK % (json.dumps(ram.text() if isinstance(ram, Ram) else ram), 'true' if s.panel else 'false') + "try{%s%s}catch(e){}" % ("localStorage.setItem('kd_tour','1');" if seen else '',
                             ''.join("if(!sessionStorage.k%d){sessionStorage.k%d=1;localStorage.setItem(%s,%s)}" % (i, i, json.dumps(k), json.dumps(v)) for i, (k, v) in enumerate((store or {}).items()))) + extra)
        s.pg.goto(PAGE); s.wait(wait)
    def E(s, js, *a): return s.pg.evaluate(js, *a)
    def wait(s, ms): s.pg.wait_for_timeout(ms)
    def poke(s, a, v, n=4): s.E("([a,h])=>__poke(a,h)", [a & 0x1FFFFF, (v & (1 << 8 * n) - 1).to_bytes(n, 'little').hex()])
    def flags(s, ram): a = (ram.G + 0x124) & 0x1FFFFF; s.E("([a,h])=>__poke(a,h)", [a, bytes(ram.b[a:a + 128]).hex()])
    def box(s, sel): return s.E(BOX, sel)
    def mid(s, sel): b = s.box(sel); return b[0] + b[2] / 2, b[1] + b[3] / 2
    def touch(s, kind, pts): s.cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': p[0], 'y': p[1], 'id': p[2] if len(p) > 2 else 0} for p in pts]})
    def tapat(s, x, y): s.touch('touchStart', [(x, y)]); s.touch('touchEnd', [])
    def tap(s, sel, n=1, wait=320):
        """n quick taps on the middle of it, wherever things have moved to since the first"""
        x, y = s.mid(sel)
        for _ in range(n):
            s.tapat(x, y)
            if n > 1: s.wait(60)
        s.wait(wait)
    def words(s, sel): return s.E("q=>[...document.querySelectorAll(q+' [data-t]')].filter(e=>e.getBoundingClientRect().width>0).map(e=>e.dataset.t.replace(/\\u00a0/g,' ').trim())", sel)
    def said(s, sel): return ' '.join(s.words(sel))
    def seen(s, sel): return s.E("q=>{const e=document.querySelector(q);if(!e)return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}", sel)
    def clipped(s, sel, box=None):
        """the words under sel that run out of the box (the page, #app) sideways, or out of their own parent"""
        return s.E("""([q,b])=>{const B=document.querySelector(b||'#app').getBoundingClientRect(),o=[];document.querySelectorAll(q+' [data-t]').forEach(e=>{const r=e.getBoundingClientRect();if(!r.width)return;
          if(r.left<B.left-.6||r.right>B.right+.6)o.push(e.dataset.t+' '+Math.round(r.left)+'..'+Math.round(r.right));else{let p=e.parentElement;while(p&&p.id!=='app'){const c=getComputedStyle(p);if(c.overflowX!=='visible'){const z=p.getBoundingClientRect();if(r.right>z.right+.6||r.left<z.left-.6){o.push(e.dataset.t+' cut by '+(p.id||p.className));break}}p=p.parentElement}}});return o}""", [sel, box])
    def over(s, sel):
        """pairs of words under sel lying over each other by more than a pixel and a half both ways"""
        return s.E("""q=>{const l=[...document.querySelectorAll(q+' [data-t]')].filter(e=>e.dataset.t.trim()).map(e=>[e.dataset.t,e.getBoundingClientRect()]).filter(x=>x[1].width>0),o=[];
          for(let i=0;i<l.length;i++)for(let j=i+1;j<l.length;j++){const a=l[i][1],b=l[j][1];if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1.5)o.push(l[i][0]+' / '+l[j][0])}return o}""", sel)
    def close(s): s.ctx.close()


class Checks:
    def __init__(s): s.all = []
    def __call__(s, name, cond, extra=''):
        s.all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else '', flush=True); return bool(cond)
    def end(s, errs=()):
        s('no page errors', not errs, list(errs)[:3]); n = s.all.count(False)
        print('ALL PASS (%d checks)' % len(s.all) if not n else '%d of %d FAILED' % (n, len(s.all))); return 1 if n else 0
