"""A stand-in for Koudelka Dual's app, for the menu page's tests (0.14). state() is what MainActivity's App.state() reports, field for
field, with made-up values; MOCK is window.App: it answers state(), keeps what the page changes the way the app does (settings, the
button waiting for a key, discs, mods, cards) and writes every other call down in __calls. menu() opens the page with it, the tour marked
seen unless asked. The menu's letters are pictures, so every drawn word gets its text in data-t. Nothing here is from the game: the
kit's one picture is a plain shape."""
import atexit, json, os, shutil, tempfile
KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PAGE = 'file://' + KDROOT + '/app/assets/menu/index.html'
# the screens the app is used on, in the page's own pixels: the Pocket Duo's top and bottom, the AYN Thor's two, the Konkr, 4:3, a phone on
# its side and upright, a very wide one and a square one
SIZES = {'duo-top': (832, 468, 1920 / 832), 'duo-bottom': (640, 480, 2), 'thor-top': (640, 360, 3), 'thor-bottom': (413, 360, 3), 'konkr': (640, 427, 1.5), 'pocket-s': (853, 480, 3),
         '4x3': (1024, 768, 1), 'phone': (915, 412, 2.625), 'portrait': (412, 915, 2.625), 'wide': (1280, 400, 1.5), 'square': (720, 720, 2)}
PADS = (('Cross', 'A'), ('Circle', 'B'), ('Square', 'X'), ('Triangle', 'Y'), ('L1', 'L1'), ('R1', 'R1'), ('L2', 'L2'), ('R2', 'R2'), ('L3', 'L3'), ('R3', 'R3'),
        ('Start', 'START / ENTER'), ('Select', 'SELECT / SPACE'), ('Up', 'DPAD UP / UP'), ('Down', 'DPAD DOWN / DOWN'), ('Left', 'DPAD LEFT / LEFT'), ('Right', 'DPAD RIGHT / RIGHT'))
BITS = (0, 8, 1, 9, 10, 11, 12, 13, 14, 15, 3, 2, 4, 5, 6, 7)   # Native.CROSS and the rest


def kit_dir():
    """a folder with a made-up title picture, as the app's gen/ holds the kit"""
    from PIL import Image, ImageDraw
    d = tempfile.mkdtemp(prefix='kdmenu-'); os.makedirs(d + '/kit'); atexit.register(shutil.rmtree, d, True)   # gone when the test ends
    im = Image.new('RGB', (291, 220)); g = ImageDraw.Draw(im); g.rectangle((40, 20, 250, 60), fill=(120, 110, 90)); g.ellipse((90, 90, 200, 200), fill=(60, 70, 110))
    im.save(d + '/kit/title.png'); return d


def kit(d='/nowhere'): return {'dir': d, 'man': json.dumps({'v': 8, 't': 1, 'disc': 1, 'map': 1, 'foes': 1, 'items': {}, 'pics': {'title': {'w': 291, 'h': 220}}})}


def disc(n, ok=True): return {'path': '/sdcard/d%d.chd' % n, 'name': 'Koudelka (USA) (Disc %d).chd' % n, 'ok': ok, 'raKey': '/sdcard/d%d.chd|1|1' % n, 'raHash': True}


def state(**kw):
    s = {'version': '0.27', 'storage': True, 'folder': '/storage/emulated/0/Koudelka', 'running': False, 'gameId': 'SLUS01051', 'discs': [disc(n) for n in (1, 2, 3, 4)],
         'bootDisc': 0, 'inserted': -1, 'bios': [], 'spanned': False, 'secondScreen': True, 'linkOnPhone': False, 'panel': False, 'canSwap': True, 'kit': kit(), 'titleMusic': 'ready',
         'customLink': False, 'fastForward': False, 'importing': False, 'cards': 0, 'devUsed': False, 'codes': {'hp': False, 'foes': False, 'steps': False}, 'controller': True,
         'opts': {'showAtStart': True, 'stickDpad': True, 'wide': True, 'smooth': True, 'integer': False, 'hires': False, 'hleBios': False, 'link': True, 'swapScreens': False, 'muted': False,
                  'resume': True, 'scene': True, 'rewind': True, 'overclock': True, 'showFps': False, 'devUnlock': False, 'music': True, 'subs': True, 'touchMode': 0, 'stickMode': 0, 'opacity': 70, 'padType': 2, 'layout': -1,
                  'screen': 0, 'stickThreshold': 40},
         'mods': [], 'binds': [{'bit': b, 'name': n, 'key': k} for b, (n, k) in zip(BITS, PADS)],
         'hotkeys': [{'i': i, 'name': n, 'key': k} for i, (n, k) in enumerate((('Quick save', 'F5'), ('Quick load', 'F7'), ('Fast forward', 'TAB'), ('Link panel', 'F4'), ('Pause menu', 'ESCAPE'),
                                                                               ('Swap screens', ''), ('Rewind', '')))],
         'combos': [{'i': i - 1, 'name': n, 'key': k} for i, (n, k) in enumerate((('Combo key', 'L3'), ('Save slot 1', 'L3 & L1'), ('Load slot 1', 'L3 & L2'), ('Fast forward', 'L3 & R1'),
                                                                                  ('Rewind', 'L3 & X')))],
         'bindWait': -1, 'bindMsg': '', 'card': {'exists': True, 'formatted': True, 'blocksUsed': 2, 'saves': ['Made-up save one', 'Made-up save two'], 'file': '/x/Koudelka.srm'},
         'wideHere': True, 'subs': 41, 'bezel': 'room', 'borderArt': True, 'bezels': [], 'slots': [{'t': 0, 'img': '', 'disc': 0}] * 4,
         'ra': {'on': False, 'user': '', 'points': '0', 'state': 'out', 'saved': '', 'err': '', 'game': '', 'unlocked': 0, 'total': 0, 'loading': False, 'noSet': False, 'noSetWhy': '',
                'gameErr': '', 'reading': False, 'hashErr': ''}}
    s = json.loads(json.dumps(s))
    s['opts'].update(kw.pop('opts', {})); s.update(kw)
    return s


MOCK = """window.__S=%s;window.__calls=[];window.__up=true;window.__cards=[];window.__files={};window.__dirs={};window.__lic='A made-up licence text. '.repeat(400);
/* 0.17: __picks: what the next calls of the file picker hand back, each a list of files ({name,path,uri,size,slot}), or null for one that's closed; with none left the device has
   no picker and the page's own list opens. __beside: {a path: the files beside it}. __finds: what the search hands over at each asking */
window.__picks=[];window.__pn=0;window.__beside={};window.__finds=[];window.__fn=0;window.__room=5e9;window.__copy='';
window.__hand=function(slot,files,more){window.__S.picked=Object.assign({n:++window.__pn,slot:slot,files:files,copied:false,err:''},more||{});setTimeout(function(){refresh()},0)};
window.App=new Proxy({},{get:function(t,k){if(typeof k!=='string')return undefined;return function(){var a=[].slice.call(arguments),S=window.__S;
 if(k==='state')return JSON.stringify(S);if(k==='menuUp')return window.__up;if(k==='raFont')return;
 if(k==='cards')return JSON.stringify(window.__cards);if(k==='licence')return window.__lic;if(k==='raList')return 'null';if(k==='kitRead')return '';
 if(k==='titleMusic'){window.__music=a[0];return}if(k==='musicBegin'){window.__calls.push([k].concat(a));return window.__run||0}
 if(k==='listDir')return JSON.stringify(window.__dirs[a[0]]||{path:a[0],parent:'',entries:[]});
 if(k==='discsBeside')return JSON.stringify(window.__beside[a[0]]||[]);if(k==='copyRoom')return window.__room;if(k==='copyState')return window.__copy;
 if(k==='findTake'){if(a[0]!==window.__fn)return JSON.stringify({over:true,off:true});var r=window.__finds.shift()||{over:true,off:true};if(r.over)delete S.find;return JSON.stringify(r)}
 window.__calls.push([k].concat(a));
 if(k==='setBool'||k==='setInt')S.opts[a[0]]=a[1];
 else if(k==='setBootDisc')S.bootDisc=a[0];else if(k==='setBezel')S.bezel=a[0];else if(k==='setFastForward')S.fastForward=a[0];
 else if(k==='toggleLinkOnPhone')S.linkOnPhone=!S.linkOnPhone;else if(k==='raOn')S.ra.on=a[0];
 else if(k==='bindStart')S.bindWait=a[0];else if(k==='hotStart')S.bindWait=100+a[0];else if(k==='comboStart')S.bindWait=201+a[0];
 else if(k==='bindCancel')S.bindWait=-1;else if(k==='bindReset')S.bindWait=-1;
 else if(k==='pickFile'){if(!window.__picks.length)setTimeout(function(){pickOwn(a[0],a[1])},0);else{var q=window.__picks.shift();if(q)window.__hand(a[1],q)}}
 else if(k==='pickedTaken')delete S.picked;else if(k==='findStop')delete S.find;else if(k==='findDiscs'){S.find={n:++window.__fn,asked:true};setTimeout(function(){refresh()},0)}
 else if(k==='setDisc')S.discs[a[0]]={path:a[1],name:a[1].split('/').pop(),ok:!!a[1],raKey:a[1],raHash:true};
 else if(k==='setMod')S.mods.forEach(function(m){if(m.id===a[0])m.on=a[1]});
 else if(k==='addMod'){S.mods.push({id:'mod:'+a[0],name:a[0],on:true,removable:true});return true}
 else if(k==='removeMod')S.mods=S.mods.filter(function(m){return m.name!==a[0]});
 else if(k==='cardDelete'){window.__cards=window.__cards.filter(function(c){return c.ts!==a[0]});S.cards=window.__cards.length}
 else if(k==='dev'){if(a[0]==='end')return 'THE END CARD IS ON LINK\\'S SCREEN.';S.codes[a[0]]=!S.codes[a[0]];S.devUsed=true;return a[0].toUpperCase()+(S.codes[a[0]]?' ON':' OFF')}
 else if(k==='pickSize'){var f=window.__files[a[0]];return f?f.length:0}
 else if(k==='pickRead'){var g=window.__files[a[0]];if(!g)return 'ERR:made-up read error';var u=g.subarray(a[1],a[1]+a[2]),s='';for(var i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return btoa(s)}
 return ''}}});"""
SEEN = "try{localStorage['kd.menuTour']='1'}catch(e){}"
WORDS = """window.__T0=T;T=function(s,c){return __T0(s,c).replace('<span class="t','<span data-t="'+String(s).replace(/&/g,'&amp;').replace(/"/g,'&quot;')+'" class="t')};refresh()"""


class Menu:
    """the menu page open with a state; errs collects the page's errors"""
    def __init__(s, b, st, size='duo-top', errs=None, seen=True, wait=600):
        w, h, d = SIZES[size] if isinstance(size, str) else size
        s.ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=d, has_touch=True); s.pg = s.ctx.new_page(); s.E = s.pg.evaluate
        if errs is not None: s.pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        s.pg.add_init_script(MOCK % json.dumps(st))
        if seen: s.pg.add_init_script(SEEN)
        s.pg.goto(PAGE); s.pg.wait_for_function('window.fontReady'); s.pg.wait_for_timeout(wait); s.E(WORDS)

    def close(s): s.ctx.close()
    def wait(s, ms): s.pg.wait_for_timeout(ms)
    def cur(s): return s.E('cur()')
    def keys(s): return s.E("[...document.querySelectorAll('.screen.on .mcol [data-key], .screen.on .kbar [data-key]')].map(e=>e.dataset.key)")
    def labels(s): return s.E("[...document.querySelectorAll('.screen.on .mcol [data-key], .screen.on .kbar [data-key]')].map(e=>e.getAttribute('aria-label'))")
    def _q(s, k, js): return s.E("([k])=>{var e=document.querySelector('.screen.on [data-key=\"'+k+'\"]');return e?(%s):null}" % js, [k])
    def label(s, k): return s._q(k, "e.getAttribute('aria-label')")
    def note(s, k): return s._q(k, "e.dataset.note||''")
    def off(s, k): return s._q(k, "e.classList.contains('off')")
    def warn(s, k): return s._q(k, "e.classList.contains('warn')")
    def focus(s): return s.E("document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.key||null:null")
    def on(s, k): s._q(k, "(e.focus(),1)"); s.wait(30)
    def press(s, k, wait=130):
        """a press on a row: the calls it made"""
        s.E('__calls.length=0'); s._q(k, "(e.focus(),e.click(),1)"); s.wait(wait); return s.calls()
    def calls(s): return s.E('__calls')
    def key(s, k, wait=40): s.E("(k)=>navKey(k)", k); s.wait(wait)
    def line(s): return s.E("[...document.querySelectorAll('.screen.on .line [data-t]')].map(e=>e.dataset.t).join(' ')")
    def words(s, sel='.screen.on'): return s.E("(q)=>[...document.querySelectorAll(q+' [data-t]')].map(e=>e.dataset.t)", sel)
    def set(s, js): s.E(js + ';refresh()'); s.wait(80)
    def go(s, *pages):
        """from the launcher, or the pause menu while a game runs, to a page"""
        s.E("S.running||__S.running?openPause():openLauncher()"); s.wait(60)
        for p in pages: s.E("(p)=>go(p)", p); s.wait(60)


class Checks:
    def __init__(s): s.all = []
    def __call__(s, name, cond, extra=''):
        s.all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else '', flush=True); return bool(cond)
    def end(s, errs=()):
        s('no page errors', not errs, list(errs)[:3]); n = s.all.count(False)
        print('ALL PASS (%d checks)' % len(s.all) if not n else '%d of %d FAILED' % (n, len(s.all))); return 1 if n else 0
